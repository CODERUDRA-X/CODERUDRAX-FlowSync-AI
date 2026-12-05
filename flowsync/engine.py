"""Canonical simulation-only decision boundary. No hardware or remote control interface."""
from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import Callable

SCHEMA = 'flowsync.state.v2'
DIRECTIONS = ('N','S','E','W')
class Phase(str, Enum):
    NS='NS_GREEN'; EW='EW_GREEN'; NY='NS_YELLOW'; EY='EW_YELLOW'; RED='ALL_RED'
GREENS=(Phase.NS,Phase.EW)

def opposite(p): return Phase.EW if p==Phase.NS else Phase.NS

def finite_nonnegative(x):
    try: return type(x) in (int,float) and isfinite(x) and x>=0
    except OverflowError: return False

@dataclass(frozen=True)
class State:
    node: str
    tick: int
    queues: tuple
    downstream: tuple=(0,0,0,0)
    pcu: tuple=(0,0,0,0)
    emergency: tuple=(False,False,False,False)
    confidence: float=1.0
    source: str='SYNTHETIC'
    schema: str=SCHEMA
    def valid(self, node, now, max_age):
        return (self.schema==SCHEMA and self.source in ('SYNTHETIC','SIMULATION','REPLAY','SHADOW') and self.node==node and type(self.tick) is int and 0<=now-self.tick<=max_age and all(isinstance(v,tuple) and len(v)==4 and all(finite_nonnegative(x) for x in v) for v in (self.queues,self.pcu,self.downstream)) and isinstance(self.emergency,tuple) and len(self.emergency)==4 and all(type(x) is bool for x in self.emergency) and finite_nonnegative(self.confidence) and self.confidence<=1)

@dataclass(frozen=True)
class Timing:
    minimum:int=5; maximum:int=25; yellow:int=3; clearance:int=2; fixed:int=15; max_age:int=2
    def __post_init__(self):
        if not all(type(x) is int and x>0 for x in vars(self).values()) or not self.minimum<=self.fixed<=self.maximum: raise ValueError('invalid simulated timing')

@dataclass(frozen=True)
class Decision:
    node:str; tick:int; phase:Phase; proposed:Phase; reason:str; elapsed:int; valid:bool

FEATURES=('q_N','q_S','q_E','q_W','down_N','down_S','down_E','down_W','phase_NS','phase_EW','elapsed','emergency_NS','emergency_EW','confidence')

def features(state,phase,elapsed,timing):
    return tuple(min(x/30,3) for x in (*state.queues,*state.downstream))+(float(phase==Phase.NS),float(phase==Phase.EW),min(elapsed/timing.maximum,1),float(any(state.emergency[:2])),float(any(state.emergency[2:])),state.confidence)

def propose(policy,s,current,elapsed,timing):
    if policy=='fixed': return opposite(current) if elapsed>=timing.fixed else current
    if policy=='actuated':
        a,b=sum(s.queues[:2]),sum(s.queues[2:]); cur,other=(a,b) if current==Phase.NS else (b,a)
        return opposite(current) if other>0 and (cur==0 or elapsed>=timing.fixed) else current
    if policy in ('count','weighted','pressure'):
        v=s.queues if policy=='count' else s.pcu
        scores=[sum(v[:2]),sum(v[2:])]
        if policy=='pressure': scores=[scores[0]-sum(s.downstream[:2]),scores[1]-sum(s.downstream[2:])]
        return Phase.NS if scores[0]>scores[1] else Phase.EW if scores[1]>scores[0] else current
    raise ValueError('unknown policy')

class Controller:
    def __init__(self,node,policy='actuated',timing=Timing(),emergency=True):
        if not callable(policy) and policy not in ('fixed','actuated','count','weighted','pressure'): raise ValueError('unknown policy')
        self.node=node; self.policy=policy; self.timing=timing; self.emergency=emergency
        self.phase=Phase.RED; self.target=Phase.NS; self.entered=0; self.last=-1
    def tick(self,now,s):
        if type(now) is not int or now!=self.last+1: raise ValueError('noncontiguous clock')
        self.last=now; t=self.timing; elapsed=now-self.entered
        valid=isinstance(s,State) and s.valid(self.node,now,t.max_age) and s.confidence>=.5
        requested=self.target; reason='clearance'
        if self.phase in GREENS:
            current=self.phase; requested=current
            if valid:
                try:
                    requested=self.policy(s,current,elapsed,t) if callable(self.policy) else propose(self.policy,s,current,elapsed,t)
                    if not isinstance(requested,Phase) or requested not in GREENS: raise ValueError('invalid action')
                    reason='policy'
                except Exception:
                    requested=opposite(current) if elapsed>=t.fixed else current; reason='policy_failure_fallback'
                if self.emergency:
                    a,b=any(s.emergency[:2]),any(s.emergency[2:])
                    if a!=b: requested=Phase.NS if a else Phase.EW; reason='emergency_candidate'
                    elif a and b: reason='conflicting_emergency_candidates'
            else:
                requested=opposite(current) if elapsed>=t.fixed else current; reason='invalid_or_stale_fallback'
            if elapsed>=t.maximum: requested=opposite(current); reason='max_green_fairness'
            if requested!=current and elapsed>=t.minimum:
                self.target=requested; self.phase=Phase.NY if current==Phase.NS else Phase.EY; self.entered=now
            elif requested!=current: reason='minimum_green_hold'
        elif self.phase in (Phase.NY,Phase.EY):
            reason='yellow_clearance'
            if elapsed>=t.yellow: self.phase=Phase.RED; self.entered=now
        elif self.phase==Phase.RED:
            reason='all_red_clearance'
            if elapsed>=t.clearance: self.phase=self.target; self.entered=now
        return Decision(self.node,now,self.phase,requested,reason,now-self.entered,valid)
