"""Read-only, local JSONL observations. Outputs advisory records, never actuation."""
import json
from dataclasses import asdict
from .engine import State,Controller

def replay(path):
    controllers={};last={}
    with open(path,encoding='utf-8') as f:
        for line in f:
            if len(line)>65536:raise ValueError('record too large')
            o=json.loads(line);node=o['node'];tick=o['tick']
            if not isinstance(node,str) or not node or len(node)>64 or type(tick) is not int or tick<0 or tick>100000:raise ValueError('bad identity/time')
            if node not in controllers:
                if len(controllers)>=64:raise ValueError('too many nodes')
                controllers[node]=Controller(node);last[node]=-1
            if tick!=last[node]+1:raise ValueError('noncontiguous per-node replay')
            s=State(node,tick,tuple(o['queues']),tuple(o.get('downstream',[0]*4)),tuple(o.get('pcu',o['queues'])),tuple(o.get('emergency',[False]*4)),o.get('confidence',1),source='REPLAY',schema=o.get('schema','flowsync.state.v2'))
            d=controllers[node].tick(tick,s);last[node]=tick
            yield {'mode':'REPLAY_READ_ONLY','advisory':asdict(d),'actuation':False}
