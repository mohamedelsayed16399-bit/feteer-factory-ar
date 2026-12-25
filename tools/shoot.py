import sys, json
from playwright.sync_api import sync_playwright
# usage: shoot.py out.png [seed_json] [clicks] [wait_ms]
out=sys.argv[1]; seed=sys.argv[2] if len(sys.argv)>2 else None
clicks=int(sys.argv[3]) if len(sys.argv)>3 else 0
wait=int(sys.argv[4]) if len(sys.argv)>4 else 900
errors=[]
import threading,http.server,functools
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory='/home/hatch/workspace/games-visual-upgrade/feteer-factory-ar'))
threading.Thread(target=srv.serve_forever,daemon=True).start()
port=srv.server_address[1]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome',args=['--no-sandbox'])
    pg=b.new_page(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg.on('console', lambda m: errors.append(m.type+': '+m.text) if m.type in ('error','warning') else None)
    pg.on('pageerror', lambda e: errors.append('pageerror: '+str(e)))
    if seed:
        pg.add_init_script(f"localStorage.setItem('feteer_factory_v1', {json.dumps(seed)})")
    pg.goto(f'http://127.0.0.1:{port}/index.html')
    pg.wait_for_timeout(wait)
    for i in range(clicks):
        pg.tap('#fet'); pg.wait_for_timeout(90)
    if clicks: pg.wait_for_timeout(250)
    pg.screenshot(path=out)
    state=pg.evaluate("()=>({n:window.__t?__t.S.n:null,tot:window.__t?__t.S.tot:null,pps:window.__t?__t.pps():null,lv:window.__t?__t.S.lv:null,cnt:document.getElementById('cnt').textContent})")
    b.close()
print(json.dumps({'state':state,'errors':errors},ensure_ascii=False))
