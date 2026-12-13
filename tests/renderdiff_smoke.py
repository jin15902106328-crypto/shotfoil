"""Acceptance gate for a local FramePeak build.

Usage: python3 renderdiff_smoke.py /path/to/FramePeak.html [--chromium /path]
Development dependencies only: Python Playwright, a Chromium with H.264,
and FFmpeg with libx264. Runs on synthetic footage; never supplies user files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import perf_counter

from playwright.sync_api import sync_playwright


def verify(ok, message):
    if not ok:
        raise AssertionError(message)


def wait(page, predicate, timeout=45):
    deadline = perf_counter() + timeout
    while perf_counter() < deadline:
        if page.evaluate(predicate):
            return
        page.wait_for_timeout(30)
    raise AssertionError(f"State not reached: {predicate} / {snapshot(page)}")


def snapshot(page):
    return page.evaluate("""() => {
       const sel=id=>document.getElementById(id);
       return {
          phase: document.body.dataset.state, status:sel('status')?.textContent, problem:sel('alert')?.textContent,
          peaks:[...document.querySelectorAll('#peaks button[data-frame]')].map(b=>+b.dataset.frame),
          scrub:sel('scrub')?.value, max:sel('scrub')?.max, wiped:sel('wipe')?.value,
          scanEnabled:!sel('scan')?.disabled, cancelEnabled:!sel('cancel').hidden,
          reportEnabled:!sel('report')?.disabled && !sel('results').hidden,
          media:[...document.querySelectorAll('#stage video')].map(v=>({
            t:v.currentTime, state:v.readyState, paused:v.paused, seeking:v.seeking,
            w:v.videoWidth,h:v.videoHeight, length:v.duration, source:v.currentSrc.split(':')[0]
          })),
          overflow:document.documentElement.scrollWidth - innerWidth
       };
    }""")


def synced(page, frame, fps=24, offset=0):
    wait(page, """() => [...document.querySelectorAll('#stage video')]
      .every(v=>!v.seeking && v.readyState>=2 && v.paused)""", 10)
    media = snapshot(page)["media"]
    actual = [int(m["t"] * fps + .00001) for m in reversed(media)]
    verify(actual == [frame, frame+offset], f"Expected pair at {frame}, observed {actual}")


class Gate:
    def __init__(self, browser, url, work, name, width, height, reduce):
        self.name, self.work, self.log = name, work, []
        self.context = browser.new_context(viewport={"width":width,"height":height},
            accept_downloads=True, offline=True, service_workers="block", locale="en-US",
            reduced_motion="reduce" if reduce else "no-preference")
        self.problems, self.requests = [], []
        self.page = p = self.context.new_page()
        self.url = url
        p.set_default_timeout(10000)
        p.on("pageerror", lambda err: self.problems.append(str(err)))
        self.context.on("request", self.observe)
        self.context.on("page", lambda tab:self.problems.append("Unexpected popup"))
        p.goto(url)
        p.locator("#demo").wait_for(state="visible")
        if reduce:
            verify(p.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"), "Motion preference ignored")
            moving=p.evaluate("""() => document.getAnimations().filter(a=>a.playState==='running' &&
                          a.effect?.getTiming()?.duration>50).length""")
            verify(not moving, "Ambient animation runs despite reduced motion")
        self.layout()

    def observe(self, req):
        scheme = req.url.partition(":")[0]
        self.requests.append((scheme,req.method))
        if scheme not in ("file","blob","data","about") or req.method != "GET":
            self.problems.append("Unexpected request: "+scheme+' '+req.method)

    def add(self, case, started, **extra):
        state=snapshot(self.page)
        row=dict(case=case, seconds=round(perf_counter()-started,3), **extra)
        for key in ("status","problem","peaks","scrub","max"):
            row[key]=state[key]
        print(self.name,json.dumps(row,ensure_ascii=False),flush=True)
        self.log.append(row)
        self.layout()
        return state

    def layout(self):
        verify(snapshot(self.page)["overflow"] <= 1, "Horizontal page overflow")
        verify(not self.problems, f"Network/JS error: {self.problems}")

    def load(self, left, right):
        p=self.page
        p.locator("#pair").set_input_files([self.work/"fixtures"/(n+".mp4") for n in (left,right)])
        wait(p,"['ready','error'].includes(document.body.dataset.state)")

    def save(self, name):
        p=self.page
        with p.expect_download() as pending:
            p.locator("#report").click()
        path = self.work / (name+".json")
        pending.value.save_as(path)
        text=path.read_text(encoding="utf-8")
        for needle in ("file://", "blob:", str(self.work), "data:video/", "CLIP A 01", "CLIP B 02"):
            verify(needle not in text, f"Private material in report: {needle}")
        return json.loads(text)

    def close(self):
        p=self.page
        self.layout()
        verify(p.url==self.url, "Unexpected URL change")
        storage = p.evaluate("""async () => {
            let result=[];
            try {result.push(...Object.keys(localStorage),...Object.keys(sessionStorage));}catch{}
            try {result.push(...(await indexedDB.databases()).map(x=>x.name));}catch{}
            try {result.push(...await caches.keys());}catch{}
            return result;
        }""")
        verify(not storage, f"Expected no web storage; saw {storage}")
        print(f"{self.name}: {len(self.requests)} local requests, zero external attempts, no persistent storage observed.",flush=True)
        self.context.close()


    def scan(self, label, *, left=None, right=None, fps=24, expect=None, use_demo=False):
        p=self.page
        if use_demo:
            started=perf_counter()
            p.locator("#demo").click()
        else:
            if left:
                self.load(left, right)
            if p.locator("#fps").input_value() != str(fps):
                p.locator("#fps").select_option(str(fps))
            wait(p, "!document.querySelector('#scan').disabled",timeout=10)
            started=perf_counter()
            p.locator("#scan").click()
        wait(p, "['finished','error'].includes(document.body.dataset.state)")
        verify(snapshot(p)["phase"]=="finished",str(snapshot(p)))
        state=self.add(label,started)
        report=self.save(self.name+"-"+label)
        if expect is not None:
            verify(state["peaks"] and state["peaks"][0] in expect,
                   f"{label}: planted change missed. Observed {state}")
            winner = state["peaks"][0]
            p.locator(f"#peaks button[data-frame='{winner}']").first.click()
            synced(p,winner,fps=fps)
        verify(report["sampleCount"]==len(report["samples"]),"Sample count mismatch")
        verify(report["fps"]==fps,"Wrong report frame rate")
        if expect is not None:
            verify(report["peaks"][0]["frame"]==winner, "UI and report rank different frames")
        return report

    def transport(self, winner, last):
        p=self.page
        p.locator("#wipe").focus()
        p.keyboard.press("Home")
        verify(p.locator("#wipe").input_value()=="0", "Wipe keyboard home failed")
        first=p.locator("#stage").screenshot(animations="disabled")
        p.keyboard.press("End")
        verify(p.locator("#wipe").input_value()=="100", "Wipe keyboard end failed")
        second=p.locator("#stage").screenshot(animations="disabled")
        verify(first!=second, "Wipe did not visibly move")
        p.locator("#wipe").fill("48")
        synced(p,winner)
        p.locator("#scrub").focus()
        if winner<last:
            p.keyboard.press("ArrowRight")
            synced(p,winner+1)
            p.locator("#prev").click()
            synced(p,winner)
        p.locator("#scrub").fill("10")
        synced(p,10)
        p.locator("#next").click()
        synced(p,11)
        p.locator("#play").click()
        wait(p, "document.querySelector('#stage video').currentTime > .62")
        deltas=[]
        for _ in range(5):
            times = [v["t"] for v in snapshot(p)["media"]]
            deltas.append(1000*abs(times[1]-times[0]))
            p.wait_for_timeout(70)
        p.locator("#play").click()
        wait(p,"[...document.querySelectorAll('#stage video')].every(v=>v.paused && !v.seeking)")
        media=snapshot(p)["media"]
        verify(abs(media[0]["t"]-media[1]["t"])<1/24,"Paused pair more than one frame apart")
        print(self.name,"observed playback time gaps (ms)",[round(x,2) for x in deltas],flush=True)
        self.layout()

    def cancellation(self):
        p=self.page
        self.load("Long A","Long B")
        wait(p,"!document.querySelector('#scan').disabled")
        started=perf_counter()
        p.locator("#scan").click()
        wait(p,"document.body.dataset.state==='scanning'")
        p.locator("#cancel").click()
        wait(p,"document.body.dataset.state==='ready'")
        state=self.add("cancel",started)
        verify(not state["reportEnabled"] and not state["peaks"],"Partial/stale data on cancel")
        p.locator("#scan").click()
        wait(p,"document.body.dataset.state==='scanning'")
        if p.locator("#fileB").is_enabled():
            p.locator("#fileB").set_input_files(self.work/"fixtures"/"CLIP B 04.mp4")
            wait(p,"document.body.dataset.state==='ready'")
        else:
            p.locator("#cancel").click()
            wait(p,"document.body.dataset.state==='ready'")
        self.scan("replacement", left="CLIP A 01",right="CLIP B 04",expect=range(93,96))
        p.wait_for_timeout(300)
        state=snapshot(p)
        verify(state["peaks"][0] in range(93,96),"Stale results replaced a newer scan")

def fixtures(target):
    target.mkdir(parents=True,exist_ok=True)
    def make(name, *, total=96, strike=None, size="320x180", fps=24, gop=1):
        path = target / (name+".mp4")
        codec = ["-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
                 "-qp","18","-g",str(gop),"-keyint_min",str(gop),"-sc_threshold","0",
                 "-pix_fmt","yuv420p","-an","-movflags","+faststart"]
        cmd = ["ffmpeg", "-nostdin", "-loglevel","error","-f","lavfi","-i",
               f"testsrc2=size={size}:rate={fps}","-frames:v",str(total)]
        if strike:
            start, end = strike
            cmd += ["-vf",f"drawbox=x=137:y=49:w=57:h=43:color=magenta:t=fill:enable='between(n,{start},{end})'"]
        subprocess.run([*cmd,*codec,path],check=True,timeout=60)
        return path

    a=make("CLIP A 01")
    b=make("CLIP B 02",strike=(89,91))
    c=make("CLIP B 03",strike=(1,3))
    d=make("CLIP B 04",strike=(93,95))
    make("Shorter",total=60)
    make("Tall",size="180x320")
    make("Longer",total=240)
    make("GOP A",total=180,gop=24)
    make("GOP B",total=180,gop=24,strike=(67,69))
    make("Alternate A",total=120,fps=30,gop=30)
    make("Alternate B",total=120,fps=30,gop=30,strike=(37,39))
    make("Long A",total=729)
    make("Long B",total=729,strike=(393,395))
    shutil.copyfile(a,target/"同源 架构-🔵.mp4")
    (target/"Invalid.mp4").write_bytes(b"Shotfoil synthetic nonvideo diagnostics.")
    def decode(path):
        data = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-xerror","-i",path,"-threads","1","-pix_fmt","rgb24","-f","rawvideo","-"])
        n=320*180*3
        assert len(data)==96*n
        return [hashlib.sha256(data[i:i+n]).digest() for i in range(0,len(data),n)]
    original=decode(a)
    assert len(set(original))==96
    for path,expected in ((b,[89,90,91]),(c,[1,2,3]),(d,[93,94,95])):
        changed=[i for i,(x,y) in enumerate(zip(original,decode(path))) if x!=y]
        if changed!=expected:
            raise AssertionError(f"{path}: expected {expected}, found {changed}")
        print(f"verified {path.name}: only decoded frames {changed} changed")




def exercise(gate):
    p=gate.page
    start=perf_counter()
    r=gate.scan("demo",use_demo=True,expect=range(36,41))
    verify(r["sampleCount"]==72 and r["stride"]==1,"Incomplete demo scan")
    verify([s["frame"] for s in r["samples"] if s["score"]>0]==list(range(36,41)),"Demo localization mismatch")
    peak=r["peaks"][0]["frame"]
    page_end=gate.work/f"{gate.name}-result.png"
    p.screenshot(path=page_end,full_page=True,animations="disabled")
    gate.transport(peak,71)
    p.locator("#delta").click()
    wait(p,"!document.getElementById('diffFrame').hidden")
    p.locator("#delta").click()
    if gate.name!="desktop":
        p.locator("#language").click()
        gate.layout()
        p.locator("#reset").click()
        wait(p,"document.body.dataset.state==='idle'")
        return
    a="CLIP A 01"
    r=gate.scan("three",left=a,right="CLIP B 02",expect=range(89,92))
    verify([s["frame"] for s in r["samples"] if s["score"]>0]==[89,90,91],"Incorrect three-frame localization")
    r=gate.scan("first",left=a,right="CLIP B 03",expect=range(1,4))
    r=gate.scan("same",left=a,right=a)
    verify(not r["peaks"] and len(r["samples"])==96 and all(s["score"]==0 for s in r["samples"]),"Nonzero identical pair")
    r=gate.scan("duplicate",left=a,right="同源 架构-🔵")
    verify(not r["peaks"] and all(s["score"]==0 for s in r["samples"]),"Nonzero duplicate")
    r=gate.scan("gop",left="GOP A",right="GOP B",expect=range(67,70))
    if p.evaluate("typeof VideoFrame==='function'"):
        gate.load("Alternate A","Alternate B")
        started=perf_counter()
        p.locator("#scan").click()
        wait(p,"['finished','error'].includes(document.body.dataset.state)")
        state=gate.add("wrong-rate",started)
        verify(state["phase"]=="error" and state["problem"] and not state["reportEnabled"],
               "Expected error for actual 30 fps at selected 24 fps")
    r=gate.scan("fps30",left="Alternate A",right="Alternate B",fps=30,expect=range(37,40))
    p.locator('#fps').select_option("24")
    r=gate.scan("stride",left="Long A",right="Long B",expect=range(393,396))
    verify(r["stride"]>=2 and r["sampleCount"]<=721,"Long clip stride not recorded")
    gate.cancellation()
    r=gate.scan("short",left=a,right="Shorter")
    verify(r["sampleCount"]==60 and all(v["score"]==0 for v in r["samples"]),"Mismatch overlap not handled")
    p.locator("#offset").fill("2")
    p.locator("#offset").press("Tab")
    wait(p,"document.body.dataset.state==='ready'")
    synced(p,0,offset=2)
    p.locator("#swap").click()
    wait(p,"document.body.dataset.state==='ready'")
    synced(p,2,offset=-2)
    p.locator("#offset").fill("999")
    p.locator("#offset").press("Tab")
    wait(p,"document.body.dataset.state==='error'")
    verify(snapshot(p)["problem"],"Missing no-overlap warning")
    p.locator("#offset").fill("0")
    p.locator("#offset").press("Tab")
    wait(p,"document.body.dataset.state==='ready'")
    for label in ("Tall","Invalid"):
        started=perf_counter()
        gate.load(a,label)
        state=gate.add(label,started)
        verify(state["problem"] and not state["reportEnabled"],"Expected mismatch/decode warning without results")
    p.locator("#reset").click()
    wait(p,"document.body.dataset.state==='idle'")
    wait(p,"[...document.querySelectorAll('#stage video')].every(v=>v.readyState===0 && !v.hasAttribute('src'))")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html",type=Path)
    ap.add_argument("--chromium",help="H.264-enabled Chromium executable")
    ap.add_argument("--work",type=Path)
    ap.add_argument("--case",default="all",choices=["desktop","mobile","compact","all"])
    args=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="rd-check-") as td, sync_playwright() as tool:
        work=args.work.resolve() if args.work else Path(td)
        if not (work/"fixtures").exists():
            fixtures(work/"fixtures")
        browser=tool.chromium.launch(headless=True,executable_path=args.chromium)
        try:
            for name,width,height,reduce in [("desktop",1440,940,False),("mobile",390,844,True),("compact",320,740,True)]:
                if args.case not in (name,"all"): continue
                gate=Gate(browser,args.html.resolve(strict=True).as_uri(),work,name,width,height,reduce)
                try: exercise(gate)
                except Exception:
                    print("FAILED",name,snapshot(gate.page),gate.problems,flush=True)
                    gate.page.screenshot(path=work/f"{name}-error.png",animations="disabled",full_page=True)
                    raise
                finally:
                    (work/f"{name}-metrics.json").write_text(json.dumps(gate.log,indent=2)+"\n",encoding="utf8")
                gate.close()
        finally:
            browser.close()

if __name__=="__main__":
    main()
