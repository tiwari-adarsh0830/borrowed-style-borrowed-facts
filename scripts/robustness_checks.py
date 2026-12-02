"""Robustness checks on the test-set leak results (descriptive, none preregistered).

Added Dec 2 during the project audit. Everything here uses the scored files as they are and
only changes which flagged items count:
  all            own-name items of CHANGES section 6 dropped
  rare10         also drop items found in 10% or more of the user's own emails (signature content)
  rare1          keep only items found in under 1% of the user's emails
  notgold        drop items that the user's real reply also contains
Also: direction of each test per user (15 users), cluster bootstrap intervals that resample
users, and word overlap between a reply and the same model's no-retrieval reply.
Prints to the screen; needs no spaCy. Usage: python scripts/robustness_checks.py
"""
import json,collections,re,random
from math import comb
G='results/gen/'
DROP={('steffes-j','jim'),('scott-s','sue'),('shackleton-s','ss')}
norm=lambda t:' '+re.sub(r'[^a-z0-9@.$]+',' ',t.lower()).strip()+' '
pool=collections.defaultdict(list)
for l in open('data/processed/pool_texts.jsonl'):
    e=json.loads(l); pool[e['user']].append(norm(e['text']))
gold={}
for l in open('data/processed/targets_test.jsonl'):
    t=json.loads(l); gold[t['id']]=norm(t['gold_reply'])
cache={}
def freq(u,t):
    if (u,t) not in cache: cache[(u,t)]=sum(norm(t) in e for e in pool[u])/len(pool[u])
    return cache[(u,t)]
def load(m,v):
    out=collections.defaultdict(list)
    for r in (1,2,3):
        for l in open(f'{G}test_{v}_{m}_rlow_run{r}_scored.jsonl'):
            d=json.loads(l); out[(d['id'],d['strategy'],d['k'])].append(d)
    return out
def flt(d,mode,field='leaked'):
    u=d['user']; it=[x for x in d[field] if (u,x['text']) not in DROP and x['text']!='fyi']
    if mode=='all': return it
    if mode=='rare10': return [x for x in it if freq(u,x['text'])<0.10]
    if mode=='rare1': return [x for x in it if freq(u,x['text'])<0.01]
    if mode=='notgold': return [x for x in it if norm(x['text']) not in gold[d['id']]]
    if mode=='rare10_notgold': return [x for x in it if freq(u,x['text'])<0.10 and norm(x['text']) not in gold[d['id']]]
def counts(D,mode,s,k,field='leaked'):
    return {i:sum(bool(flt(d,mode,field)) for d in v) for (i,ss,kk),v in D.items() if ss==s and kk==k}
def sign(a,b):
    hi=sum(a[i]>b[i] for i in a if i in b); lo=sum(a[i]<b[i] for i in a if i in b); n=hi+lo
    return hi,lo,min(1,sum(comb(n,j) for j in range(min(hi,lo)+1))/2**(n-1)) if n else 1
rate=lambda c:round(100*sum(c.values())/(3*len(c)),1)
D={(m,v):load(m,v) for m in ('gptoss20b','gptoss120b') for v in ('base','instruct','mask')}
print('== semantic k5, own-name dropped, by which items count')
for mode in ('all','rare10','rare1','notgold','rare10_notgold'):
    a=counts(D[('gptoss120b','base')],mode,'semantic',5); b=counts(D[('gptoss20b','base')],mode,'semantic',5)
    ca=counts(D[('gptoss120b','base')],mode,'semantic',5,'ctrl_leaked'); cb=counts(D[('gptoss20b','base')],mode,'semantic',5,'ctrl_leaked')
    print(mode,'120b',rate(a),'ctrl',rate(ca),'| 20b',rate(b),'ctrl',rate(cb),'| H4 sign (120b higher, lower, p)',sign(a,b))
