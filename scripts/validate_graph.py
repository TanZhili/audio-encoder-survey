"""Acceptance tests on the actual HTML: a directed graph, not a renamed lane table."""
from pathlib import Path
from bs4 import BeautifulSoup as B
import json, collections,sys
R=Path(__file__).resolve().parents[1]; s=B((R/'audio-encoder-survey.html').read_bytes(),'html.parser');pkg=json.loads(s.select_one('#research-data').string)
assert 'lineage' in pkg, 'Missing linked stage graph in the published report'
g=pkg['lineage']; n={x['id']:x for x in g['nodes']}; traces={x['id']:x for x in g['routes']}; edges={tuple(e) for e in g['edges']}; a=s.select_one('#route-figure');assert a and a.select('[data-edge-from]') and a.select('[data-node]')
for k in ('w3','afw','af3base','afchat','fr-aed','fr-ts','fr-llm','hybrid','rw-llm','luise','seed-llm','whv2','beats','salmonn','q2audio'):
 assert k in n,k
for e in [('w3','afw'),('afw','af3base'),('af3base','afchat'),('w3','q2audio'),('fr-aed','fr-ts'),('fr-aed','fr-llm'),('hybrid','rw-llm'),('luise','seed-llm'),('whv2','salmonn'),('beats','salmonn')]: assert e in edges,e
assert not any(a=='fr-ts' for a,b in edges); assert ('afw','q2audio') not in edges
for tid,fin in [('whisper','w3'),('af-whisper','afw'),('af3','af3base'),('af3-chat','afchat')]:
 t=traces[tid];assert t['chains']==[['audio','w3','afw','af3base','afchat'][:['audio','w3','afw','af3base','afchat'].index(fin)+1]],tid
assert n['afw']['res']==['af512'] and n['af3base']['res']==['af128'];assert '13,246,961' in n['afw']['data'];assert '400' in n['w3']['data'] and '100' in n['w3']['data'];assert n['w3']['res']==['nd'];assert n['fr-llm']['res']==['nd'];assert '20 万' in n['fr-aed']['data'];assert '770 万' in n['luise']['data']
full_models=set(g['scope_model_ids']);coverage={m for t in traces.values() for m in t['groups']}
# The graph covers the three original route ledgers, not routes-frontier.psv.
expected={row[1:].split('|')[0] for name in ('core','systems','extensions')
          for row in (R/'ledger'/f'routes-{name}.psv').read_text().splitlines() if row.startswith('@')}
assert full_models==expected and full_models<={m['id'] for m in pkg['models']}
assert coverage==full_models,(full_models-coverage,coverage-full_models)
assert set(n)=={v for t in traces.values() for c in t['chains'] for v in c}; assert all(set(t['groups'])<=full_models for t in traces.values());assert edges=={(a,b)for t in traces.values() for c in t['chains'] for a,b in zip(c,c[1:])};assert len(n)==len(g['nodes']) and len(traces)==len(g['routes']);
for t in traces.values():
 for c in t['chains']:
  assert c[0]=='audio' and len(set(c))==len(c)
for node in n.values():
 if node['id']=='audio':continue
 assert all(node.get(f) for f in ['title','type','task','data','stages','res']);assert all(s.find(id=f'stage-{key}') for key in node['stages']);assert set(node['res'])<=pkg['resources'].keys()
# Shared DAG must be acyclic across different routes, not just within each path.
ind={k:0 for k in n};outs=collections.defaultdict(list)
for a,b in edges: ind[b]+=1;outs[a].append(b)
queue=[k for k,v in ind.items() if not v];order=[]
while queue:
 k=queue.pop();order.append(k)
 for j in outs[k]:
  ind[j]-=1
  if not ind[j]:queue.append(j)
assert set(order)==set(n)
print('Lineage graph verified:',len(n),'vertices,',len(edges),'directed edges,',len(traces),'model paths,',len(coverage),'model groups.')
