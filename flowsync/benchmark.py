import csv,json,platform,sys,statistics,random,time,argparse
from pathlib import Path
from .network import run,SCENARIOS

def ci(values):
    r=random.Random(101); n=len(values); means=sorted(statistics.mean(r.choices(values,k=n)) for _ in range(2000));return [means[49],means[1949]]

def benchmark(out,ticks=240,seeds=10,learned=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);rows=[];start=time.perf_counter()
    policies=['fixed','actuated','count','weighted','pressure']+([learned] if learned else [])
    for scenario in SCENARIOS:
        for seed in range(1000,1000+seeds):
            for p in policies:rows.append(run(seed=seed,ticks=ticks,scenario=scenario,policy=p))
    with (out/'runs.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    summaries=[]
    for s in SCENARIOS:
        base={r['seed']:r for r in rows if r['scenario']==s and r['policy']=='actuated'}
        for p in dict.fromkeys(r['policy'] for r in rows):
            group=[r for r in rows if r['scenario']==s and r['policy']==p];delta=[r['queue_vehicle_ticks']-base[r['seed']]['queue_vehicle_ticks'] for r in group]
            summaries.append({'scenario':s,'policy':p,'runs':len(group),'mean_completed':statistics.mean(r['completed'] for r in group),'mean_remaining':statistics.mean(r['remaining'] for r in group),'mean_queue_vehicle_ticks':statistics.mean(r['queue_vehicle_ticks'] for r in group),'paired_queue_delta_vs_actuated':statistics.mean(delta),'bootstrap_95ci':ci(delta),'transition_violations':sum(r['transition_violations'] for r in group)})
    result={'evidence':'synthetic_only','runs':len(rows),'ticks':ticks,'seeds':list(range(1000,1000+seeds)),'python':sys.version,'platform':platform.platform(),'elapsed_seconds':time.perf_counter()-start,'summaries':summaries,'limitations':'Fixed horizon, no warm-up/cool-down, no pedestrians/turns/emissions; unfinished vehicles retained in queue integral. Bootstrap exploratory, no multiplicity correction.'}
    (out/'summary.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='research/linked');p.add_argument('--ticks',type=int,default=240);p.add_argument('--seeds',type=int,default=10);p.add_argument('--model');a=p.parse_args();learned=None
    if a.model:
        from .learning import load_policy
        learned=load_policy(a.model)
    print(json.dumps({k:v for k,v in benchmark(a.out,a.ticks,a.seeds,learned).items() if k!='summaries'},indent=2))
