"""A name-matched stress test on TH1.0. Identifiers do not imply unchanged tasks."""
import json,csv,collections
from compare import write
def raw(file):
 with open('raw/'+file+'.jsonl')as f:
  for l in f:yield json.loads(l)
keys=sorted({r['task_id'] for r in raw('runs')});master=keys.copy()
old=collections.defaultdict(lambda:[0,0]);ids=set()
for r in raw('hist'):
 assert r['run_id'] not in ids;ids.add(r['run_id'])
 k=r['task_id'];a=r['alias'];z=old[k,a];z[0]+=r['score_binarized'];z[1]+=1
k0=sorted({k for k,v in old});models=sorted({v for k,v in old if v!='human'})
master.extend(sorted(set(k0)-set(master)))
assert len(master)==243 and len(k0)==170 and len(models)==33
write('older','item agent wins runs',sorted([master.index(k)+1,0 if v=='human'else models.index(v)+1,*z]for (k,v),z in old.items()))
