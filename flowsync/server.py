"""Local-only read-only console. Single bounded simulation worker."""
import json, threading,time,argparse
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from .network import Network

class Store:
    def __init__(self,scenario='mixed',policy='actuated',ticks=600):
        self.lock=threading.Lock();self.net=Network(scenario=scenario,policy=policy,ticks=ticks);self.state={'mode':'SYNTHETIC','nodes':[],'tick':-1};self.stop=threading.Event();self.error=None;self.done=False
    def update(self):
        with self.lock:
            if self.done:return
            try:self.state=self.net.step()
            except StopIteration:self.done=True
            except Exception as e:self.error=type(e).__name__;self.done=True
    def snapshot(self):
        with self.lock:return {**self.state,'finished':self.done,'error':self.error,'policy':self.net.policy,'scenario':self.net.scenario,'hardware_actuation':False}
    def loop(self):
        while not self.stop.is_set() and not self.done:
            self.update();self.stop.wait(.35)

WEB=Path(__file__).with_name('web')
def handler(store,benchmark=None):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):super().setup();self.connection.settimeout(3)
        def reply(self,status,body,content='application/json; charset=utf-8'):
            self.send_response(status);self.send_header('Content-Type',content);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(body)
        def json(self,status,data):self.reply(status,json.dumps(data,allow_nan=False).encode())
        def do_GET(self):
            if self.headers.get('Host','').split(':')[0] not in ('localhost','127.0.0.1'):return self.json(403,{'error':'loopback host required'})
            path=urlsplit(self.path).path
            if path=='/api/v1/state':return self.json(200,store.snapshot())
            if path=='/health':return self.json(503 if store.error else 200,{'status':'failed' if store.error else 'ok','mode':'SYNTHETIC','finished':store.done})
            if path=='/api/v1/benchmarks':return self.json(200,benchmark or {'evidence':'not_available','summaries':[]})
            files={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
            if path in files:
                name,typ=files[path];return self.reply(200,(WEB/name).read_bytes(),typ+'; charset=utf-8')
            return self.json(404,{'error':'not found'})
        def do_POST(self):self.json(405,{'error':'read-only interface'})
        do_PUT=do_POST;do_DELETE=do_POST;do_PATCH=do_POST
        def log_message(self,*args):pass
    return Handler

class BoundedHTTP(ThreadingHTTPServer):
    daemon_threads=True;request_queue_size=16
    def __init__(self,*a,**k):self.slots=threading.BoundedSemaphore(12);super().__init__(*a,**k)
    def process_request(self,request,addr):
        if not self.slots.acquire(False):self.shutdown_request(request);return
        try:super().process_request(request,addr)
        except BaseException:self.slots.release();raise
    def process_request_thread(self,*a):
        try:super().process_request_thread(*a)
        finally:self.slots.release()

def serve(port=8080,scenario='mixed',policy='actuated',ticks=600,benchmark_path='research/linked/summary.json'):
    store=Store(scenario,policy,ticks);p=Path(benchmark_path);bench=json.loads(p.read_text()) if p.is_file() else None
    with BoundedHTTP(('127.0.0.1',port),handler(store,bench)) as http:
        worker=threading.Thread(target=store.loop,daemon=True);worker.start();print(f'FlowSync simulation console: http://127.0.0.1:{port}',flush=True)
        try:http.serve_forever()
        except KeyboardInterrupt:pass
        finally:store.stop.set();worker.join(3)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8080);p.add_argument('--scenario',default='mixed');p.add_argument('--policy',default='actuated');p.add_argument('--ticks',type=int,default=600);a=p.parse_args();serve(a.port,a.scenario,a.policy,a.ticks)
