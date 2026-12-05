"""Linked finite-capacity queue model, synthetic only; no claim of road realism."""
from collections import deque, Counter
from dataclasses import dataclass,asdict
import random, math
from .engine import Controller, State, Phase, DIRECTIONS

PCU={'car':1.0,'motorcycle':.5,'bus':2.5,'truck':2.5,'ambulance':1.0}
NODES=('NW','NE','SW','SE')
LINKS={('NW',1):'SW',('NW',2):'NE',('NE',1):'SE',('NE',3):'NW',('SW',0):'NW',('SW',2):'SE',('SE',0):'NE',('SE',3):'SW'}
# Lane index is direction of travel; a through vehicle keeps the same index.
@dataclass(frozen=True)
class Vehicle:
    id:int; born:int; kind:str

SCENARIOS=('balanced','mixed','surge','blocked','emergency','sensor_loss')
def percentile(values,p):
    if not values:return None
    v=sorted(values);return v[max(0,math.ceil(p*len(v))-1)]

def demand(seed,ticks,scenario):
    if scenario not in SCENARIOS: raise ValueError('unknown scenario')
    rng=random.Random(seed); trace=[]; ident=0
    for t in range(ticks):
        row=[]
        for n in NODES:
            for i in range(4):
                if (n, i^1) in LINKS: continue # only boundary ingress
                prob=.28 if scenario=='balanced' else (.55 if i<2 else .22)
                if scenario=='surge' and ticks//3<=t<2*ticks//3: prob=.78
                if rng.random()<prob:
                    kind=rng.choices(('car','motorcycle','bus','truck'),(.45,.4,.1,.05))[0]
                    if scenario=='emergency' and t%37==0:kind='ambulance'
                    row.append((n,i,Vehicle(ident,t,kind)));ident+=1
        if scenario=='emergency' and t%41==0:
            row.append(('NW',1,Vehicle(ident,t,'ambulance')));ident+=1
        trace.append(row)
    return trace

class Network:
    def __init__(self,seed=42,ticks=300,scenario='mixed',policy='actuated',capacity=24,emergency=True):
        if type(ticks) is not int or not 1<=ticks<=100000 or type(capacity) is not int or capacity<1:raise ValueError('invalid size')
        self.seed=seed;self.ticks=ticks;self.scenario=scenario;self.policy=policy;self.capacity=capacity
        self.trace=demand(seed,ticks,scenario);self.q={n:[deque() for _ in range(4)] for n in NODES};self.pending={n:[deque() for _ in range(4)] for n in NODES}
        self.controllers={n:Controller(n,policy,emergency=emergency) for n in NODES}; self.now=0;self.arrived=0;self.completed=[];self.emergency_completed=[];self.emergency_arrivals=0;self.integral=0;self.peak=0;self.samples=[];self.blocked=0;self.reasons=Counter();self.events=deque(maxlen=300);self.invalid=0;self.violations=0;self.previous={}
    def state(self,n):
        q=self.q[n];return State(n,self.now,tuple(map(len,q)),tuple(len(self.q[LINKS[n,i]][i]) if (n,i) in LINKS else 0 for i in range(4)),tuple(sum(PCU[v.kind] for v in lane) for lane in q),tuple(any(v.kind=='ambulance' for v in lane) for lane in q),0.1 if self.scenario=='sensor_loss' and n=='NW' and self.ticks//3<=self.now<2*self.ticks//3 else 1.0)
    def step(self):
        t=self.now
        if t>=self.ticks:raise StopIteration
        for n,i,v in self.trace[t]:self.pending[n][i].append(v);self.arrived+=1;self.emergency_arrivals+=v.kind=='ambulance'
        for n in NODES:
            for i in range(4):
                while self.pending[n][i] and len(self.q[n][i])<self.capacity:self.q[n][i].append(self.pending[n][i].popleft())
        states={n:self.state(n) for n in NODES}; decisions={n:self.controllers[n].tick(t,states[n]) for n in NODES}
        # Snapshot capacity before transfers; one incoming link per lane. No double-hop per tick.
        transfers=[]
        for n,d in decisions.items():
            self.reasons[d.reason]+=1; self.invalid+=not d.valid
            prev=self.previous.get(n)
            if prev and ((prev.phase==Phase.NS and d.phase not in (Phase.NS,Phase.NY)) or (prev.phase==Phase.EW and d.phase not in (Phase.EW,Phase.EY)) or (prev.phase in (Phase.NY,Phase.EY) and d.phase not in (prev.phase,Phase.RED)) or (prev.phase==Phase.RED and d.phase not in (Phase.RED,Phase.NS,Phase.EW))):self.violations+=1
            if prev and prev.phase!=d.phase:self.events.append(asdict(d))
            self.previous[n]=d
            for i in ((0,1) if d.phase==Phase.NS else (2,3) if d.phase==Phase.EW else ()):
                if not self.q[n][i]:continue
                dest=LINKS.get((n,i))
                if dest and (len(self.q[dest][i])>=self.capacity or (self.scenario=='blocked' and (n,i)==('NW',2) and self.ticks//3<=t<2*self.ticks//3)):
                    self.blocked+=1;continue
                transfers.append((dest,i,self.q[n][i].popleft()))
        for dest,i,v in transfers:
            if dest:self.q[dest][i].append(v)
            else:
                self.completed.append(t-v.born+1)
                if v.kind=='ambulance':self.emergency_completed.append(t-v.born+1)
        remaining=sum(len(x) for n in NODES for x in self.q[n]+self.pending[n]);self.integral+=remaining;self.peak=max(self.peak,remaining);self.samples.append(remaining)
        assert self.arrived==len(self.completed)+remaining
        assert all(len(l)<=self.capacity for lanes in self.q.values() for l in lanes)
        self.now+=1
        return {'mode':'SYNTHETIC','tick':t,'nodes':[{**asdict(states[n]),'decision':asdict(decisions[n]),'queued_after':sum(map(len,self.q[n]))} for n in NODES],'arrivals':self.arrived,'completed':len(self.completed),'remaining':remaining,'blocked':self.blocked,'invalid_samples':self.invalid,'events':list(self.events)[-20:]}
    def summary(self):
        remaining=self.arrived-len(self.completed)
        return {'evidence':'synthetic_linked_queue','seed':self.seed,'scenario':self.scenario,'policy':self.policy if isinstance(self.policy,str) else 'learned','ticks':self.now,'arrived':self.arrived,'completed':len(self.completed),'remaining':remaining,'queue_vehicle_ticks':self.integral,'peak_queued':self.peak,'p95_queued':percentile(self.samples,.95),'completed_mean_trip_ticks':sum(self.completed)/len(self.completed) if self.completed else None,'emergency_arrivals':self.emergency_arrivals,'emergency_completed':len(self.emergency_completed),'emergency_mean_trip_ticks':sum(self.emergency_completed)/len(self.emergency_completed) if self.emergency_completed else None,'spillback_blocks':self.blocked,'invalid_samples':self.invalid,'transition_violations':self.violations}

def run(**kwargs):
    n=Network(**kwargs)
    for _ in range(n.ticks):n.step()
    return n.summary()
