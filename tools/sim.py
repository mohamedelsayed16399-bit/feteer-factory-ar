import json,threading,http.server,functools,time,os
from playwright.sync_api import sync_playwright
ROOT='/home/hatch/workspace/games-visual-upgrade/feteer-factory-ar'
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=ROOT))
threading.Thread(target=srv.serve_forever,daemon=True).start(); port=srv.server_address[1]
URL=f'http://127.0.0.1:{port}/index.html'
errs=[]; out={}
def tap_id(pg,sel):
    b=pg.evaluate(f"()=>{{const r=document.querySelector('{sel}').getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]}}")
    pg.touchscreen.tap(b[0],b[1])
def tap_text(pg,txt):
    bb=pg.get_by_text(txt).bounding_box(); pg.touchscreen.tap(bb['x']+bb['width']/2,bb['y']+bb['height']/2)
def hook(pg):
    pg.on('console',lambda m:errs.append(m.type+': '+m.text) if m.type=='error' else None)
    pg.on('pageerror',lambda e:errs.append('pageerror: '+str(e)))
    pg.on('response',lambda r:errs.append(f'http{r.status}: {r.url}') if r.status>=400 else None)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,
        user_agent='Mozilla/5.0 (Linux; Android 14; SM-A165F) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36')
    pg=ctx.new_page(); hook(pg)
    pg.goto(URL); pg.wait_for_timeout(1200)
    out['boot']=pg.evaluate("()=>({cards:document.querySelectorAll('.it').length,icons:document.querySelectorAll('.it canvas').length,hint:getComputedStyle(document.getElementById('hint')).opacity,barH:document.getElementById('bar').offsetHeight,scene:[document.getElementById('scene').width,document.getElementById('scene').height]})")
    # human pace: 32 taps ~7/s
    print("STEP",'# human pace: 32 taps ~7/s',flush=True)
    for i in range(32):
        pg.touchscreen.tap(195,330); pg.wait_for_timeout(90)
    out['after_taps']=pg.evaluate("()=>({n:__t.S.n,cl:__t.S.cl,cpc:__t.cpc()})")
    tap_id(pg,'#uc'); pg.wait_for_timeout(400)          # buy stronger hand (15)
    out['buy_hand']=pg.evaluate("()=>({n:__t.S.n,lv:__t.S.lv,cpc:__t.cpc()})")
    for i in range(24):
        pg.touchscreen.tap(195,330); pg.wait_for_timeout(80)
    tap_id(pg,'#ua'); pg.wait_for_timeout(300)          # buy ست البيت (50)
    n0=pg.evaluate("__t.S.n"); pg.wait_for_timeout(2100)
    out['auto_income']=pg.evaluate("()=>({n:__t.S.n,pps:__t.pps(),lv:__t.S.lv})"); out['auto_income']['gained']=out['auto_income']['n']-n0
    # unaffordable buy is no-op
    print("STEP",'# unaffordable buy is no-op',flush=True)
    before=pg.evaluate("()=>({n:__t.S.n,lv:JSON.stringify(__t.S.lv)})")
    tap_id(pg,'#ug'); pg.wait_for_timeout(300)
    after=pg.evaluate("()=>({n:__t.S.n,lv:JSON.stringify(__t.S.lv)})")
    out['unaffordable_noop']=(before['lv']==after['lv'])
    # shop scroll to bottom: last card reachable
    print("STEP",'# shop scroll to bottom: last card reach',flush=True)
    pg.evaluate("document.getElementById('shop').scrollTop=99999"); pg.wait_for_timeout(400)
    out['shop_bottom']=pg.evaluate("()=>{const s=document.getElementById('shop'),l=document.getElementById('ug').getBoundingClientRect(),r=s.getBoundingClientRect();return{scrollable:s.scrollHeight>s.clientHeight,lastVisible:l.bottom<=r.bottom+2&&l.top>=r.top-2}}")
    pg.screenshot(path=ROOT+'/screenshots/after-shop-bottom.png')
    pg.evaluate("document.getElementById('shop').scrollTop=0")
    # golden star forced
    print("STEP",'# golden star forced',flush=True)
    pg.evaluate("document.getElementById('gold').style.display='block'")
    gb=pg.evaluate("()=>{const r=document.getElementById('gold').getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]}")
    pg.touchscreen.tap(gb[0],gb[1]); pg.wait_for_timeout(400)
    out['gold']=pg.evaluate("()=>({mult:__t.S.mult,mt:__t.S.mt,n:__t.S.n})")
    # sound toggle
    print("STEP",'# sound toggle',flush=True)
    tap_id(pg,'#snd'); out['snd_off']=pg.evaluate("__t.S.snd"); tap_id(pg,'#snd'); out['snd_on']=pg.evaluate("__t.S.snd")
    # fps over 3s
    print("STEP",'# fps over 3s',flush=True)
    out['fps']=pg.evaluate("""()=>new Promise(res=>{let f=0;const t0=performance.now();
      const step=()=>{f++;if(performance.now()-t0<2000)requestAnimationFrame(step);else res(Math.round(f/2))};
      requestAnimationFrame(step)})""")
    out['particles']=pg.evaluate("__scene.parts"); out['dpr']=pg.evaluate("__scene.dpr")
    # persistence across reload
    print("STEP",'# persistence across reload',flush=True)
    saved=pg.evaluate("()=>({n:__t.S.n,lv:__t.S.lv,cl:__t.S.cl})")
    pg.reload(); pg.wait_for_timeout(1000)
    out['persist']=pg.evaluate("()=>({n:__t.S.n,lv:__t.S.lv,cl:__t.S.cl})"); out['persist']['saved_n']=saved['n']
    # export download
    print("STEP",'# export download',flush=True)
    with pg.expect_download() as dl:
        pg.evaluate("museExportLS()")
    dl.value.save_as('/tmp/feteer-backup.json')
    out['export_keys']=list(json.load(open('/tmp/feteer-backup.json')).keys())
    # reset cancel then accept (small tot: no prestige)
    print("STEP",'# reset cancel then accept (small tot: n',flush=True)
    tap_id(pg,'#rst'); pg.wait_for_timeout(400)
    tap_text(pg,'إلغاء'); pg.wait_for_timeout(300)
    out['reset_cancel_kept']=pg.evaluate("__t.S.cl")
    tap_id(pg,'#rst'); pg.wait_for_timeout(400)
    tap_text(pg,'تأكيد'); pg.wait_for_timeout(400)
    out['after_reset']=pg.evaluate("()=>({n:__t.S.n,tot:__t.S.tot,lv:__t.S.lv,cards:document.querySelectorAll('.it').length})")
    # import restores
    print("STEP",'# import restores',flush=True)
    pg.set_input_files('#bar input[type=file]','/tmp/feteer-backup.json'); pg.wait_for_timeout(1200)
    out['after_import']=pg.evaluate("()=>({lv:__t.S.lv,cl:__t.S.cl})")
    # offline earnings seed (2h ago, pps>0)
    print("STEP",'# offline earnings seed (2h ago, pps>0)',flush=True)
    pg2=ctx.new_page(); hook(pg2)
    seed=json.dumps({'n':100,'tot':100000,'lv':{'a':10,'o':4},'last':int(time.time()*1000)-2*3600*1000,'snd':0,'cl':9})
    pg2.add_init_script(f"localStorage.setItem('feteer_factory_v1',{json.dumps(seed)})")
    pg2.goto(URL); pg2.wait_for_timeout(900)
    out['offline']=pg2.evaluate("()=>({n:__t.S.n,pps:__t.pps()})")  # expect 100+ (5+12)*7200*.5=61200
    # prestige reset path
    print("STEP",'# prestige reset path',flush=True)
    pg2.evaluate("__t.S.tot=5000000"); tap_id(pg2,'#rst'); pg2.wait_for_timeout(400)
    out['prestige_dialog']=pg2.evaluate("document.querySelector('.muse-confirm-overlay p').textContent")
    tap_text(pg2,'تأكيد'); pg2.wait_for_timeout(400)
    out['after_prestige']=pg2.evaluate("()=>({pres:__t.S.pres,n:__t.S.n,lv:__t.S.lv})")
    # other viewports render + no overflow
    print("STEP",'# other viewports render + no overflow',flush=True)
    for name,w,h in [('small',360,740),('wide',520,900)]:
        p3=ctx.new_page(); hook(p3); p3.set_viewport_size({'width':w,'height':h})
        p3.goto(URL); p3.wait_for_timeout(1100)
        out[name]=p3.evaluate("()=>({sw:document.documentElement.scrollWidth,iw:innerWidth,barH:document.getElementById('bar').offsetHeight,shopH:document.getElementById('shop').clientHeight})")
        p3.screenshot(path=f'{ROOT}/screenshots/after-{name}.png'); p3.close()
    # manifest icons reachable
    print("STEP",'# manifest icons reachable',flush=True)
    out['icons_http']=pg.evaluate("""async()=>{const r={};for(const u of ['icon-192.png','icon-512.png','icon-maskable-512.png','icon.svg','manifest.json','sw.js']){const x=await fetch(u);r[u]=x.status}return r}""")
    b.close()
print(json.dumps(out,ensure_ascii=False,indent=1))
print('ERRORS:',json.dumps(errs,ensure_ascii=False))
