"""Confirm each cross-selection fold, using the two independently audited choices."""
import csv,re
from itertools import combinations
from fractions import Fraction as F
from functools import lru_cache
def read(k):
 with open(k+'.csv')as f:return list(csv.DictReader(f))
T={int(x['item'])for x in read('people')if int(x['positives'])}
R=read('results');D={(int(x['model']),int(x['item'])):(int(x['wins']),int(x['runs']))for x in R}
fam={int(x['item']):int(x['family'])for x in R};U=set(fam)
@lru_cache(None)
def miss(w,n,k):
 s=list(combinations(range(n),k))
 return F(sum(min(u)>=w for u in s),len(s))
def got(s,t):
 v=1
 for a,k in re.findall(r'(\d+)\((\d+)\)',s):v*=miss(*D[int(a),t],int(k))
 return 1-v
L={(r['item_set'],int(r['family'])):r for r in read('fixedpanel_lofo_folds')if r['budget']=='4'}
by={len(T):T,len(U):U}
orig={int(r['n_items']):r for r in read('fixedpanel_summary')if r['budget']=='4'}
def eq(a,b):assert abs(float(a)-float(b))<.00000051
def k(r):return int(r['select_set']),int(r['eval_set'])
sums=read('crossselect_summary')
assert len(sums)==4 and set(map(k,sums))=={(i,j)for i in by for j in by}
for x in sums:
 a,b=k(x);src=by[a];dest=by[b];total=prior=extra=0;seen=set()
 for r in read('crossselect_folds'):
  if k(r)!=(a,b):continue
  g=int(r['family']);test={t for t in dest if fam[t]==g}
  assert test and not seen&test;seen|=test
  assert int(r['n_train'])==len({t for t in src if fam[t]!=g})
  ref=L.get((orig[a]['item_set'],g))
  for tag in ('single','mixed'):
   assert r[tag+'_picked']==(ref[tag+'_picked']if ref else orig[a]['full_best_'+tag])
   eq(r[tag+'_eval_total'],sum(got(r[tag+'_picked'],t)for t in test))
  v={t:got(r['mixed_picked'],t)-got(r['single_picked'],t)for t in test}
  assert sum(v.values())==F(r['diff_total_exact'])
  total+=sum(v.values());prior+=sum(v[t]for t in test&T);extra+=sum(v[t]for t in test-T)
 assert seen==dest and [total,prior,extra]==[F(x[f'diff_{n}_exact'])for n in ('total','165','63')]
 print(a,b,'verified',total,prior,extra)
