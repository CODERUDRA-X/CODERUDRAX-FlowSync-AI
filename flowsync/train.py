"""Exploratory shared-parameter PPO over synchronized linked-queue transitions."""
import argparse,json,random,time
from pathlib import Path
from .engine import FEATURES,features,Phase,GREENS
from .network import Network,NODES

def train(out,episodes=24,ticks=160,seed=19):
    import torch
    from torch import nn
    torch.set_num_threads(1);torch.manual_seed(seed);random.seed(seed)
    actor=nn.Linear(len(FEATURES),2);critic=nn.Linear(len(FEATURES),1);opt=torch.optim.Adam(list(actor.parameters())+list(critic.parameters()),lr=.002)
    logs=[]
    for ep in range(episodes):
        # Only decisions for which the policy is invoked are stored; reward accumulated until next such decision.
        data={n:[] for n in NODES}; pending={}; elapsed={n:0 for n in NODES}
        def policy(s,p,e,t):
            x=torch.tensor(features(s,p,e,t),dtype=torch.float32)
            with torch.no_grad():
                dist=torch.distributions.Categorical(logits=actor(x));a=dist.sample();v=critic(x).item();lp=dist.log_prob(a).item()
            if s.node in pending:data[s.node].append(pending[s.node])
            pending[s.node]=[x,a.item(),lp,v,0.,0];return Phase.NS if a.item()==0 else Phase.EW
        net=Network(seed=seed*100+ep,ticks=ticks,scenario=('balanced','mixed','surge','blocked')[ep%4],policy=policy,emergency=False)
        for _ in range(ticks):
            s=net.step();reward=-s['remaining']/100
            for record in pending.values():record[4]+=(.99**record[5])*reward;record[5]+=1
        for n,r in pending.items():data[n].append(r)
        flat=[];adv=[];returns=[]
        for seq in data.values():
            gae=0.;nv=0.
            for r in reversed(seq):
                discount=.99**r[5];delta=r[4]+discount*nv-r[3];gae=delta+discount*.95*gae;flat.append(r);adv.append(gae);returns.append(gae+r[3]);nv=r[3]
        x=torch.stack([r[0] for r in flat]);a=torch.tensor([r[1] for r in flat]);old=torch.tensor([r[2] for r in flat]);g=torch.tensor(adv);ret=torch.tensor(returns);g=(g-g.mean())/(g.std()+1e-8)
        for _ in range(4):
            for ids in torch.randperm(len(a)).split(256):
                dist=torch.distributions.Categorical(logits=actor(x[ids]));ratio=(dist.log_prob(a[ids])-old[ids]).exp();loss=-torch.minimum(ratio*g[ids],ratio.clamp(.8,1.2)*g[ids]).mean()+.5*(critic(x[ids]).squeeze(-1)-ret[ids]).square().mean()-.01*dist.entropy().mean();opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(list(actor.parameters())+list(critic.parameters()),.5);opt.step()
        logs.append({'episode':ep,'samples':len(flat),'queue_vehicle_ticks':net.integral,'completed':len(net.completed),'remaining':net.arrived-len(net.completed)})
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'schema':'flowsync.linear_actor.v1','features':list(FEATURES),'weights':actor.weight.detach().tolist(),'bias':actor.bias.detach().tolist(),'training_seed':seed,'training_episodes':episodes,'training_ticks':ticks,'training_seeds':[seed*100+i for i in range(episodes)],'torch_version':torch.__version__,'status':'research_only'},indent=2));out.with_suffix('.training.json').write_text(json.dumps(logs,indent=2));return logs
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='research/models/shared-ppo.json');p.add_argument('--episodes',type=int,default=24);a=p.parse_args();print(train(a.out,a.episodes)[-1])
