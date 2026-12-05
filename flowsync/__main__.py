import argparse,json
from .network import run,SCENARIOS
from .replay import replay
from .server import serve

def main():
    p=argparse.ArgumentParser(prog='flowsync');sp=p.add_subparsers(dest='cmd',required=True)
    for name in ('demo','serve'):
        a=sp.add_parser(name);a.add_argument('--scenario',choices=SCENARIOS,default='mixed');a.add_argument('--policy',choices=['fixed','actuated','count','weighted','pressure'],default='actuated');a.add_argument('--ticks',type=int,default=600)
        if name=='serve':a.add_argument('--port',type=int,default=8080)
    a=sp.add_parser('replay');a.add_argument('path');v=p.parse_args()
    if v.cmd=='serve':serve(v.port,v.scenario,v.policy,v.ticks)
    elif v.cmd=='demo':print(json.dumps(run(scenario=v.scenario,policy=v.policy,ticks=v.ticks),indent=2))
    else:
        for record in replay(v.path):print(json.dumps(record))
if __name__=='__main__':main()
