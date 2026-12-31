from pathlib import Path
import sys,json,hashlib,shutil,re,datetime,subprocess,concurrent.futures,os
import requests
from bs4 import BeautifulSoup as BS
import pymupdf
R=Path(__file__).resolve().parents[1]; S=R/'sources'; X=R/'extracted'; S.mkdir(exist_ok=True); X.mkdir(exist_ok=True)
old=R.parent/'encoder-free'; sha=lambda d: hashlib.sha256(d).hexdigest()
# Published reports + first-party cards. Use PDF pages for stable locations; keep exact bytes and fetch history.
base={k:'https://arxiv.org/pdf/'+v for k,v in dict(fire2='2603.10420',fire1='2501.14350',af3='2507.08128',af2='2503.03983',whisper='2212.04356',wav2vec='2006.11477',hubert='2106.07447',wavlm='2110.13900',beats='2212.09058',salmonn='2310.13289',clap='2211.06687',qwen2='2407.10759',qwen1='2311.07919',usm='2303.01037',speechgpt='2305.11000',spirit='2402.05755',wavllm='2404.00656').items()}
base.update({'af_repo':'https://raw.githubusercontent.com/NVIDIA/audio-flamingo/main/README.md','af_card':'https://huggingface.co/nvidia/audio-flamingo-3/raw/main/README.md','fire_repo':'https://raw.githubusercontent.com/FireRedTeam/FireRedASR2S/main/README.md','faed_card':'https://huggingface.co/FireRedTeam/FireRedASR2-AED/raw/main/README.md','fllm_card':'https://huggingface.co/FireRedTeam/FireRedASR2-LLM/raw/main/README.md','wh3_card':'https://huggingface.co/openai/whisper-large-v3/raw/main/README.md','q3asr_card':'https://huggingface.co/Qwen/Qwen3-ASR-1.7B/raw/main/README.md','granite_card':'https://huggingface.co/ibm-granite/granite-speech-3.3-8b/raw/main/README.md','h200':'https://www.nvidia.com/en-us/data-center/h200/','h100':'https://www.nvidia.com/en-us/data-center/h100/','a100':'https://www.nvidia.com/en-us/data-center/a100/','atlas':'https://www.hiascend.com/hardware/ai-server/train-800t-a2','v100':'https://images.nvidia.com/content/technologies/volta/pdf/volta-v100-datasheet-update-us-1165301-r5.pdf'})
more=R/'scripts/extra.json'
if more.exists():base.update(json.loads(more.read_text()))
original_manifest=old/'sources/manifest.json'
legacy_manifest=R/'legacy/source-manifest.json'
items={r['file']:r for r in json.loads((original_manifest if original_manifest.exists() else legacy_manifest).read_text())['sources']}
legacy='gemtrv.html gemma.txt gemconfig.json ink.txt inkr.html inkconfig.json inkprocessor.json ink2site.html melv.html mspv.html dmelv.html cardv.html implv.html probev.html dota_v.html ntt.html qwen.html nemopage.html mimopage.html openai4o.html ding.html'.split()
for name in legacy:
 r=items[name]; src=old/'sources'/name; dst=S/name
 if src.is_file():
  assert sha(src.read_bytes())==r['sha256']; shutil.copy2(src,dst)
 assert dst.is_file() and sha(dst.read_bytes())==r['sha256'],name
for n in ['audio-encoder-free.pdf','audio-encoder-free.md','audio-encoder-free.html','README.md']:
 if (old/n).is_file(): shutil.copy2(old/n,R/'legacy'/n)
 assert (R/'legacy'/n).is_file(),n
if original_manifest.is_file():shutil.copy2(original_manifest,legacy_manifest)
# Text extraction: preserve tables in arXiv HTML; pdf layout via poppler if present.
def extract(p,k):
 d=p.read_bytes(); ext=p.suffix
 if ext=='.pdf':
  doc=pymupdf.open(stream=d,filetype='pdf'); meta=doc.metadata; pages=len(doc)
  if shutil.which('pdftotext'):
   txt=subprocess.run(['pdftotext','-layout',str(p),'-'],stdout=subprocess.PIPE,check=True).stdout.decode(); chunks=txt.split('\f'); txt='\n'.join(f'=== PDF PAGE {i} ===\n{a}' for i,a in enumerate(chunks,1) if a.strip())
  else:
   txt='\n'.join(f'=== PDF PAGE {i} ===\n'+page.get_text(sort=True) for i,page in enumerate(doc,1))
  title=meta.get('title') or ''
 elif ext=='.html':
  soup=BS(d,'html.parser'); title=soup.title.get_text(' ',strip=True) if soup.title else ''; root=soup.select_one('article.ltx_document') or soup.select_one('main') or soup
  for t in root.select('script,style,noscript,svg,nav,footer'):t.decompose()
  for t in root.select('tr'):t.append(' |END_ROW| ')
  txt='\n'.join(' '.join(x.split()) for x in root.stripped_strings) if not root.select_one('.ltx_para') else '\n'.join(' '.join(el.stripped_strings) for el in root.select('h1,h2,h3,h4,h5,.ltx_para,table,figcaption') if not el.find_parent(class_='ltx_para'))
  pages=None
 else:
  # Plain text / JSON are already searchable in sources/. Do not duplicate them.
  return '',None
 (X/(k+'.txt')).write_text(txt);return title,pages
manifestfile=S/'manifest.json'; records=json.loads(manifestfile.read_text()) if manifestfile.exists() else {}
for n in legacy:
 k=n.split('.')[0]; title,pages=extract(S/n,k);records[k]={**items[n],'kind':'legacy-primary','retrieved':'2026-11-26','title':title,'pages':pages}
def get(item):
 k,url=item; cached=records.get(k)
 if cached and 'file' in cached and cached.get('url')==url and (S/cached['file']).exists() and sha((S/cached['file']).read_bytes())==cached['sha256']:return k,cached
 try:
  r=requests.get(url,timeout=(8,80),headers={'User-Agent':'Mozilla/5.0 (compatible; research document archiver)'});r.raise_for_status(); d=r.content; tp=r.headers.get('content-type',''); ext='.pdf' if d.startswith(b'%PDF') else '.html' if 'html' in tp else '.json' if 'json' in tp or url.endswith('.json') else '.txt'
  if '/pdf/' in url or url.endswith('.pdf'): assert ext=='.pdf','wrong payload, expected PDF'
  assert len(d)>150; dst=S/(k+ext);dst.write_bytes(d);title,pages=extract(dst,k);return k,dict(url=url,final_url=r.url,file=dst.name,bytes=len(d),sha256=sha(d),retrieved=datetime.date.today().isoformat(),title=title,pages=pages,kind='new-primary')
 except Exception as ex:return k,dict(url=url,error=str(ex))
with concurrent.futures.ThreadPoolExecutor(5) as pool:
 for k,r in pool.map(get,base.items()): records[k]=r; print(k,r.get('title','')[:90],r.get('pages'),r.get('error',''),flush=True)
manifestfile.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
