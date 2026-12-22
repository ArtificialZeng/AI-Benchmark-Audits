"""Independent checks of counts, sets and finite-sample calculations."""
import sqlite3,csv,math,itertools,statistics
from fractions import Fraction
def read(k):
 with open(k+'.csv')as f:return list(csv.DictReader(f))
db=sqlite3.connect(':memory:')
def query(s):return db.execute(s).fetchall()
for k in 'results people agents human_attempts older'.split():
 rows=read(k)
 db.execute('CREATE TABLE '+k+'('+','.join('['+c+'] NUMERIC'for c in rows[0])+')')
 db.executemany('INSERT INTO '+k+' VALUES('+','.join('?'for c in rows[0])+')',[list(r.values())for r in rows])
assert query('SELECT count(*),count(distinct model),count(distinct item),sum(runs),sum(wins) FROM results')==[(5207,23,228,27119,19153)]
assert not query('select model,item from results group by model,item having count(*)!=1')
assert not query('select item from people left join (select item,count(*) n,sum(pass) s from human_attempts group by item) using(item) where positives!=ifnull(s,0) or trials!=ifnull(n,0)')
assert query('select sum(trials),sum(positives),sum(positives>0),sum(trials>0) from people')==[(773,557,165,188)]
db.execute("CREATE VIEW human AS SELECT item FROM people WHERE positives>0")
assert query('select count(*),sum(n),sum(trials) from (select item,sum(runs) n from results group by item having sum(wins)=0) join people using(item)')==[(13,1412,27)]
assert query('select count(*) from (select item from results join human using(item) group by item having max(2*wins-runs)<0)')==[(0,)]
A={int(x['model']):x for x in read('agents')}
H={v[0]for v in query('select item from human')}
S={};rates={}
for i,j,w,n in query('select model,item,wins,runs from results'):rates[i,j]=w,n
for key,expr in [('any','wins>0'),('half','2*wins>=runs'),('majority','2*wins>runs'),('four_fifths','5*wins>=4*runs'),('perfect','wins=runs')]:
 masks=[0]*24
 for i,j in query('select model,item from results join human using(item) where '+expr):masks[i]|=1<<j
 S[key]=masks
 pairs=[r for r in read('agent_pairs')if r['rule']==key]
 assert len(pairs)==253
 for (i,j),row in zip(itertools.combinations(A,2),pairs):
  v,w=masks[i],masks[j]
  assert [int(row[l])for l in ('agent1','agent2','union','first','second','both')]==[i,j,(v|w).bit_count(),v.bit_count(),w.bit_count(),(v&w).bit_count()]
 mask=0
 for b in masks:mask|=b
 if mask.bit_count()==165:
  for s in range(1,5):
   complete=[]
   for combo in itertools.combinations(A,s):
    val=0
    for i in combo:val|=masks[i]
    if val.bit_count()==165:complete.append('+'.join(map(str,combo)))
   if complete:break
  assert complete and complete==[v['systems']for v in read('smallest')if v['rule']==key]
 assert mask.bit_count()==dict(any=165,half=165,majority=165,four_fifths=164,perfect=161)[key]
print('5,207 cells, 1,265 pair rows and minimum sets checked by SQL and bit sets.')
assert query('select count(*) from results join human using(item) where model in (16,23) and runs>=4')==[(330,)]
for rr in read('budgets'):
 d=int(rr['draws'])
 threshold={'any':1,'half':(d+1)//2,'majority':d//2+1,'four_fifths':math.ceil(.8*d),'perfect':d}[rr['rule']]
 allhit=Fraction(1);avg=Fraction(0)
 for j in H:
  fail=Fraction(1)
  for i in (16,23):
   w,n=rates[i,j]
   attempted=list(itertools.combinations([1]*w+[0]*(n-w),d))
   fail*=Fraction(sum(sum(x)<threshold for x in attempted),len(attempted))
  allhit*=1-fail;avg+=1-fail
 assert math.isclose(float(rr['mean_hits']),float(avg),abs_tol=1e-10)
 assert math.isclose(float(rr['all_fraction']),float(allhit),abs_tol=1e-10)
print('20 draw settings checked by enumeration of all per-task subsamples.')
assert query('select count(distinct item),sum(runs)from older')==[(170,41629)]
prev={x[0]for x in query('select item from older where agent=0 and wins>0')}
none={x[0]for x in query('select item from older where agent!=0 group by item having sum(wins)=0')}
assert len(prev)==154 and len(prev&H)==141 and len(prev&none)==7 and (prev&none)=={int(r['item'])for r in read('bridge')}
assert all(any(rates.get((i,j),(0,0))[0] for i in A)for j in prev&none)
print('41,629 records checked in aggregate for the older release.')
def sign(a,b):return int(a>b)-int(a<b)
t={j:(mins,b,src,fam)for j,mins,b,src,fam in query('select item,minutes,timing,source,family from results where model=23')}
rate={(i,j):Fraction(w,n)for (i,j),(w,n)in rates.items()}
nine=[m for m,v in A.items()if v['date'].startswith('2025')]
assert len(nine)==9
later=[m for m,v in A.items()if v['date'].startswith('2026')]
assert len(later)==5
prior={j:sum(rate[i,j]for i in nine)for j in t}
for row in read('comparisons'):
 if row['panel']!='nine' or row['scope']not in ['hour','measured','estimated','fourfold','twice']:continue
 scope=row['scope'];target=int(row['model']);xs=[k for k,(mins,source,_,_)in t.items()if mins>=60 and (scope!='measured'or source=='baseline')and(scope!='estimated'or source=='estimate')]
 n=ok1=ok2=conf=0
 for j,k in itertools.combinations(xs,2):
  if max(t[j][0],t[k][0])<min(t[j][0],t[k][0])*{'twice':2,'fourfold':4}.get(scope,1):continue
  p=sign(prior[j],prior[k]);clock=sign(t[k][0],t[j][0]);z=sign(rate[target,j],rate[target,k])
  conf+=p*clock<0
  if z:
   n+=1;ok1+=1+p*z;ok2+=1+clock*z
 assert conf==int(row['disputes']) and n==int(row['decided'])
 assert abs(ok1/(2*n)-float(row['prior_accuracy']))<1e-11 and abs(ok2/(2*n)-float(row['time_accuracy']))<1e-11
print('Independent fraction-based comparison over 25 duration and source panels passed.')
