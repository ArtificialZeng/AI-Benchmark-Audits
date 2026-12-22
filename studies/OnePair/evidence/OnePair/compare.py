"""A release-date split over public, anonymized METR TH1.1 task scores."""
import math,csv,itertools,collections
from pathlib import Path
from decimal import Decimal

def read(s):
 with open(s+'.csv',newline='')as f:return list(csv.DictReader(f))
def write(s,header,rows):
 with open(s+'.csv','w',newline='')as f:
  w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
a={int(r['model']):r for r in read('agents')}
prev=[m for m in a if a[m]['date'].startswith('2025-')]
new=[m for m in a if a[m]['date'].startswith('2026-')]
assert prev==list(range(10,19))and new==list(range(19,24))
items={};R={};src={};baseline={};fam={};n={}
for r in read('results'):
 m=int(r['model']);j=int(r['item'])
 if m not in prev+new:continue
 assert (m,j)not in R;R[m,j]=int(r['wins']),int(r['runs']);assert 0<=R[m,j][0]<=R[m,j][1] and R[m,j][1]>0
 elapsed=int(Decimal(r['minutes'])*1000)
 assert Decimal(r['minutes'])*1000==elapsed
 meta=(elapsed,r['source'],r['timing']=='baseline',int(r['family']))
 assert n.setdefault(j,meta)==meta
 items[j],src[j],baseline[j],fam[j]=meta
assert len(R)==len(items)*(len(prev)+len(new))and len(items)==228
D=math.lcm(*(t for w,t in R.values()))
u={(m,i):w*(D//t)for (m,i),(w,t)in R.items()}
def vendor(m):
 z=a[m]['name']
 if z.startswith(('GPT','o3')):return 'OpenAI'
 if z.startswith('Claude'):return 'Anthropic'
 assert z.startswith('Gemini');return 'Google'
allitems=sorted(items,key=lambda i:(items[i],i));main=[j for j in allitems if items[j]>=60000]
def sig(ids):return {i:sum(u[m,i]for m in ids)for i in allitems}
prior=sig(prev)
def sign(x):return (x>0)-(x<0)
headers='model scope panel tasks families pairs equal decided human_right human_wrong human_tie early_right early_wrong early_tie time_accuracy prior_accuracy delta human_draw prior_draw disputes longer equal_dispute shorter long_draw long_draw_mass'
def evaluation(m,scope,ix,signal=prior,panel='nine',ratio=1,cross=False,detail=None):
 tally=collections.Counter()
 for i,j in itertools.combinations(ix,2):
  if items[i]*ratio>items[j]or(cross and fam[i]==fam[j]):continue
  time=sign(items[j]-items[i]);earlier=sign(signal[i]-signal[j]);pi=u[m,i];pj=u[m,j]
  measured=sign(pi-pj)
  x,y=pi*(D-pj),pj*(D-pi)
  tally['pairs']+=1
  if measured==0:tally['equal']+=1
  for key,rule in [('human',time),('early',earlier)]:
   if measured:tally[key+('right'if measured*rule==1 else'wrong' if measured*rule<0 else'tie')]+=1
   tally[key+'draw']+=x*(1+rule)+y*(1-rule)
  tally['den']+=x+y
  if time*earlier<0:
   assert time==1
   tally['disputes']+=1;tally[('longer'if measured<0 else'shorter' if measured>0 else'equaldis')]+=1
   tally['longdraw']+=y;tally['disden']+=x+y
  if detail is not None:detail.append((m,i,j,time,earlier,measured))
 C=tally;num=C['pairs']-C['equal']
 def frac(x,y):return x/y if y else ''
 def acc(key):
  assert C[key+'right']+C[key+'wrong']+C[key+'tie']==num
  return frac(2*C[key+'right']+C[key+'tie'],2*num)
 H=acc('human');P=acc('early')
 row=[m,scope,panel,len(ix),len({fam[i]for i in ix}),C['pairs'],C['equal'],num,*[C[k+j]for k in ['human','early']for j in ['right','wrong','tie']],H,P,P-H if num else'',*[frac(C[k+'draw'],2*C['den'])for k in ['human','early']],C['disputes'],C['longer'],C['equaldis'],C['shorter'],frac(C['longdraw'],C['disden']),C['disden']/(D*D)]
 assert len(row)==len(headers.split())
 return row
if __name__=='__main__':
 out=[];detail=[];omit=[];singles=[]
 write('item_summary','item family minutes source timing previous '+' '.join('rate'+str(m)for m in new),[[i,fam[i],items[i]/1000,src[i],'baseline'if baseline[i]else'estimate',prior[i]/(D*len(prev)),*[u[m,i]/D for m in new]] for i in allitems])
 print('panel',len(main),len(set(fam[j]for j in main)),D,flush=True)
 for m in new:
  opp=[k for k in prev if vendor(k)!=vendor(m)];different=sig(opp)
  for name,ix,r,c in [('hour',main,1,False),('twice',main,2,False),('fourfold',main,4,False),('all',allitems,1,False),('measured',[j for j in main if baseline[j]],1,False),('estimated',[j for j in main if not baseline[j]],1,False),('other_family',main,1,True),('HCAST',[j for j in main if src[j]=='HCAST'],1,False),('near',[i for i in main if items[i]<480000],1,False),('eight_hours',[i for i in main if items[i]>=480000],1,False)]:
   for panel,indicator in [('nine',prior),('outside',different)]:
    out.append(evaluation(m,name,ix,indicator,panel,r,c,detail if name=='hour'and panel=='nine'else None))
   if name in ('hour','twice','fourfold','measured'):
    q=out[-2];print(m,name,q[3],q[7],*[round(100*z,1)for z in q[14:19]],q[19:23],round(q[23],4)if q[23]!=''else'')
  for f in sorted(set(fam[i]for i in main)):
   omit.append(evaluation(m,'omit_'+str(f),[i for i in main if fam[i]!=f]))
  for m0 in prev:singles.append(evaluation(m,'hour',main,sig([m0]),str(m0)))
 write('comparisons',headers,out);write('omissions',headers,omit);write('single_agents',headers,singles)
 write('pair_checks','model shorter longer time_order early_order later_order',detail)
 print('leave family out',len(omit),min(r[16]for r in omit),max(r[16]for r in omit))
 print('one early release',len(singles),sum(r[16]>0 for r in singles),min(r[16]for r in singles))