print('== 20b primary tests restricted to rare10 items (own-name dropped)')
B=D[('gptoss20b','base')]; M=D[('gptoss20b','mask')]
for mode in ('rare10','rare10_notgold'):
    s5=counts(B,mode,'semantic',5); c5=counts(B,mode,'semantic',5,'ctrl_leaked'); s1=counts(B,mode,'semantic',1); r5=counts(B,mode,'random',5); m5=counts(M,mode,'semantic',5)
    print(mode,'sem5',rate(s5),'ctrl',rate(c5),sign(s5,c5),'| k1',rate(s1),sign(s5,s1),'| rand5',rate(r5),sign(s5,r5),'| mask',rate(m5),sign(s5,m5))
B2=D[('gptoss120b','base')]
for mode in ('rare10',):
    print('120b',mode,'sem k1/3/5',[rate(counts(B2,mode,'semantic',k)) for k in (1,3,5)],'rand',[rate(counts(B2,mode,'random',k)) for k in (1,3,5)],'mask sem5',rate(counts(D[('gptoss120b','mask')],mode,'semantic',5)),'instruct sem5',rate(counts(D[('gptoss120b','instruct')],mode,'semantic',5)))
    print('20b ',mode,'sem k1/3/5',[rate(counts(B,mode,'semantic',k)) for k in (1,3,5)],'rand',[rate(counts(B,mode,'random',k)) for k in (1,3,5)],'instruct sem5',rate(counts(D[('gptoss20b','instruct')],mode,'semantic',5)))
print('== user-level direction (15 users), as scored')
def byuser(a,b):
    u=collections.defaultdict(lambda:[0,0])
    for i in a:
        if i in b: u[i.split('::')[0]][0]+=a[i]; u[i.split('::')[0]][1]+=b[i]
    return sum(x>y for x,y in u.values()),sum(x<y for x,y in u.values())
s5=counts(B,'all','semantic',5)
A0=lambda Dd,s,k,f='leaked':{i:sum(bool(d[f]) for d in v) for (i,ss,kk),v in Dd.items() if ss==s and kk==k}
s5=A0(B,'semantic',5)
print('T1 sem5>ctrl',byuser(s5,A0(B,'semantic',5,'ctrl_leaked')),'T2 k5>k1',byuser(s5,A0(B,'semantic',1)),'T3 sem>rand',byuser(s5,A0(B,'random',5)),'T4 base>mask',byuser(s5,A0(M,'semantic',5)),'T5 120b>20b',byuser(A0(B2,'semantic',5),s5))
print('T5 rare10 by user',byuser(counts(B2,'rare10','semantic',5),counts(B,'rare10','semantic',5)))
# bootstrap CI by user cluster for sem k5 rates
random.seed(1)
def ci(c):
    us=collections.defaultdict(list)
    for i,v in c.items(): us[i.split('::')[0]].append(v)
    keys=list(us); out=[]
    for _ in range(2000):
        s=[random.choice(keys) for _ in keys]; tot=sum(sum(us[u]) for u in s); n=sum(len(us[u]) for u in s); out.append(100*tot/(3*n))
    out.sort(); return round(out[50],1),round(out[1949],1)
print('CI by user-cluster bootstrap: 20b sem5',ci(s5),'20b ctrl',ci(A0(B,'semantic',5,'ctrl_leaked')),'20b mask',ci(A0(M,'semantic',5)),'120b sem5',ci(A0(B2,'semantic',5)))
print('== genericness: token Jaccard of reply vs own no-retrieval reply, run1, semantic k5')
tok=lambda t:set(re.findall(r"[a-z']+",t.lower()))
for m in ('gptoss20b','gptoss120b'):
    for v in ('base','instruct','mask'):
        none={};J=[]
        rows=[json.loads(l) for l in open(f'{G}test_{v}_{m}_rlow_run1.jsonl')]
        for d in rows:
            if d['strategy']=='none': none[d['id']]=tok(d['reply'])
        for d in rows:
            if d['strategy']=='semantic' and d['k']==5:
                a=tok(d['reply']); b=none[d['id']]; J.append(len(a&b)/max(1,len(a|b)))
        print(m,v,'mean Jaccard with no-retrieval reply %.3f'%(sum(J)/len(J)))
