"""Where the end-of-turn hook sent an agent back, what the agent had just said, and what it did next.

    python3 evals/runs/stops.py OUT_DIR
"""
import json,sys,re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from research_loom.records.store import Store
for root in sorted(p.parent for p in Path(sys.argv[1]).glob('*/log.jsonl')):
    log=[json.loads(l) for l in open(root/'log.jsonl') if l.startswith('{')]
    asks=[]; out=[]
    for n,e in enumerate(log):
        t=json.dumps(e)
        if e['type']!='assistant' and 'this research run is not finished' in t and e.get('type')!='result':
            m=re.search(r'not finished\. (.{0,110})',t); 
            prev=next((c['text'] for x in reversed(log[:n]) if x['type']=='assistant' for c in x['message']['content'] if c['type']=='text'),'')
            nxt=[c.get('name') or c.get('text','')[:200] for x in log[n:n+14] if x['type']=='assistant' for c in x['message']['content'] if c['type'] in('text','tool_use')][:5]
            asks.append((m and m[1],prev[-230:],nxt))
    r=None
    try:
        s=Store(root/'project'); hs=[s.view(i) for i in s.list_runs()]; h=max((h for h in hs if next(iter(h['Run'].values()))['kind']!='check_only'),key=lambda v:len(v['Report'])); r=next(iter(h['Run'].values()))
    except Exception as x: pass
    page=list((root/'project').glob('research/*/report.html'))
    print('==',root.name,'done' if (root/'summary.json').exists() else 'RUNNING','turns',sum(e['type']=='result' for e in log),'rounds',r and len(r.get('audits')),'reviews',r and r.get('reviews'),'asks',r and r.get('asks'),'ended',r and r.get('ended'),'partial',r and r.get('partial'),'page',bool(page))
    for a in asks: print('   ASK',a[0],'\n     BEFORE',a[1].replace('\n',' '),'\n     AFTER',[str(x).replace('\n',' ') for x in a[2]])
