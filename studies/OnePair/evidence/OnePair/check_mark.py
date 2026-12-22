"""Audit each trial flip by checking the set of tasks missed outside the focal item."""
import csv,itertools,collections
def read(k):
 with open(k+'.csv',newline='')as f:return list(csv.DictReader(f))
T={int(x['item'])for x in read('people')if int(x['positives'])}
D={(int(x['item']),int(x['model'])):(int(x['wins']),int(x['runs'])) for x in read('results')if int(x['item'])in T}
P=list(itertools.combinations(range(1,24),2))
assert len(D)==3777
win={t:{i for (j,i),(w,n) in D.items()if t==j and w*2>=n}for t in T}
M={p:{t for t in T if win[t].isdisjoint(p)} for p in P}
base=[p for p in P if not M[p]]
assert base==[(16,23)]
def fmt(ls):return ';'.join('(%s,%s)'%p for p in ls)
all_but={t:[p for p in P if M[p]<={t}]for t in T}
loo=[x for x in read('loo_strict_onemark')if x['mode']=='LOO_ge50']
assert len(loo)==165 and {int(x['dropped_item'])for x in loo}==T
for x in loo:assert x['full_pairs']==fmt(all_but[int(x['dropped_item'])])
out=collections.defaultdict(collections.Counter)
def grade(ps):
 if not ps:return 'disappear'
 if ps==base:return 'unchanged'
 return 'non_unique'if len(ps)>1 else 'replaced'
out['loo_ge50'].update(grade(p)for p in all_but.values())
critical=set()
for (t,i),(w,n) in D.items():
 for delta,mult,label in ((-1,w,'win_to_fail'),(1,n-w,'fail_to_win')):
  if not mult:continue
  ok=win[t]-{i}
  if (w+delta)*2>=n:ok.add(i)
  new=[p for p in all_but[t] if not ok.isdisjoint(p)]
  outcome=grade(new)
  for k in ('all',label):
   out['unit_'+k][outcome]+=1;out['trial_'+k][outcome]+=mult
  if outcome!='unchanged':critical.add((t,i,label,outcome,mult,fmt(new)))
assert critical=={(int(x['item']),int(x['model']),x['direction'],x['outcome'],int(x['trial_weight']),x['new_full_pairs'])for x in read('critical_flips_onemark')}
for x in read('summary_onemark'):
 a=out[x['level']];assert sum(a.values())==int(x['total'])
 for k in ('unchanged','disappear','non_unique','replaced'):assert a[k]==int(x[k])
print('All 20,193 trial flips and 165 omissions verified.',out['trial_all'],sorted(critical))
