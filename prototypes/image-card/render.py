import sys,os,json,time,mimetypes
sp,repo=sys.argv[1:3]; sys.path.insert(0,repo)
from jinja2 import Environment,FileSystemLoader
from horse_pose import assign_pose
from playwright.sync_api import sync_playwright
env=Environment(loader=FileSystemLoader([repo+'/templates',sp]),autoescape=True); T=env.get_template('card.html')
P=json.load(open(sp+'/corpus.json',encoding='utf-8'))
for p in P:
    while p['lines'] and not p['lines'][-1]: p['lines'].pop()
    while p['lines'] and not p['lines'][0]: p['lines'].pop(0)
n=lambda p:sum(map(len,p['lines'])); wide=lambda p:max(sum(len(h['display'])+1 for h in L) for L in p['lines'])
s=sorted(P,key=n)
pick={'short':next(p for p in s if n(p)>=3),'typical':min(P,key=lambda p:abs(n(p)-14)+abs(len(p['lines'])-6)+abs(wide(p)-35)/5),
 'wide':sorted(P,key=wide)[int(.9*len(P))],'long':s[int(.93*len(s))],'longest':s[-1]}
FIT="""mode=>{const poem=document.querySelector('.card-poem'),b=document.querySelector('.card-body'),c=document.querySelector('.card');
 const room=()=>1400-document.querySelector('.card-head').offsetHeight-document.querySelector('.card-foot').offsetHeight-56; let z=1.35;
 if(mode=='fit'){poem.style.maxWidth='none';poem.classList.add('nowrap');const w=poem.scrollWidth+70,h=poem.scrollHeight;
   z=Math.min(2,880/w); if(h*z>room()) z=room()/h; if(z<.8){z=.8; if(w*z>880){poem.classList.remove('nowrap');poem.style.maxWidth='100%';}}}
 poem.style.zoom=z; let cut=0; const L=[...poem.querySelectorAll('.poem-line-out')];
 if(poem.getBoundingClientRect().height>room()+4){c.classList.add('is-truncated');const m=room()-document.querySelector('.card-more').offsetHeight;
   while(L.length>1&&(poem.getBoundingClientRect().height>m||!L[L.length-1].children.length)){L.pop().remove();cut++}}
 return {z:+z.toFixed(2),cut,h:c.offsetHeight,oneLinePerLine:poem.classList.contains('nowrap')}}"""
def route(r):
    u=r.request.url
    if u=='http://card.test/': r.fulfill(body=html,content_type='text/html')
    elif u.startswith('http://card.test/static/'):
        f=repo+u[len('http://card.test'):].split('?')[0]; r.fulfill(path=f,content_type=mimetypes.guess_type(f)[0])
    elif 'fonts.g' in u: r.continue_()   # prototype only; the build self-hosts
    else: r.abort()
with sync_playwright() as pw:
    t=time.time(); b=pw.chromium.launch(); print('launch %.1fs'%(time.time()-t))
    for k,p in pick.items():
        for L in p['lines']:
            for h in L: assign_pose(h)
        html=T.render(p=p)
        for mode in ('same','fit'):
            t=time.time(); g=b.new_page(viewport={'width':1000,'height':600},device_scale_factor=2); g.route('**/*',route); g.goto('http://card.test/',wait_until='load'); g.evaluate('document.fonts.ready.then(()=>1)')
            r=g.evaluate(FIT,mode); f=f'{sp}/cards/{k}-{mode}'; c=g.locator('.card'); c.screenshot(path=f+'.jpg',type='jpeg',quality=85); c.screenshot(path=f+'.png')
            print(k,mode,p['code'],'horses',n(p),'lines',len(p['lines']),r,'jpg %dKB png %dKB'%(os.path.getsize(f+'.jpg')//1024,os.path.getsize(f+'.png')//1024),'%.1fs'%(time.time()-t)); g.close()
    # contact sheet for review
    row=''.join(f'<div><h2>{k}</h2><img src="data:image/jpeg;base64,{__import__("base64").b64encode(open(f"{sp}/cards/{k}-{m}.jpg","rb").read()).decode()}"></div>' for m in ('same','fit') for k in pick)
    g=b.new_page(viewport={'width':1900,'height':900}); g.set_content('<style>body{margin:14px;display:grid;grid-template-columns:repeat(5,1fr);gap:14px;align-items:start;font:14px sans-serif}img{width:100%}h2{margin:0 0 4px}</style>'+row); g.screenshot(path=sp+'/cards/sheet.png',full_page=True)
