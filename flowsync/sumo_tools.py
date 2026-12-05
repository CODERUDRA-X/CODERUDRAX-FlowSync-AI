"""Generate explicit straight-movement grid inputs for netconvert; offline only.
Actual SUMO integration requires netconvert/sumo/traci; never claim execution without them.
"""
import argparse,subprocess,shutil,xml.etree.ElementTree as ET
from pathlib import Path

def generate(path,size=2):
    if size not in (1,2,3):raise ValueError('size must be 1,2,3')
    p=Path(path);p.mkdir(parents=True,exist_ok=True);nodes=ET.Element('nodes');edges=ET.Element('edges');con=ET.Element('connections');routes=ET.Element('routes')
    coords={(x,y) for x in range(size) for y in range(size)};boundary={(x,-1) for x in range(size)}|{(x,size) for x in range(size)}|{(-1,y) for y in range(size)}|{(size,y) for y in range(size)}
    def nid(x,y):return f'n{x+1}_{y+1}'
    def eid(a,b):return nid(*a)+'__'+nid(*b)
    for x,y in sorted(coords|boundary):ET.SubElement(nodes,'node',id=nid(x,y),x=str(x*150),y=str(y*150),type='traffic_light' if (x,y) in coords else 'priority')
    dirs=((1,0),(-1,0),(0,1),(0,-1));allnodes=coords|boundary
    for a in sorted(allnodes):
        for dx,dy in dirs:
            b=(a[0]+dx,a[1]+dy)
            if b in allnodes and (a in coords or b in coords):ET.SubElement(edges,'edge',id=eid(a,b),**{'from':nid(*a),'to':nid(*b),'numLanes':'1','speed':'10'})
    for a in sorted(coords):
        for dx,dy in dirs:
            before=(a[0]-dx,a[1]-dy);after=(a[0]+dx,a[1]+dy);ET.SubElement(con,'connection',**{'from':eid(before,a),'to':eid(a,after),'fromLane':'0','toLane':'0'})
    ET.SubElement(routes,'vType',id='car',length='5',maxSpeed='10');idx=0
    for a in sorted(boundary):
        for dx,dy in dirs:
            b=(a[0]+dx,a[1]+dy)
            if b not in coords:continue
            seq=[eid(a,b)]
            while b in coords:
                c=(b[0]+dx,b[1]+dy);seq.append(eid(b,c));b=c
            rid=f'r{idx}';ET.SubElement(routes,'route',id=rid,edges=' '.join(seq));ET.SubElement(routes,'flow',id=f'f{idx}',route=rid,type='car',begin='0',end='300',period='5');idx+=1
    for name,obj in [('grid.nod.xml',nodes),('grid.edg.xml',edges),('grid.con.xml',con),('grid.rou.xml',routes)]:ET.indent(obj);ET.ElementTree(obj).write(p/name,encoding='utf-8',xml_declaration=True)
    cfg=ET.Element('configuration');inp=ET.SubElement(cfg,'input');ET.SubElement(inp,'net-file',value='grid.net.xml');ET.SubElement(inp,'route-files',value='grid.rou.xml');tm=ET.SubElement(cfg,'time');ET.SubElement(tm,'end',value='600');ET.ElementTree(cfg).write(p/'grid.sumocfg',encoding='utf-8',xml_declaration=True)
    return p

def build(path,size):
    p=generate(path,size);exe=shutil.which('netconvert')
    if not exe:raise RuntimeError('netconvert unavailable; XML inputs generated, network not validated')
    subprocess.run([exe,'--node-files','grid.nod.xml','--edge-files','grid.edg.xml','--connection-files','grid.con.xml','--output-file','grid.net.xml','--no-turnarounds','true'],cwd=p,check=True,timeout=120)
    tree=ET.parse(p/'grid.net.xml');tls=tree.findall('tlLogic')
    if len({x.get('id') for x in tls})!=size*size:raise RuntimeError('unexpected signalized junction count')
    return p
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',default='configs/sumo/grid2');a.add_argument('--size',type=int,default=2);a.add_argument('--build',action='store_true');v=a.parse_args();print((build if v.build else generate)(v.out,v.size))
