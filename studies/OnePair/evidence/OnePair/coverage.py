"""Task-level coverage using METR's released binary counts. Standard library only."""
import itertools,collections,math
from fractions import Fraction
from compare import a,read,write
hum={int(t['item']):(int(t['positives']),int(t['trials']))for t in read('people')}
res={i:{}for i in a}
metadata={}
for t in read('results'):
 i=int(t['model']);j=int(t['item']);w=int(t['wins']);n=int(t['runs'])
 assert j not in res[i] and 0<=w<=n and n>0
 res[i][j]=w,n
 row=t['family'],t['timing'],t['source'],t['minutes']
 assert row==metadata.setdefault(j,row)
full=set(hum)
H={j for j,(w,n)in hum.items()if w>0};F={j for j,(w,n)in hum.items()if n and not w};N={j for j,(w,n)in hum.items()if n==0}
assert len(H)+len(F)+len(N)==len(full)==228
def passes(rule,w,n):
 if n==0:return False
 return {'any':w>0,'half':2*w>=n,'majority':2*w>n,'four_fifths':5*w>=4*n,'perfect':w==n}[rule]
rules=['any','half','majority','four_fifths','perfect']
def groups(rule,minimum=1):return {i:{j for j,(w,n)in res[i].items()if n>=minimum and passes(rule,w,n)}for i in a}
def union(S,ids):return set().union(*(S[i] for i in ids))
def all_pairs(tasks,S):
 return [(i,j,len((S[i]|S[j])&tasks))for i,j in itertools.combinations(a,2)]
def expect(ids,tasks,draws=1):
 # Replay without replacement for each task and model. A missing result contributes no measured pass.
 def miss(i,j):
  w,n=res[i].get(j,(0,0));k=min(draws,n)
  return Fraction(math.comb(n-w,k),math.comb(n,k))
 return sum(1-math.prod(miss(i,j)for i in ids) for j in tasks)
def make():
 out=[];pairs=[];covered=groups('any');allAI=union(covered,a);bounds=[];details=[];path=[];first=[];rel=sorted({a[i]['date']for i in a})
 for j in sorted(full):
  entries=[(i,*res[i][j])for i in a if j in res[i]]
  p=[i for i,w,n in entries if w>0];q=[i for i,w,n in entries if 2*w>=n]
  details.append([j,*metadata[j],*hum[j],len(entries),sum(r[1]for r in entries),sum(r[2]for r in entries),len(p),len(q),min((a[i]['date']for i in p),default=''),min((a[i]['date']for i in q),default='')])
 for label,tasks in [('positive',H),('attempted_no_pass',F),('missing',N),('all',full)]:
  for sub,ss in [('all',tasks),('agent_pass',tasks&allAI),('no_agent_pass',tasks-allAI)]:
   out.append([label,sub,len(ss),sum(hum[j][0]for j in ss),sum(hum[j][1]for j in ss),sum(x[j][0]for x in res.values()for j in ss if j in x),sum(x[j][1]for x in res.values()for j in ss if j in x),sum(metadata[j][1]=='estimate' for j in ss)])
 write('human_partition','category group items human_pass human_runs ai_pass ai_runs estimated',out)
 write('task_matrix','item family timing source minutes human_pass human_runs models ai_pass ai_runs any_models half_models first_any first_half',details)
 sets={'human_pass':H,'baseline':{j for j in full if metadata[j][1]=='baseline'},'two_human_passes':{j for j in H if hum[j][0]>=2},'human_half':{j for j in H if 2*hum[j][0]>=hum[j][1]},'all_present':set.intersection(*(set(x)for x in res.values()))&H,'at_least_hour':{j for j in H if float(metadata[j][-1])>=60},'without_family39':{j for j in H if metadata[j][0]!='39'},'without_REBench':{j for j in H if metadata[j][2]!='RE-Bench'},'human_attempt':H|F,'all':full}
 for rule in rules:
  S=groups(rule)
  for i,j,n in all_pairs(H,S):
   hits=(S[i]|S[j])&H
   pairs.append([rule,i,j,n,len(H)-n,len(S[i]&H),len(S[j]&H),len(S[i]&S[j]&H),len(hits&set(res[i])&set(res[j]))])
  for day in rel:
   ids=[i for i in a if a[i]['date']<=day];z=union(S,ids)
   path.append([day,rule,len(ids),len(z&H),len(z),max(len(S[i]&H)for i in ids)])
  for label,T in sets.items():
   for minimum in (1,4,6) if label=='human_pass'else (1,):
    Y=groups(rule,minimum);V=union(Y,a)
    one=max(len(Y[i]&T)for i in a);two=all_pairs(T,Y);best=max(n for i,j,n in two)
    good=[(i,j)for i,j,n in two if n==len(T)]
    tri=[l for l in itertools.combinations(a,3)if T<=union(Y,l)]if len(V&T)==len(T)else[]
    bounds.append([label,rule,minimum,len(T),one,best,len(V&T),len(good),len(tri),sum(sum(j in x for x in Y.values())==1 for j in T),','.join(map(str,sorted(T-V)))])
 write('agent_pairs','rule agent1 agent2 union missing first second both jointly_tested_hits',pairs)
 write('sensitivity','sample rule min_runs n best_one best_pair union full_pairs full_trios unique_only misses',bounds)
 write('timeline','released_by rule models human_covered any_covered best_one',path)
 saved=[]
 for i in a:
  rows=res[i];S=set(rows)&H
  saved.append([i,len(rows),len(S),len(covered[i]&H),len(groups('half')[i]&H),sum(rows[j][0]for j in S),sum(rows[j][1]for j in S),float(expect([i],H))])
 write('agent_summary','model items human_tested any half wins trials expected_one',saved)
 ids=(16,23);assert all(H<=set(res[i])for i in ids)
 pair=[]
 for j in sorted(H):
  w1,n1=res[16][j];w2,n2=res[23][j]
  pair.append([j,w1,n1,w2,n2,int(2*w1>=n1),int(2*w2>=n2),min(n1,n2),float(expect(ids,[j]))])
 write('one_pair','item wins16 n16 wins23 n23 half16 half23 min_runs expected_one_each',pair)
 draws=[]
 for selected in [(16,),(23,),ids]:
  q=min(res[i][j][1]for i in selected for j in H)
  for k in range(1,q+1):
   e=expect(selected,H,k);draws.append(['+'.join(map(str,selected)),k,len(H)*k*len(selected),float(e),len(H)-float(e)])
 write('replay','agents draws_each total_draws expected_covered expected_missed',draws)
 print('Two agents, min runs per task',min(x[7]for x in pair),'covered by both, 16 only, 23 only', [sum((x[5],x[6])==t for x in pair) for t in [(1,1),(1,0),(0,1)]])
 print('One draw per system',draws[-min(x[7]for x in pair)])
 minima=[]
 for rule in rules:
  G=groups(rule)
  if not H<=union(G,a):continue
  for k in range(1,5):
   sol=[t for t in itertools.combinations(a,k)if H<=union(G,t)]
   if sol:
    minima.extend([rule,k,'+'.join(map(str,t))]for t in sol);print(rule,'minimum',k,len(sol));break
 write('smallest','rule size systems',minima)
if __name__=='__main__':make()
