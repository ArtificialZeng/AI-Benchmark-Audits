"""Independent unpruned replay of all single and double changes to the selection pool."""
from itertools import combinations
from math import lcm
from fractions import Fraction as F
from functools import lru_cache
import csv
def read(s):
 with open(s+'.csv')as f:return list(csv.DictReader(f))
T={int(x['item']) for x in read('people') if int(x['positives'])}
D={(int(x['model']),int(x['item'])):(int(x['wins']),int(x['runs']))for x in read('results')}
fam={int(x['item']):int(x['family'])for x in read('results')}
U=set(fam);X=U-T
models=[m for m in range(1,24)if all(D.get((m,t),(0,0))[1]>=4 for t in U)]
@lru_cache(None)
def fail(w,n,k):
 a=list(combinations(range(n),k))
 return F(sum(all(i>=w for i in v)for v in a),len(a))
schemes=[(a,0,4)for a in models]+[(a,b,k) for a,b in combinations(models,2) for k in (1,2,3)]
def points(a,b,k,t):
 return 1-fail(*D[a,t],k)*(fail(*D[b,t],4-k)if b else 1)
p={t:[points(a,b,k,t)for a,b,k in schemes] for t in U}
unit=lcm(*(q.denominator for row in p.values()for q in row))
p={t:[int(q*unit)for q in row]for t,row in p.items()}
def sums(S):return [sum(v)for v in zip(*(p[t]for t in S))]
G=sorted({fam[t] for t in T})
test={g:sums(t for t in T if fam[t]==g)for g in G}
cohorts=read('maskgain_item_ablation')
assert len(cohorts)==len(X)==63 and {int(x['item'])for x in cohorts}==X
for direction,pool in [('add',T),('rem',U)]:
 rows=read('twomarks_'+direction+'2_pairs')
 assert len(rows)==1953 and {(int(r['x']),int(r['y']))for r in rows}==set(combinations(sorted(X),2))
 base={g:sums(t for t in pool if fam[t]!=g)for g in G}
 single=[(int(r['item']),None,r[direction+'_one_diff_exact'])for r in cohorts]
 doubles=[(int(r['x']),int(r['y']),r['diff_exact'])for r in rows]
 sign=1 if direction=='add'else -1
 n=len(models);flips=[]
 for a,b,target in single+doubles:
  delta=0
  adj=[sign*(x+y)for x,y in zip(p[a],p[b])] if b else [sign*x for x in p[a]]
  for g in G:
   if fam[a]==g or (b and fam[b]==g):
    adj2=[sign*v for v in p[b if fam[a]==g else a]]if b and fam[a]!=fam[b] else [0]*len(adj)
   else:adj2=adj
   v=[x+y for x,y in zip(base[g],adj2)]
   s=v.index(max(v[:n]));m=v.index(max(v[n:]),n)
   delta+=test[g][m]-test[g][s]
  assert F(delta,unit)==F(target),(direction,a,b,delta,target)
  if (delta>0)==(sign>0):flips.append((a,b))
 if sign>0:assert len(flips)==63 and all(71 in pair for pair in flips)
 else:assert len(flips)==122 and all(71 in pair or 220 in pair for pair in flips)
 print('Verified',direction,len(single),len(doubles),'flips',len(flips),flush=True)
