from coverage import *
q=read('older')
items={int(t['item'])for t in q}
tem={i:{int(t['item']):(int(t['wins']),int(t['runs'])) for t in q if int(t['agent'])==i}for i in range(34)}
old={j for j,(w,n)in tem[0].items()if w>0}
rows=[];seen=groups('any')
for j in sorted(old):
 ids=[i for i in range(1,34)if j in tem[i]]
 if any(tem[i][j][0]for i in ids):continue
 assert j in H
 rows.append([j,*tem[0][j],len(ids),sum(tem[i][j][1]for i in ids),sum(x[j][0]for x in res.values()if j in x),sum(x[j][1]for x in res.values()if j in x),sum(j in s for s in seen.values())])
write('bridge','item human_pass_old human_runs_old agents_old runs_old agent_pass_new agent_runs_new agents_with_pass_new',rows)
out=[]
for rule in rules:
 earlier={k:{j for j,(w,n)in v.items()if passes(rule,w,n)} for k,v in tem.items()if k>0}
 for name,taskset,G in [('TH1.0',old,earlier),('TH1.0_shared',old&H,earlier),('TH1.1_shared',old&H,groups(rule)),('TH1.1',H,groups(rule))]:
  out.append([name,rule,len(G),len(taskset),len(taskset&union(G,G)),max(len(taskset&g) for g in G.values()),max(len((g|h)&taskset)for g,h in itertools.combinations(G.values(),2))])
write('versions','release rule agents items any single pair',out)
print('Old run rows',sum(int(t['runs'])for t in q),'tasks',len(items),'old human positives',len(old),'shared',len(H&old),'former misses',len(rows))
