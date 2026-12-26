"""Quotes that sit in a PDF behind a cover page: are they located, and are altered ones refused?

    python3 evals/sources/cover_pages.py OUT_DIR

Truth comes from another PDF reader (pdftotext), not from Loom's own. Needs the network; takes about two minutes.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from research_loom import ops  # noqa: E402
from research_loom.sources.load import from_response  # noqa: E402
from research_loom.sources.net import Net  # noqa: E402

S = Path(sys.argv[1])
(S / 'pdf').mkdir(parents=True, exist_ok=True)
U = Path(__file__).with_suffix('.txt').read_text().split()
net = Net()


def one(u):
    c = from_response(net.get(u))
    return u, c.reason or c.shortfall()[0], c.identity.get('pdfs', []), len(c.text)


random.seed(11)
def sentences(path):
    t=subprocess.run(['pdftotext',path,'-'],capture_output=True,timeout=40).stdout.decode('utf8','replace')
    pages=t.split('\f'); mid=pages[1:-2] or pages; out=[]
    for p in mid:
        for para in re.split(r'\n\s*\n',p):
            para=re.sub(r'(?<=[a-z])-\n(?=[a-z])','',para); para=' '.join(para.split())
            for s in re.findall(r'(?<=[.] )[A-Z][^.!?]{50,220}(?=\. [A-Z])',para):
                w=s.split()
                if 9<=len(w)<=28 and '"' not in s and '“' not in s and all(re.match(r"^[\w'’,;:()%–-]+$",x) for x in w) and sum(len(x)<2 for x in w)<4: out.append(s)
    return out
class Memo:  # one shared cache, so the true, altered and control checks fetch each page once
    def __init__(s): s.held={}; s.asked=[]
    def get(s,u,**k):
        s.asked.append(u)
        if u not in s.held: s.held[u]=net.get(u,**k)
        return s.held[u]
web=Memo()
R=list(ThreadPoolExecutor(30).map(one,U)); pages=[r for r in R if r[2]]
print('pages with a PDF',len(pages),'hosts',len({urlsplit(r[0]).hostname for r in pages}))
def fetch(r):
    i=U.index(r[0]); pick=r[2][0] if r[2][0][1] else random.Random(i).choice(r[2]); b=net.get(pick[0])
    if b.reason or b.body[:5]!=b'%PDF-': return r,pick,None,b.reason or 'not a pdf'
    p=str(S/'pdf'/f'{i}.pdf'); open(p,'wb').write(b.body); web.held[pick[0]]=b
    s=sentences(p); return r,pick,s,'' if len(s)>5 else 'no text'
G=list(ThreadPoolExecutor(20).map(fetch,pages)); ok=[g for g in G if not g[3]]
for g in G:
    if g[3]: print('left out',g[0][0],g[3])
def twin(q):
    w=q.split(); k=random.choice([i for i in range(2,len(w)-2) if len(w[i])>4 and w[i].isalpha()] or [3]); w[k]=random.choice(['purple','eleven','seldom','rabbits','northern']); return ' '.join(w)
rows=[]
for n,(r,p,s,_) in enumerate(ok):
    a,b=random.sample(s,2); other=ok[(n+7)%len(ok)][2]
    rows+=[(r[0],p[0],'true',a),(r[0],p[0],'true',b),(r[0],p[0],'twin',twin(a)),(r[0],p[0],'twin',twin(b)),(r[0],p[0],'control',random.choice(other))]
def check(job):
    i,(r,p,s,_)=job; mine=[x for x in rows if x[0]==r[0]]
    text='\n\n'.join(f'Sentence {k} says so.[^{k}]' for k in range(len(mine)))+'\n\n'+'\n'.join(f'[^{k}]: "{x[3]}" {x[0]}' for k,x in enumerate(mine))
    with tempfile.TemporaryDirectory() as f: v=ops.check(text,f,net=web).data
    return [(x,c['evidence'][0]['state'],c['evidence'][0]['where'],c['evidence'][0]['reason']) for x,c in zip(mine,v['claims'])]
from collections import Counter
C=Counter(); W=Counter(); bad=[]
for res in ThreadPoolExecutor(8).map(check,enumerate(ok)):
    for x,st,wh,re_ in res:
        C[x[2],st]+=1
        if x[2]=='true': W[wh]+=1
        if x[2]=='true' and st!='located' or x[2]!='true' and st=='located': bad.append((x,st,re_))
print(len(ok),'pages',len({urlsplit(g[0][0]).hostname for g in ok}),'hosts'); 
for k,v in sorted(C.items()): print(k,v)
print(W)
extra=Counter(g[0][0] for g in ok)
for (u,p,k,q),st,re_ in bad: print(k,st,re_[:60],'|',u[:70],'|',p[-60:],'|',q[:200])
json.dump(rows,open(S/'rows.json','w'))
