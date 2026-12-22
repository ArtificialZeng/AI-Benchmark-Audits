"""Join via exact METR task identifiers, with a separate human audit."""
from extract import *
people=co.defaultdict(list);humanids=set();agentids=set()
def save_human():
 for line in open('raw/runs.jsonl'):
  t=json.loads(line)
  if t['alias']!='human':
   assert t['run_id'] not in agentids;agentids.add(t['run_id']);continue
  assert t['run_id'] not in humanids;humanids.add(t['run_id'])
  assert t['task_id'] in keys and t['score_binarized'] in [0,1]
  people[t['task_id']].append(t['score_binarized'])
 assert len(humanids)==773 and not(humanids&agentids)
 save('people','item trials positives',[[i,len(people[k]),sum(people[k])]for i,k in enumerate(keys,1)])
 save('human_attempts','item run pass',[[i,j,z]for i,k in enumerate(keys,1)for j,z in enumerate(people[k],1)])
 print('human',len(humanids),'agent',len(agentids))
save_human()
