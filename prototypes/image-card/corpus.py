# Read a sample of the site's own public poem pages (gently: 3 at a time)
import re,sys,json,html,random,statistics as st
from concurrent.futures import ThreadPoolExecutor as T
import requests
S=requests.Session(); B='https://poet.horse'
sm=S.get(B+'/sitemap.xml',timeout=20).text
codes=re.findall(r'<loc>https://poet\.horse/p/([^<]+)</loc>',sm); print('published in sitemap:',len(codes))
random.seed(7); pick=random.sample(codes,min(75,len(codes)))
def get(c):
    t=S.get(f'{B}/p/{c}',timeout=20).text
    m=re.search(r'<div class="poem-block">(.*?)</div>',t,re.S)
    if not m: return None
    lines=[[{'display':html.unescape(d),'coat':co.strip(),'is_famous':'famous-horse' in cl}
      for cl,co,d in re.findall(r'<(?:a|span) class="(poem-horse coat-([a-z0-9_-]+)[^"]*)".*?<span class="hz-word">(.*?)</span>',L,re.S)]
      for L in re.findall(r'<p class="poem-line-out">(.*?)</p>',m[1],re.S)]
    ti=re.search(r'poem-view-title-main">(.*?)</span>',t,re.S); at=re.search(r'poem-view-attribution">(.*?)<time',t,re.S)
    au=re.sub(r'\s+',' ',html.unescape(re.sub('<.*?>','',at[1]))).strip(' ·') if at else 'anonymous'
    return dict(code=c,title=html.unescape(ti[1]).strip(),author=au,lines=lines)
with T(3) as ex: P=[p for p in ex.map(get,pick) if p]
json.dump(P,open(sys.argv[1]+'/corpus.json','w',encoding='utf-8'))
def q(n,v): v=sorted(v); print(f'{n:22} min {v[0]} median {st.median(v)} p90 {v[int(.9*len(v))]} max {v[-1]}')
print('sampled',len(P))
q('lines',[len(p['lines']) for p in P]); q('horses',[sum(map(len,p['lines'])) for p in P])
q('horses in longest line',[max(map(len,p['lines'])) for p in P]); q('chars in longest line',[max(sum(len(h['display'])+1 for h in L) for L in p['lines']) for p in P])
q('poem text length',[sum(len(h['display'])+1 for L in p['lines'] for h in L) for p in P])
