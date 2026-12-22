from pathlib import Path
import csv,collections as co,json,yaml,hashlib
def read(name):return yaml.load(Path("raw",name+"_results_1_1.yaml").read_text(),Loader=yaml.CSafeLoader)
d=read('task')['agents'];b=read('benchmark')['results']
def save(name,header,rows):
 with open(name+'.csv','w',newline='')as f:
  w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
metadata={};counts=co.defaultdict(lambda:[0,0]);mods={}
for l in open('raw/runs.jsonl'):
 r=json.loads(l);k=r['task_id']
 if r['alias']=='human':continue
 z=(r['human_source'],r['task_source'],r['task_family'],r['human_minutes'])
 if k in metadata:assert metadata[k]==z
 metadata[k]=z;mods[r['alias']]=r['model']
 c=counts[r['alias'],k];c[0]+=r['score_binarized'];c[1]+=1
print(len(counts),len(mods),len(metadata))
agents=sorted(d,key=lambda q:(str(d[q]['release_date']),q))
keys=sorted(set(t['task_id']for v in d.values()for t in v['tasks']))
assert set(keys)==set(metadata)
fams=sorted(set(z[2]for z in metadata.values()))
rows=[];notes=[];missing=[]
for rank,alias in enumerate(agents,1):
 v=d[alias];model=("gpt_5_3_codex" if alias=="GPT-5.3-Codex" else mods.get(alias)) or next((k for k,x in b.items() if str(x['release_date'])==str(v['release_date']) and k not in mods.values()),None)
 assert model and str(b[model]['release_date'])==str(v['release_date']),(alias,model)
 metrics=b[model]['metrics'];n=0;h=metrics['p50_horizon_length']['estimate']
 for t in v['tasks']:
  key=t['task_id'];meta=metadata[key];assert abs(t['human_minutes']-meta[-1])<0.001
  if (alias,key)in counts:
   if counts[alias,key]!=[t['n_successes'],t['n_runs']]:missing.append([alias,key,*counts[alias,key],t['n_successes'],t['n_runs']])
   n+=1
  rows.append([rank,keys.index(key)+1,fams.index(meta[2])+1,*meta[:2],t['human_minutes'],t['n_successes'],t['n_runs'],t['task_weight']])
 notes.append([rank,alias,str(v['release_date']),model,v['coefficient'],v['intercept'],metrics['average_score']['estimate'],h,metrics['p80_horizon_length']['estimate'],n])
save('results','model item family timing source minutes wins runs weight',rows)
save('agents','model name date key slope intercept score p50 p80 crosscheck',notes)
print('matched items',sum(q[-1]for q in notes),'disagreements',len(missing),co.Counter(v[0]for v in missing))
print(len(agents),len(keys),len(rows),sum(r[-2]for r in rows))
