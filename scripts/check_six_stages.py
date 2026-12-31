"""Assertions on the independent, six-column reading of the delivered report."""
from pathlib import Path
from bs4 import BeautifulSoup
import json
R = Path(__file__).resolve().parents[1]
s = BeautifulSoup((R / 'audio-encoder-survey.html').read_bytes(), 'html.parser')
sections = [section.get('id') for section in s.select('main > section')]
assert sections[:4] == ['three-brief', 'three-budget', 'three-own', 'map']
assert s.select_one('main > section#map #six-map') and not s.select_one('details #six-map')
assert s.find(id='six-map').find_next(id='checkpoint-atlas'), 'Six-stage roadmap must precede the archived checkpoint diagram'
p = json.loads(s.select_one('#research-data').string)
g = p['six_stage']; routes = {r['id']: r for r in g['routes']}
assert [x['id'] for x in g['columns']] == ['acoustic', 'masked', 'asr', 'llmasr', 'general', 'spatial']
assert {'gy1', 'bj-pangu', 'gy2', 'whisper', 'af3', 'fire', 'omni', 'qasr', 'q30', 'mel-asr', 'mel-general', 'spatial-mi'} <= routes.keys()
assert len(g.get('transitions', [])) >= 8, 'Cross-stage transition budget summary must be present'
assert s.select_one('#six-transitions'), 'Cross-stage transition summary section must be rendered'
assert s.select_one('#six-map [data-six-route="gy1"]') and s.select_one('#six-map [data-six-route="bj-pangu"]') and s.select_one('#six-map [data-six-route="gy2"]')
assert s.select_one('#six-map [data-six-route="af3"]') and s.select_one('#six-map [data-six-route="spatial-mi"]')
for r in routes.values():
    assert r['stops'] and r['note'] and s.find(id='six-detail-'+r['id'])
    # Merged inputs must appear before their joint training stage in the written recipe, too.
    detail = s.find(id='six-detail-'+r['id'])
    order = [a['id'].removeprefix('six-record-'+r['id']+'-') for a in detail.select('article.six-record')]
    for a,b in r['edges']:
        assert order.index(a) < order.index(b), (r['id'],'recipe lists the downstream step before its input',a,b,order)
    for st in r['stops']:
        assert st['kind'] in ('input','train','reuse','side','plan')
        assert st['refs'] or st['kind'] == 'plan' or r['group'] == '自研路线'
        for sid in st['cards']:
            assert s.find(id='stage-'+sid), (r['id'],sid)
print('Six-column source-bound roadmap:',len(routes),'routes.')
