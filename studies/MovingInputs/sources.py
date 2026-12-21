"""Rebuild the anonymized catalog from two public revisions. Optional --bodies for derive.py."""
from pathlib import Path
import csv, hashlib, sys, time
import duckdb, requests
R=['a3848a2a812d5d4d0f08003fac3c8eac40805962','11e7900cdcac61bc4daf59e65feb238acda98fbf']
PQ=['e26aeea5542ece91356d51cfb4d2f46cdb0ac86ab311b825b8d67bc06cbe4d9f','f8422fab9b21d90c0ee5f0659842ab666d418cb8940842918f9f4b0df7ae0202']
BASE='https://huggingface.co/datasets/openai/gdpval/resolve/'
def sha(data):return hashlib.sha256(data).hexdigest()
def get(url):
 r=requests.get(url,timeout=100);r.raise_for_status();return r
def source(t):
 rev=R[t]
 url='https://huggingface.co/api/datasets/openai/gdpval/tree/'+rev+'/reference_files?recursive=true&expand=false&limit=1000'
 rows=[]
 while url:
  r=get(url);rows.extend(r.json());url=r.links.get('next',{}).get('url')
 m={x['path']:(x.get('lfs',{}).get('oid',x['oid']),str(x['size'])) for x in rows if x['type']=='file'}
 p=Path('cache/v'+str(t)+'.parquet')
 if not p.is_file():p.write_bytes(get(BASE+rev+'/data/train-00000-of-00001.parquet').content)
 assert sha(p.read_bytes())==PQ[t]
 q=duckdb.read_parquet(str(p));v={r[0]:dict(zip(q.columns,r))for r in q.fetchall()}
 return v,m
def main():
 Path('cache').mkdir(exist_ok=True)
 (a,m),(b,n)=map(source,range(2))
 assert a.keys()==b.keys() and len(a)==220 and len(m)==262 and len(n)==301
 ref=[]
 for i in a:
  assert a[i]['prompt']==b[i]['prompt']
  assert [BASE+'main/'+k for k in a[i]['reference_files']]==a[i]['reference_file_urls']
  for t,v in enumerate((a,b)):
   for idx,k in enumerate(v[i]['reference_files']or [None]):
    ref.append([i,v[i]['occupation'],'v'+str(t),str(idx),sha(k.encode()) if k else '',*m.get(k,['','']),*n.get(k,['',''])])
 assert ref==list(csv.reader(open('inputs.csv')))[1:]
 print('Verified both source tables, 220 prompt matches and all public reference IDs.')
 if '--bodies'in sys.argv:
  for k in m:
   if m[k]==n[k]:continue
   for rev,label in zip(R,(R[0],'main')):
    p=Path('cache',sha(k.encode())[:24]+'.'+label)
    if not p.exists():
     time.sleep(.55);p.write_bytes(get(BASE+rev+'/'+k).content)
  print('Inputs cached under hashed paths. The main suffix denotes the frozen newer revision.')
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 main()
