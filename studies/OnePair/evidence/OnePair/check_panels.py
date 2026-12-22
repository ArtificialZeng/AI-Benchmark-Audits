"""Validate all folds with enumerated trial positions and integer sums."""
from itertools import combinations
from math import prod,lcm
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
import csv
def read(k):
 with open(k+'.csv',newline='')as f:return list(csv.DictReader(f))
def close(a,b):assert abs(float(a)-float(b))<5.01e-7,(a,b)
@lru_cache(None)
def fail(w,n,k):
 bids=list(combinations(range(n),k))
 return Q(sum(min(x)>=w for x in bids),len(bids))
H=read('people');R=read('results')
panels={z:{int(x['item'])for x in H if int(x[field])>=minimum}for z,field,minimum in [('pos_gt_0','positives',1),('pos_ge_2','positives',2),('all_228','trials',0),('trials_gt_0','trials',1)]}
D={(int(x['model']),int(x['item'])):(int(x['wins']),int(x['runs']))for x in R}
fam={int(x['item']):int(x['family'])for x in R}
def label(s):
 a,b,k,l=s
 return f'{a}({k})'+(f'+{b}({l})'if b else '')
def audit(p):
 folds=read(p+'_lofo_folds');summ=read(p+'_summary');seen=set()
 assert len(summ)==12 and len(folds)==705
 for x in summ:
  key=x['item_set'];items=panels[key];n=int(x['budget'])
  assert n in (2,3,4)and (key,n)not in seen;seen.add((key,n))
  base=items if p=='budgetshift'else panels['all_228']
  eligible=[m for m in range(1,24)if all(D.get((m,t),(0,0))[1]>=4 for t in base)]
  assert ';'.join(map(str,eligible))==x['complete_models']
  jobs=[(i,0,n,0) for i in eligible]+[(i,j,k,n-k) for i,j in combinations(eligible,2)for k in range(1,n)]
  F={t:{i for i in items if fam[i]==t} for t in {fam[i]for i in items}}
  assert len(items)==int(x['n_items'])and len(F)==int(x['n_families'])
  unit=lcm(*range(1,71))**2
  def points(i,j,a,b,t):
   v=1-fail(*D[i,t],a)*(fail(*D[j,t],b)if b else 1)
   assert unit%v.denominator==0
   return v.numerator*(unit//v.denominator)
  scores={s:{t:points(*s,t)for t in items} for s in jobs}
  total={s:sum(v.values())for s,v in scores.items()}
  frows=[y for y in folds if y['item_set']==key and int(y['budget'])==n]
  assert len(frows)==len(F)and {int(y['family'])for y in frows}==set(F)
  deltas={i:[0,0,0] for i in F}
  for tag in ('single','mixed'):
   candidates=[s for s in jobs if bool(s[1])==(tag=='mixed')]
   best=min(candidates,key=lambda s:(-total[s],s))
   assert label(best)==x['full_best_'+tag]and Q(total[best],unit)==Q(x['full_best_'+tag+'_exact'])
   close(x['full_best_'+tag+'_all_pct'],100*prod(Q(v,unit)for v in scores[best].values()))
   acc=0
   for y in frows:
    g=int(y['family']);test=F[g]
    hold={s:sum(scores[s][t]for t in test)for s in candidates}
    tr={s:total[s]-hold[s]for s in candidates};top=max(tr.values())
    tie=[s for s in candidates if tr[s]==top];pick=min(tie)
    assert label(pick)==y[tag+'_picked']and len(tie)==int(y[tag+'_tied_count'])
    close(y[tag+'_test_exp'],Q(hold[pick],unit));close(y[tag+'_train_exp'],Q(top,unit))
    sign=1 if tag=='mixed'else -1
    vals=[sign*hold[s]for s in tie]
    for z,val in enumerate((sign*hold[pick],min(vals),max(vals))):deltas[g][z]+=val
    acc+=hold[pick]
   assert Q(acc,unit)==Q(x['lofo_'+tag+'_exact'])
  for y in frows:
   for k,v in zip(['test_diff_m_minus_s','tied_min_diff_m_minus_s','tied_max_diff_m_minus_s'],deltas[int(y['family'])]):close(y[k],Q(v,unit))
  for k,vals in zip(['lofo_diff_m_minus_s','lofo_tied_min_diff','lofo_tied_max_diff'],zip(*deltas.values())):close(x[k],Q(sum(vals),unit))
 print(p,'verified 12 settings and all',len(folds),'holdouts.')
audit('budgetshift')
if Path('fixedpanel_summary.csv').exists():audit('fixedpanel')
