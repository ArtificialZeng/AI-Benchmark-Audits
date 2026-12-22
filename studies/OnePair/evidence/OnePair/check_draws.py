"""Independently audit the delivered tables by enumerating trial positions."""
from itertools import combinations
from math import prod
from fractions import Fraction
from functools import lru_cache
import csv
def rows(name):
 with open(name+'.csv',encoding='utf8',newline='') as f:return list(csv.DictReader(f))
F=Fraction
@lru_cache(None)
def miss(w,n,c):
 # Each possible ordered index set is equally likely. No binomial coefficients.
 x=[sum(i<w for i in idx)<c for idx in combinations(range(n),4)]
 return F(sum(x),len(x))
ids={int(x['item'])for x in rows('people')if int(x['positives'])}
names={int(x['model']):x['name']for x in rows('agents')}
d={(int(x['model']),int(x['item'])):(int(x['wins']),int(x['runs']))for x in rows('results')}
drop={i:{t for t in ids if d.get((i,t),(0,0))[1]<4}for i in names}
full=rows('matchbudget_complete_pairs')
part=rows('matchbudget_incomplete_pairs')
key=lambda x:(int(x['model_a']),int(x['model_b']))
assert len(full)==105 and len(part)==148 and len(ids)==165
assert {key(x)for x in full+part}==set(combinations(sorted(names),2))
for x in full+part:
 a,b=key(x)
 assert names[a]==x['name_a'] and names[b]==x['name_b']
 if 'union_missing_count'in x:
  assert len(drop[a]|drop[b])==int(x['union_missing_count'])>0
  for i,k in zip((a,b),'ab'):
   assert len(drop[i])==int(x['missing_count_'+k])
   assert ';'.join(map(str,sorted(drop[i])))==x['missing_items_'+k]
 else:assert not drop[a]|drop[b]
def eq(x,v):assert abs(float(x)-float(v))<=5.01e-7,(x,v)
crit=rows('matchbudget_critical_tasks')
assert len(crit)==len(ids) and {int(x['item'])for x in crit}==ids
for c in (2,3):
 p={};s='_c'+str(c)
 for x in full:
  a,b=k=key(x)
  p[k]={t:1-miss(*d[a,t],c)*miss(*d[b,t],c) for t in ids}
 means={k:sum(x.values())for k,x in p.items()};allwin={k:prod(x.values())for k,x in p.items()}
 for x in full:
  k=key(x)
  eq(x['exp_cov'+s],means[k]);eq(x['all_cov'+s+'_pct'],100*allwin[k])
  assert int(x['zero_tasks'+s])==sum(v==0 for v in p[k].values())
  for tag,table in [('exp',means),('all',allwin)]:
   assert int(x['rank_'+tag+s])==1+sum(v>table[k] for v in table.values())
 for x in crit:
  a=[v[int(x['item'])]for v in p.values()]
  eq(x['mean_pcov'+s],sum(a)/len(a));eq(x['min_pcov'+s],min(a))
  assert int(x['zero_pairs'+s])==a.count(0) and int(x['lt1_pairs'+s])==len(a)-a.count(1)
 print(c,'of 4 verified across',len(full),'pairs and',len(ids),'tasks. Nonzero full coverage:',[(k,str(v))for k,v in allwin.items()if v])
