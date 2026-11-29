from playwright.sync_api import sync_playwright
import json,sys
BASE="https://boringhousing.com/"
res={}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--host-resolver-rules=MAP boringhousing.com 185.199.108.153, MAP www.boringhousing.com 185.199.108.153"])
    for name,vp,mob in [("desktop",{"width":1440,"height":900},False),("mobile",{"width":390,"height":844},True)]:
        ctx=b.new_context(viewport=vp,is_mobile=mob,device_scale_factor=2 if mob else 1)
        pg=ctx.new_page()
        cons=[];bad=[];reqs=[]
        pg.on("console",lambda m,c=cons: c.append((m.type,m.text)) if m.type in("error","warning") else None)
        pg.on("pageerror",lambda e,c=cons: c.append(("pageerror",str(e))))
        pg.on("response",lambda r,bd=bad,rq=reqs: (rq.append(r.url), bd.append((r.status,r.url)) if r.status>=400 else None))
        pg.goto(BASE,wait_until="networkidle")
        r={}
        r["console"]=cons; r["bad_responses"]=bad; r["n_requests"]=len(reqs)
        r["overflow_x"]=pg.evaluate("document.documentElement.scrollWidth>window.innerWidth")
        r["title"]=pg.title()
        r["imgs_no_alt"]=pg.evaluate("Array.from(document.images).filter(i=>!i.alt||i.alt.length<10).map(i=>i.src)")
        r["imgs_total"]=pg.evaluate("document.images.length")
        r["lazy_below_fold"]=pg.evaluate("Array.from(document.images).filter(i=>i.getBoundingClientRect().top>window.innerHeight*1.5).filter(i=>i.loading!=='lazy').map(i=>i.src)")
        r["eager_above"]=pg.evaluate("Array.from(document.images).filter(i=>i.getBoundingClientRect().top<window.innerHeight).map(i=>i.loading+' '+i.src.split('/').pop())")
        r["first_visible_text"]=pg.evaluate("document.body.innerText.trim().split('\\n')[0]")
        r["video"]=pg.evaluate("(()=>{const v=document.querySelector('video');return {autoplay:v.autoplay,muted:v.muted,loop:v.loop,playsInline:v.playsInline,paused:v.paused,readyState:v.readyState,label:v.getAttribute('aria-label'),dur:v.duration}})()")
        # modal
        pg.click(".hero2 [data-open-dream]"); pg.wait_for_timeout(300)
        r["modal_open"]=pg.evaluate("document.getElementById('dreamModal').open")
        r["modal_focus"]=pg.evaluate("document.activeElement.id")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        r["modal_closed_by_esc"]=not pg.evaluate("document.getElementById('dreamModal').open")
        r["focus_returned"]=pg.evaluate("document.activeElement.className")
        # close via cancel, and backdrop
        pg.click(".hero2 [data-open-dream]"); pg.wait_for_timeout(200)
        pg.click("[data-close-dream].btn.g"); pg.wait_for_timeout(200)
        r["modal_closed_by_cancel"]=not pg.evaluate("document.getElementById('dreamModal').open")
        pg.click(".hero2 [data-open-dream]"); pg.wait_for_timeout(200)
        pg.click("#dSubmit"); r["empty_email_err"]=pg.inner_text("#dError")
        # tab loop stays inside dialog
        ins=[]
        for _ in range(12):
            pg.keyboard.press("Tab"); ins.append(pg.evaluate("!!document.activeElement.closest('#dreamModal')"))
        r["tab_stays_in_dialog"]=all(ins)
        pg.screenshot(path=f"screenshots/qa-modal-{name}.png")
        pg.keyboard.press("Escape")
        # sticky button
        pg.evaluate("window.scrollTo(0,1500)"); pg.wait_for_timeout(400)
        r["sticky_visible"]=pg.evaluate("getComputedStyle(document.getElementById('stickyDy')).opacity")
        # in-page anchors resolve
        r["broken_anchors"]=pg.evaluate("Array.from(document.querySelectorAll('a[href^=\"#\"]')).map(a=>a.getAttribute('href')).filter(h=>h.length>1&&!document.querySelector(h)).filter((v,i,a)=>a.indexOf(v)===i)")
        r["ext_links"]=pg.evaluate("Array.from(document.querySelectorAll('a[href^=\"http\"]')).map(a=>a.href).filter((v,i,a)=>a.indexOf(v)===i)")
        r["meta"]=pg.evaluate("""(()=>{const g=s=>{const e=document.querySelector(s);return e?(e.content||e.href):null};return {desc:g('meta[name=description]'),canon:g('link[rel=canonical]'),ogimg:g('meta[property="og:image"]'),ogtitle:g('meta[property="og:title"]'),ogurl:g('meta[property="og:url"]'),tw:g('meta[name="twitter:card"]'),icon:g('link[rel=icon]'),jsonld:document.querySelectorAll('script[type="application/ld+json"]').length,lang:document.documentElement.lang}})()""")
        r["h1_count"]=pg.evaluate("document.querySelectorAll('h1').length")
        r["not_tesla_first"]=pg.evaluate("document.querySelector('.not-tesla').getBoundingClientRect().top")
        r["page_height"]=pg.evaluate("document.documentElement.scrollHeight")
        res[name]=r
        ctx.close()
    b.close()
print(json.dumps(res,indent=1))
