"""Audit equal-attempt results against explicit trial-index combinations."""
from itertools import combinations,product
from fractions import Fraction as F
from functools import lru_cache
from math import prod
import csv
def read(n):
 with open(n+'.csv')as f:return list(csv.DictReader(f))
@lru_cache(None)
def trials(w,n,k):
 return [sum(j<w for j in x)for x in combinations(range(n),k)]
@lru_cache(None)
def chance(u,v):
 w=[a+b for a,b in product(trials(*u),trials(*v))]
 return {c:F(sum(x>=c for x in w),len(w)) for c in (1,2,3)}
T={int(x['item'])for x in read('people')if int(x['positives'])}
D={(int(x['model']),int(x['item'])):(int(x['wins']),int(x['runs']))for x in read('results')}
family={int(x['item']):int(x['family'])for x in read('results')}
models=[m for m in range(1,24) if all(D.get((m,t),(0,0))[1]>=4 for t in T)]
def key(r):return tuple(int(r[f]or 0)for f in ('model_a','model_b','ka','kb'))
rows=read('equalcost_all_schemes')
sols={key(r):r for r in rows}
assert len(rows)==len(sols)==330 and set(sols)=={(a,b,k,4-k) for a,b in combinations(models,2)for k in range(1,4)}|{(a,0,4,0)for a in models}
P={(a,b,k,l):{t:chance((*D[a,t],k),(*D.get((b,t),(0,0)),l))for t in T}for a,b,k,l in sols}
for c,x in enumerate(read('equalcost_summary'),1):
 E={s:sum(t[c]for t in d.values())for s,d in P.items()}
 A={s:prod(t[c]for t in d.values())for s,d in P.items()}
 for s,row in sols.items():
  for name,data in [('exp',E),('all',A)]:
   assert F(row[f'{name}_c{c}_exact'])==data[s]
   assert int(row[f'rank_{name}_c{c}'])==sum(y>data[s]for y in data.values())+1
 assert x['threshold']=='c>='+str(c)
 ff=[r for r in read('equalcost_lofo_folds')if r['threshold']==x['threshold']]
 assert len(ff)==52 and {int(r['family'])for r in ff}=={family[t]for t in T}
 for tag in ('mixed','single'):
  choices=[s for s in sols if sols[s]['kind']==tag]
  best=min(choices,key=lambda s:(-E[s],s))
  assert E[best]==F(x['full_best_'+tag+'_exp_exact']) and A[best]==F(x['full_best_'+tag+'_all_exact'])
  cumulative=0;nties=0
  for y in ff:
   test={t for t in T if family[t]==int(y['family'])}
   e={s:E[s]-sum(P[s][t][c]for t in test)for s in choices}
   top=max(e.values());tied=[s for s in choices if e[s]==top];u=min(tied);nties+=len(tied)>1
   assert sols[u]['scheme']==y[tag+'_picked']
   got=E[u]-top
   assert got==F(y[tag+'_test_exp_exact'])
   assert abs(float(y[tag+'_test_all_pct'])-float(100*prod(P[u][t][c]for t in test)))<5.01e-7
   cumulative+=got
  assert cumulative==F(x['lofo_'+tag+'_exp_exact'])
  print('Verified',c,tag,'full',E[best],'held out',cumulative,'ties',nties)
