"""Versioned JSON-only linear actor; shared policy, independent local actions."""
import json,math
from .engine import FEATURES,features,Phase

def load_policy(path):
    with open(path) as f:m=json.load(f)
    if m['features']!=list(FEATURES) or m['schema']!='flowsync.linear_actor.v1' or len(m['weights'])!=2 or len(m['bias'])!=2 or any(len(row)!=len(FEATURES) for row in m['weights']) or not all(type(v) in (int,float) and math.isfinite(v) for v in m['bias']+sum(m['weights'],[])):raise ValueError('incompatible model')
    def policy(s,p,e,t):
        x=features(s,p,e,t); z=[b+sum(a*v for a,v in zip(w,x)) for w,b in zip(m['weights'],m['bias'])];return Phase.NS if z[0]>=z[1] else Phase.EW
    return policy
