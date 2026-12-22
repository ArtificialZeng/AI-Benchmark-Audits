"""Recompute Gemini's family and item holdouts with explicit sets."""
from itertools import combinations
import csv
def read(k):
 with open(k+'.csv',newline='')as f:return list(csv.DictReader(f))
T={int(r['item'])for r in read('people')if int(r['positives'])}
R=read('results')
fam={int(x['item']):int(x['family'])for x in R if int(x['item'])in T}
assert set(fam)==T and len(set(fam.values()))==52
def ids(S):return ';'.join(map(str,sorted(S)))
for cfg in read('blindpick_summary'):
 scheme=cfg['scheme'];rule=cfg['rule']
 S={m:set() for m in range(1,24)}
 for x in R:
  t=int(x['item'])
  if t in T and 2*int(x['wins'])>=int(x['runs'])+(rule=='gt_half'):S[int(x['model'])].add(t)
 pairs={p:S[p[0]]|S[p[1]]for p in combinations(S,2)}
 folds=[x for x in read('blindpick_'+scheme.lower()+'_folds')if x['rule']==rule]
 seen=set();total=[0]*5;miss=set()
 for x in folds:
  k=int(x['fold_id']);test={k}if scheme=='LOIO'else {t for t in T if fam[t]==k}
  assert test and not seen & test
  seen|=test
  train=T-test
  sc={i:len(train & s)for i,s in S.items()}
  single=max(sc,key=lambda i:(sc[i],-i));cover={p:len(train & v)for p,v in pairs.items()}
  top=max(cover.values());tied=[p for p,h in cover.items()if h==top]
  a,b=sel=min(tied,key=lambda p:(-sc[p[0]]-sc[p[1]],p))
  holes=test-pairs[sel];miss|=holes
  hold=[len(test & pairs[p])for p in tied]
  assert [int(x[z])for z in 'n_train n_test selected_pair_a selected_pair_b pair_train_union pair_train_indiv_sum pair_test_cov selected_single single_train_cov single_test_cov pair_tied_top_count pair_tied_test_min pair_tied_test_max'.split()]==[len(train),len(test),a,b,top,sc[a]+sc[b],len(test)-len(holes),single,sc[single],len(test&S[single]),len(tied),min(hold),max(hold)]
  assert ids(holes)==x['pair_test_fail_items'] and ids(test-S[single])==x['single_test_fail_items']
  assert abs(sum(hold)/len(tied)-float(x['pair_tied_test_mean']))<5.01e-7
  total=[u+v for u,v in zip(total,[len(test)-len(holes),len(test&S[single]),min(hold),max(hold),sum(hold)/len(tied)])]
 assert seen==T and len(folds)==int(cfg['n_folds']) and ids(miss)==cfg['blind_pair_fail_items']
 assert all(abs(v-float(cfg[z]))<5.01e-7 for v,z in zip(total,'blind_pair_cov blind_single_cov tied_union_test_min_total tied_union_test_max_total tied_union_test_mean_total'.split()))
 print(rule,scheme,len(folds),'all selections checked',total,ids(miss))
