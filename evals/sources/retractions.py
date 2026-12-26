"""Papers known to be retracted or under a concern, drawn at random from Crossref and PubMed: does Loom say so?

    python3 evals/sources/retractions.py
"""
import json
from pathlib import Path
import sys
import urllib.parse

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from research_loom.sources import notices  # noqa: E402
from research_loom.sources.net import Net  # noqa: E402

net=Net()
known=[]
for t,n in(('retraction',13),('expression_of_concern',7)):
    u=f'https://api.crossref.org/works?filter=update-type:{t}&sample=40&select=DOI,update-to'
    for w in json.loads(net.get(u,robots=False).body)['message']['items']:
        d=[x['DOI'] for x in w.get('update-to',[]) if x['type']==t and x['DOI'].lower()!=w['DOI'].lower()]
        if d and sum(k[1]==t for k in known)<n: known.append((d[0],t))
# PubMed route: retracted publications known only by PMID
r=json.loads(net.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=6&query='+urllib.parse.quote('PUB_TYPE:"Retracted Publication" AND FIRST_PDATE:[2015 TO 2019]'),robots=False).body)
pm=[('pmid:'+x['pmid'],'retraction') for x in r['resultList']['result'] if x.get('pmid')][:6]
out=[]
for k,t in [('doi:'+d,t) for d,t in known]+pm:
    f=notices.look_up(k,{},net); out.append((k,t,f['state'],f['reason'])); print(k,t,f['state'],f['reason'],[(n['type'],n['source'],n['date'],bool(n['address'])) for n in f['notices']][:3])
for d in ('10.1038/nature14539','10.1126/science.aac4716','10.1371/journal.pmed.0020124','10.1056/NEJMoa2034577'):
    print('clean?',d,notices.look_up('doi:'+d,{},net)['state'])
