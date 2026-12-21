"""Offline recount. Run with --write to regenerate tasks.csv."""
import csv,collections,sys,hashlib
from pathlib import Path
def read(k):
 with open(k+'.csv',encoding='utf8') as fp:return list(csv.DictReader(fp))
def tally():
 data=collections.defaultdict(lambda:{'v0':[],'v1':[]})
 jobs={}
 for r in read('inputs'):
  i=r['id'];a=data[i][r['table']];jobs[i]=r['occupation']
  assert int(r['idx'])==len(a)
  if r['path']:a.append(r)
 files={(r['id'],r['idx']):r for r in read('files')}
 live={(r['id'],r['idx'],r['version']):r for r in read('replay-live')}
 tests=collections.defaultdict(list)
 for r in read('content'):
  assert int(r['diff'])==(r['old']!=r['new'])
  tests[r['id'],r['idx']].append(r)
 assert len(files)==262 and len(live)==124 and len(tests)==62
 assert sum(len(d['v1'])for d in data.values())==261
 def compare(p,q,sizes=False):
  def sig(group,ver):
   return sorted((int(r[ver+'_bytes']),''if sizes else r[ver+'_id'])for r in group)
  actual=sig(p,'new')
  return {(1,1):'both',(1,0):'old only',(0,1):'new only',(0,0):'neither'}[actual==sig(p,'old'),actual==sig(q,'new')]
 out=[]
 for i,d in data.items():
  p,q=d['v0'],d['v1'];changed=detected=0
  for r in p:
   k=i,r['idx'];a=files.pop(k)
   assert r['path']==a['path'] and a['new_commit']=='11e7900cdcac61bc4daf59e65feb238acda98fbf'
   if r['old_id']==r['new_id']:
    assert a['mode']=='head' and r['new_id']==a['new_etag'] and r['old_bytes']==r['new_bytes']
    continue
   assert a['mode']=='get' and a['old_commit']=='a3848a2a812d5d4d0f08003fac3c8eac40805962'
   changed+=1
   assert a['old_sha256']!=a['new_sha256'] and r['old_bytes']!=r['new_bytes']
   for t in ('old','new'):
    f=live.pop((*k,t));assert f['bytes']==r[t+'_bytes'] and f['sha256']==a[t+'_sha256']
   detected+=int(any(int(x['diff'])for x in tests.pop(k)))
  match=compare(p,q);assert match==compare(p,q,True)
  out.append([i,jobs[i],len(p),len(q),changed,detected,match])
 assert not files and not live and not tests
 assert len(data)==220 and sum(bool(x[2]) for x in out)==122
 assert sum(x[4] for x in out)==62 and sum(x[5]for x in out)==5
 assert sum(x[4]>0 for x in out)==20 and sum(x[5]>0 for x in out)==4
 counts=collections.Counter(r[-1]for r in out)
 assert counts=={'both':180,'old only':20,'new only':8,'neither':12}
 print(counts)
 return sorted(out,key=lambda r:(['neither','new only','old only','both'].index(r[-1]),-r[5],r[1],r[0]))
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 rows=tally()
 if '--write' in sys.argv:
  with open('tasks.csv','w',newline='')as fp:
   w=csv.writer(fp);w.writerow('id occupation old_count new_count changed detected match'.split());w.writerows(rows)
 assert [[str(x)for x in r] for r in rows]==[list(r.values())for r in read('tasks')]
 print('220 tasks, 262 URLs, 124 verified downloads, 5 files with differences in the selected content tests.')
