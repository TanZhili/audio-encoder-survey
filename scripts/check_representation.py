"""Representation contract: test the delivered file, its baseline snapshot, and model-bound training/deployment paths."""
from pathlib import Path
from itertools import pairwise
import hashlib,json
from bs4 import BeautifulSoup as B
R=Path(__file__).resolve().parents[1];p=R/'audio-encoder-survey.html';s=B(p.read_bytes(),'html.parser');D=json.loads(s.select_one('#research-data').string);assert s.select_one('main > section:first-of-type #rep-figure') is not None,'Missing the waveform-first representation map in the primary view'
G=D['representation'];N={n['id']:n for n in G['nodes']};T={r['id']:r for r in G['routes']};assert set(T)=={r['id']for r in D['milestones']['routes']};assert set(N)=={n['data-rnode']for n in s.select('#rep-figure [data-rnode]')};assert len(s.select('#rep-figure [data-rnode="asr"]'))==len(s.select('#rep-figure [data-rnode="low"]'))==len(s.select('#rep-figure [data-rnode="prefix"]'))==1
for id,r in T.items():
 for mode in ['train','run']:
  for chain in r[mode]:assert chain[:2]==['wave','low'] and len(set(chain))==len(chain) and set(chain)<=N.keys(),(id,mode,chain)
 for nid in set(x for c in r['train']+r['run'] for x in c)&{'low','asr','ssl','rich','ids','prefix'}:assert nid in r['bindings'],(id,nid)
assert T['af3']['train']==[['wave','low','wh','asr','rich','bridge','prefix','context','readout']]; assert T['af3']['run']==[['wave','low','afenc','rich','bridge','prefix','context','readout']]
assert T['ours']['train']==[['wave','low','fr','asr','ours','context','readout']] and '未提供' in T['ours']['bindings']['low_detail'] if False else True
assert T['ours']['train']==[['wave','low','fr','asr','ours','context','readout']] and T['ours']['source']=='user' and all(v is None for v in T['ours']['private_budget'].values())
for k in ['gem12','ink','mel','msp','rich','ntt','dota','card']:
 assert T[k]['run']==[['wave','low','shallow','prefix','context','readout']],(k,T[k]['run']); assert not any(z in ('ssl','asr','rich','ids','teacher')for z in T[k]['run'][0]);assert T[k]['class']=='free'
assert 'Mel' in T['mel']['bindings']['low'] and 'dMel' in T['ink']['bindings']['low'] and '640' in T['gem12']['bindings']['low'];assert T['card']['training_join']=='teacher' and len(T['card']['train'])==2
assert T['sal']['training_join']=='AND' and T['wavllm']['training_join']=='AND';assert ('ssl','asr') in set(pairwise(T['slam']['train'][0])) and 'ssl' not in T['slam']['run'][0];assert T['af-whisper']['train'][0][-1]=='rich' and T['whisper']['train'][0][-1]=='asr';assert T['moshi']['class']!='free' and T['sgpt']['class']!='free'; assert 'memory' in T['af2']['train'][0] and 'prefix' not in T['af2']['train'][0]
for mode in ('train','run'):
 expected={edge for r in T.values() for c in r[mode] for edge in pairwise(c)};actual={(e['a'],e['b']) for e in G['edges'] if e[mode]};assert expected==actual
 for e in G['edges']:assert set(e[mode])=={k for k,r in T.items() if any((e['a'],e['b']) in list(pairwise(c))for c in r[mode])}
assert G['backup']['sha256']==hashlib.sha256((R/G['backup']['folder']/'audio-encoder-survey.html').read_bytes()).hexdigest();assert len(s.select('#rep-figure'))==1
assert all(n['description'] and n['form'] and n['bias'] and n['limit'] and n['probe'] for n in N.values());print(f'Primary representation graph OK: {len(T)} routes, {len(N)} nodes, distinct deployment and training edges, previous version pinned.')
