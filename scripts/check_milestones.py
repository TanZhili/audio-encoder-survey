"""Acceptance contract for the *shared-capability* graph, not the checkpoint atlas."""
import json,hashlib,re,collections
from itertools import pairwise
from pathlib import Path
from bs4 import BeautifulSoup as BS
R=Path(__file__).resolve().parents[1];report=R/'audio-encoder-survey.html';s=BS(report.read_bytes(),'html.parser');pkg=json.loads(s.select_one('#research-data').string)
fig=s.select_one('#milestone-figure');assert fig is not None, 'The default report does not contain the merged milestone graph'
g=pkg['milestones'];nodes={n['id']:n for n in g['nodes']};routes={r['id']:r for r in g['routes']};es={(e['a'],e['b']):e for e in g['edges']}; old={r['id'] for r in pkg['lineage']['routes']};groups=set(g['scope_model_ids']);assert groups==set(pkg['lineage']['scope_model_ids'])
assert set(routes)>=old|{'ours'} and groups=={grp for r in g['routes']for grp in r['groups']};assert len(fig.select('[data-mid="asr"]'))==1 and nodes['asr']['kind']=='state';assert len(s.select('#map #milestone-figure'))==1
expected={'af3':['start','wh-aed','asr','describe','llm','af3-product'],'af-whisper':['start','wh-aed','asr','describe'],'whisper':['start','wh-aed','asr'],'ours':['start','fire-aed','asr','ours-connect','llm','ours-product']};
for k,c in expected.items():assert routes[k]['chains']==[c],k
assert routes['ours']['source']=='user' and routes['ours']['selection']['asr']=='FireRedASR2-AED encoder' and routes['af3']['selection']['asr']=='Whisper large-v3 encoder' and routes['af-whisper']['selection']['asr']=='Whisper large-v3 encoder'
assert 'af3' not in es['asr','ours-connect']['routes'] and 'ours' not in es['asr','describe']['routes'];assert es['fire-aed','asr']['routes'] and es['wh-aed','asr']['routes']
assert not any('asr' in c for k in ('seed','af2','music','moshi','mel','ntt','gem12','card') for c in routes[k]['chains']);assert routes['sal']['merge']=='AND' and routes['wavllm']['merge']=='AND' and routes['firered']['merge']=='OR';assert not any('stamp' in c for c in routes['ours']['chains']);assert not any(a=='stamp' for a,b in es)
assert routes['ours']['private_budget']=={'data':None,'labels':None,'device':None,'n':None,'wall':None,'training_completed':None}
assert set(nodes)=={k for r in routes.values() for c in r['chains'] for k in c};assert set(es)=={p for r in routes.values() for c in r['chains'] for p in pairwise(c)};assert set(nodes)=={x['data-mid'] for x in fig.select('[data-mid]')};assert set(es)=={(x['data-from'],x['data-to'])for x in fig.select('[data-from][data-to]')};
for p,e in es.items():assert set(e['routes'])=={r['id']for r in routes.values() if any(p in list(pairwise(c))for c in r['chains'])}
for r in routes.values():
 assert all(c[0]=='start' and len(c)==len(set(c)) for c in r['chains']);assert all(set(r['selection'])>=set(c)&{'asr','continuous','units','shallow-state'} for c in r['chains'])
for n in nodes.values():
 assert n['title'] and n['lines'] and n['note'];assert all(x['key'] in pkg['sources'] for x in n['refs']);assert all(s.find(id='stage-'+k) for k in n['stage_links'])
assert fig.find_parent('details')['id']=='shared-atlas' and not s.select_one('#shared-atlas').has_attr('open') and s.select_one('#six-map').find_parent('details') is None, 'Six-stage view first, original shared graph retained in its own section'
assert all(k in fig.get_text(' ',strip=True) for k in ['随机初始化','ASR encoder','AF-Whisper','FireRedASR2','自研','512','128','20 万','不合并权重']);
# A branch may cross the page, but cannot create a cycle or go through another training node.
ins=collections.Counter(b for a,b in es);queue=[k for k in nodes if not ins[k]];seen=[]
while queue:
 k=queue.pop();seen.append(k)
 for a,b in es:
  if a==k:
   ins[b]-=1
   if not ins[b]:queue.append(b)
assert set(seen)==set(nodes)
print('Capability DAG verified:',len(nodes),'shared-state/training nodes,',len(es),'legal edges;',len(old),'public checkpoint views + one project route.',hashlib.sha256(report.read_bytes()).hexdigest()[:16])
