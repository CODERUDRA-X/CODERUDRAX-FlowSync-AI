"""Optional local SUMO-only adapter for generated straight-through grids.
Not executed in the delivery environment: SUMO and TraCI unavailable.
No generic external connection or physical signal interface.
"""
import argparse,json,math,shutil,xml.etree.ElementTree as ET
from pathlib import Path
from .engine import Controller,State,Phase
from .sumo_tools import build

def axis_index(dx,dy):
    if abs(dx)>abs(dy):return 2 if dx>0 else 3
    if abs(dy)>abs(dx):return 0 if dy>0 else 1
    raise ValueError('ambiguous movement')

def signal_chars(phase,indices):
    states={Phase.NS:('G','r'),Phase.EW:('r','G'),Phase.NY:('y','r'),Phase.EY:('r','y'),Phase.RED:('r','r')}
    return ''.join(states[phase][0 if i<2 else 1] for i in indices)

def run_sumo(path,size=2,ticks=300,seed=42,policy='actuated'):
    if type(ticks) is not int or not 1<=ticks<=600:raise ValueError('tick range 1..600')
    p=build(path,size);exe=shutil.which('sumo')
    if not exe:raise RuntimeError('SUMO executable unavailable')
    import traci
    # Launch a fresh local simulator from generated inputs; no attach-to-existing connection.
    traci.start([exe,'-c',str((p/'grid.sumocfg').resolve()),'--seed',str(seed),'--step-length','1','--time-to-teleport','-1','--no-step-log','true'])
    try:
        ids=traci.trafficlight.getIDList();controllers={n:Controller(n,policy) for n in ids};mapping={}
        for n in ids:
            links=traci.trafficlight.getControlledLinks(n);indices=[];lanes=[set() for _ in range(4)]
            for group in links:
                if len(group)!=1:raise ValueError('unexpected grouped movement')
                incoming,outgoing,_=group[0];a,b=traci.lane.getShape(incoming)[0],traci.lane.getShape(incoming)[-1];c,d=traci.lane.getShape(outgoing)[0],traci.lane.getShape(outgoing)[-1];i=axis_index(b[0]-a[0],b[1]-a[1]);j=axis_index(d[0]-c[0],d[1]-c[1]);
                if i!=j:raise ValueError('non-straight controlled movement')
                indices.append(i);lanes[i].add((incoming,outgoing))
            if sorted(indices)!=[0,1,2,3]:raise ValueError('unexpected controlled links')
            mapping[n]=(indices,lanes)
        total_departed=total_arrived=queue_integral=0
        for t in range(ticks):
            for n,c in controllers.items():
                indices,lanes=mapping[n];q=tuple(sum(traci.lane.getLastStepHaltingNumber(a) for a,b in lane) for lane in lanes);down=tuple(sum(traci.lane.getLastStepHaltingNumber(b) for a,b in lane) for lane in lanes)
                d=c.tick(t,State(n,t,q,down,q,source='SIMULATION'));traci.trafficlight.setRedYellowGreenState(n,signal_chars(d.phase,indices));queue_integral+=sum(q)
            traci.simulationStep();total_departed+=traci.simulation.getDepartedNumber();total_arrived+=traci.simulation.getArrivedNumber()
        return {'evidence':'local_sumo_generated_grid','seed':seed,'ticks':ticks,'policy':policy,'junctions':len(ids),'departed_into_network':total_departed,'arrived':total_arrived,'not_arrived_after_insertion':total_departed-total_arrived,'queue_lane_ticks':queue_integral,'warning':'Pending insertion and trip censoring not fully evaluated; smoke run only.'}
    finally:traci.close()
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',default='configs/sumo/grid2');a.add_argument('--size',type=int,default=2);a.add_argument('--ticks',type=int,default=300);a.add_argument('--seed',type=int,default=42);a.add_argument('--policy',default='actuated');v=a.parse_args();print(json.dumps(run_sumo(v.out,v.size,v.ticks,v.seed,v.policy),indent=2))
