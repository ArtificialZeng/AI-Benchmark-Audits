"""Exact replay of a draw without replacement, conditional on the recorded trials."""
from coverage import *
def chance(i,j,k,rule):
 w,n=res[i][j]
 assert k<=n
 favorable=sum(math.comb(w,x)*math.comb(n-w,k-x)for x in range(k+1)if passes(rule,x,k))
 return Fraction(favorable,math.comb(n,k))
def replay():
 ids=(16,23)
 rows=[];audit=[]
 for rule in rules:
  for k in (1,2,3,4):
   p=[]
   for j in sorted(H):
    u,v=[chance(i,j,k,rule)for i in ids];y=1-(1-u)*(1-v)
    p.append(y)
    if y<1:audit.append([rule,k,j,str(u),str(v),str(y)])
   rows.append([rule,k,len(H)*2*k,float(sum(p)),sum(q==1 for q in p),sum(q==0 for q in p),float(math.prod(p))])
 write('budgets','rule draws per_panel mean_hits guaranteed never all_fraction',rows)
 write('sensitive_items','rule draws item chance16 chance23 chance_union',audit)
 print('equalized at four draws',*[r for r in rows if r[1]==4],sep='\n')
def stress():
 selected={16,23};G=groups('half');x=union(G,selected)
 # Removing one task / family changes which pairs achieve complete coverage
 out=[]
 for unit,kk in [('item', {j:{j}for j in H}),('family',{v[0]:{j for j in H if metadata[j][0]==v[0]}for v in metadata.values()})]:
  for code,omit in sorted(kk.items(),key=lambda x:int(x[0])):
   if not omit:continue
   T=H-omit;complete=[(i,j)for i,j,z in all_pairs(T,G)if z==len(T)]
   assert (16,23)in complete
   out.append([unit,code,len(omit),len(complete),max(len(s&T)for s in G.values())])
 write('omitted','unit id dropped pairs single',out)
 print('removing single tasks',[(r[1],r[3])for r in out if r[0]=='item'and r[3]!=1])
 print('removing families',[(r[1],r[3])for r in out if r[0]=='family'and r[3]!=1])
if __name__=='__main__':replay();stress()
