"""Table alignment diagnostic only. No answer text in the output."""
import csv,collections,hashlib,unicodedata,re
from pathlib import Path
def panel(tag):
    return list(csv.DictReader(open(f'mmlu_{tag}.csv',encoding='utf-8-sig')))
def clean(s):return ' '.join(unicodedata.normalize('NFC',s).split())
def num(q):return tuple(sorted(re.findall('[0-9]{3,4}',unicodedata.normalize('NFKC',q['Question']))))
def answers(x):return tuple(clean(x[k])for k in 'ABCD')
fr=panel('FR-FR')
def history(rows):return [r for r in rows if r['Subject']=='high_school_world_history']
def labels(r):return [x['Answer'] for x in r]
assert labels(fr)==labels(panel('PT-BR'))==labels(panel('AR-XY'))
fields=[]
for country in ['DE-DE','IT-IT','JA-JP','YO-NG','KO-KR','ZH-CN']:
    local=panel(country)
    assert [r['']for r in fr]==[r['']for r in local]
    disagree=[(a,b)for a,b in zip(fr,local)if a['Answer']!=b['Answer']]
    same=[(a,b)for a,b in disagree if answers(a)==answers(b)]
    perm=[(a,b)for a,b in disagree if answers(a)!=answers(b) and sorted(answers(a))==sorted(answers(b))]
    print(country,'total, world history, same options ordered, permuted',len(disagree),sum(a['Subject']=='high_school_world_history'for a,b in disagree),len(same),len(perm))
    if country in ['KO-KR','ZH-CN']:
        french=history(fr);dst=history(local)
        assert len(french)==len(dst)==237
        nums=[num(q) for q in french];nums2=[num(q) for q in dst]
        a=labels(french);b=labels(dst)
        unique={n for n in set(nums)&set(nums2)if n and nums.count(n)==nums2.count(n)==1}
        links=[(nums.index(n),nums2.index(n)) for n in unique]
        print('Unique digit matches, nonzero offsets, labels agree',len(links),sum(i!=j for i,j in links),sum(a[i]==b[j] for i,j in links))
        print('delta',collections.Counter(j-i for i,j in links))
        for lag in range(-6,7):
            score=sum(a[i]==b[i+lag]for i in range(len(a))if 0<=i+lag<len(b))
            eq=sum(a[i]==b[j]for i,j in links if j-i==lag)
            fields.append([country,lag,237-abs(lag),score,sum(j-i==lag for i,j in links),eq])
        print('max phase match',max(fields[-13:],key=lambda r:r[3]))
with open('order.csv','w',newline='')as f:
    w=csv.writer(f);w.writerow('locale shift comparable equal unique_number_matches equal_on_matches'.split());w.writerows(fields)
