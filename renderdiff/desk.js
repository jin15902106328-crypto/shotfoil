/* FramePeak by Shotfoil. All file processing and scoring stays in this tab. */
"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const videos = [$("videoA"), $("videoB")];
  const budget = 720;
  let zh = navigator.language.startsWith("zh");
  const en = (english, chinese) => zh ? chinese : english;
  const words = {
    local:["Local only · No uploads","本地处理 · 不上传"], reset:["Reset","重置"],
    title:["What changed between renders?","这两版，哪几帧变了？"],
    step:["Step","逐帧"], play:["Play","播放"], pause:["Pause","暂停"], space:["Space","空格"],
    demoCaption:["Tidal Orrery · 72 frames","潮汐星仪 · 72 帧"],
    tryStory:["One ring slips in front of the moon.","有一圈星尘穿过了月面。"],
    demo:["Find the changed frames","试看示例，找出变化帧"], sampleAgain:["Load the built-in pair","加载内置对照片"],
    wipe:["Wipe between A and B","拖动对比 A 与 B"], gain:["Absolute RGB ×4","RGB 绝对差 ×4"],
    prev:["Previous frame","上一帧"], next:["Next frame","下一帧"], seek:["Seek A","定位 A 帧"],
    delta:["Difference","差值图"], choose:["Your two clips","导入两版视频"], swap:["Swap A and B","交换 A 和 B"],
    before:["Choose before","选择修改前视频"], after:["Choose after","选择修改后视频"],
    drop:["Drop two videos or choose both","拖入或同时选择两条视频"], fps:["Frame rate","帧率"],
    offset:["B offset · frames","B 偏移 · 帧"],
    alignment:["Use matching framing and constant fps. +1 compares A0 with B1.","机位与恒定帧率需一致。偏移 +1 表示 A0 对比 B1。"],
    scan:["Analyze pair","分析两版"], cancel:["Cancel","取消"], trace:["Change over time","差异时间线"],
    graph:["Seek to a change sample","跳到采样点"], rgb:["Mean RGB difference · %","平均 RGB 差异 · %"],
    peaks:["Largest changes","差异峰值"], report:["Download JSON report","下载 JSON 报告"],
    method:["How the score works","如何计算差异"], warning:["A pixel change is not a bug verdict.","像素变化不等于渲染错误。"],
    metricText:[
      "A positive offset reads B later. We sample only the time shared by both clips. We target a quarter-frame past the frame start. We check decoded timestamps when available, otherwise we repeat seeks within the same frame. The browser scales both images to the same grid, 160 pixels on the long side. We average the absolute red, green and blue channel differences, divide by 255 and show a percentage. The difference view multiplies the visible change by four; it does not change the score.",
      "偏移为正时，B 取更晚的帧。仅分析两版重叠部分。按所选帧率，在每帧开始后四分之一帧的位置定位。优先核对解码时间戳，否则在同一帧内多次取样确认。浏览器将两帧缩放到相同尺寸，长边 160 像素，计算 RGB 各通道绝对差的平均值，除以 255 并显示百分比。差值图放大 4 倍，不影响分数。"],
    limits:[
      "Use two clips with the same framing, aspect ratio and constant frame rate. Enter their actual fps. Do not use variable or fractional frame rates. We do not detect fps, read embedded timecode or track motion. Up to 720 frames are sampled. Longer clips skip frames and can miss short changes. Up to five positive local maxima, at least a quarter second apart, are listed. Browser seeking is approximate; scaling, compression and color transforms can mask or introduce differences.",
      "请选择相同构图、宽高比和恒定帧率的两条视频，并填写实际帧率。暂不支持可变帧率和小数帧率。不自动识别帧率，不读取内嵌时间码，不做运动配准。最多采样 720 帧，长片会跳帧，可能漏掉短暂变化。最多列出五个大于零、间距至少四分之一秒的局部峰值。浏览器定位并非逐帧解码保证；缩放、压缩和色彩转换都可能带来或掩盖差异。"],
    privacy:[
      "Nothing is uploaded or saved automatically. Audio is muted and excluded. Use a browser-supported format such as H.264 MP4. A report contains timings, dimensions and scores, never filenames or video data. Reset removes both clips from this session.",
      "不上传、不自动保存。视频静音，不比较声音。请使用浏览器可解码的格式，如 H.264 MP4。报告包含时间、分辨率和差异分数，不含文件名或视频。重置即可移除两版素材。"]
  };
  const t = key => words[key][Number(zh)];
  const num = n => String(n).padStart(3, "0");
  const fmt = x => x === 0 ? "0.000%" : x < .001 ? "<0.001%" : x.toFixed(3) + "%";
  const clamp = (v,lo,hi) => Math.max(lo,Math.min(hi,v));
  const frameName = n => "F" + num(n);
  const demo = window.SHOTFOIL_PAIR;
  $("poster").src = "data:image/webp;base64," + demo.poster;
  const state = {
    files:[null,null], urls:[], meta:[], mode:"idle", busy:null, seek:null, playID:0, playing:false,
    frame:0, range:null, report:null, error:"", status:"", delta:false, isDemo:false
  };
  function locale() {
    document.documentElement.lang = zh ? "zh-CN" : "en";
    $("language").textContent = zh ? "EN" : "中文";
    document.querySelectorAll("[data-i]").forEach(node => node.textContent = t(node.dataset.i));
    document.querySelectorAll("[data-label]").forEach(node => {
      node.title = t(node.dataset.label);
      node.setAttribute("aria-label",node.title);
    });
  }
  function setMode(mode) {
    state.mode = mode;
    document.body.dataset.state = mode;
    const busy = mode === "scanning" || mode === "loading";
    const ready = !!state.range;
    const complete = !!state.report && mode === "finished";
    $("welcome").hidden = !!state.meta.length;
    $("demo").disabled = busy;
    $("sampleAgain").hidden = busy || !state.meta.length || state.isDemo;
    $("reset").hidden = !state.files.some(Boolean) && mode === "idle";
    $("busyLayer").hidden = !busy;
    $("cancel").hidden = $("cancel").disabled = !busy;
    $("scan").hidden = busy;
    $("scan").disabled = busy || !state.files.every(Boolean) || (mode==="error" && !ready);
    $("swap").disabled = busy || !state.files.every(Boolean);
    $("transport").hidden = !ready || busy;
    $("results").hidden = !complete;
    $("report").disabled = !complete;
    $("sides").hidden = !ready || busy || state.delta;
    $("gain").hidden = $("diffFrame").hidden = !ready || busy || !state.delta;
    $("delta").setAttribute("aria-pressed",String(state.delta));
    $("freeze").hidden = mode !== "scanning";
    for (const id of ["fps","offset","fileA","fileB","pair"]) $(id).disabled = busy;
    for (const [i,letter] of ["A","B"].entries()) {
      const file = state.files[i], meta = state.meta[i];
      const label = $("name" + letter);
      label.textContent = label.title = file ? file.name : t(i ? "after" : "before");
      $("meta"+letter).textContent = meta ?
        meta.width+" × "+meta.height+"  ·  "+meta.duration.toFixed(3)+" s" : "";
    }
    $("alert").hidden = !state.error;
    $("alert").textContent = state.error;
    $("status").textContent = message();
    if (complete) renderReport();
    else {
      $("headline").textContent=t("title");
      $("peaks").replaceChildren();
      $("tooltip").hidden=true;
    }
    showPosition(state.frame);
  }

  function message() {
    const r = state.range;
    if (state.mode === "loading") return en("Reading both videos…","读取两版视频…");
    if (state.mode === "scanning") return en("Scanning the overlap…","正在分析重叠区域…");
    if (state.status === "cancelled") return en("Cancelled. No partial report saved.","已取消，未保存未完成的报告。");
    if (!r) return state.error ? "" : state.files.some(Boolean) ?
      en("Choose the other version to continue.","请选择另一版视频。") :
      en("Try the demo or drop two videos. Nothing leaves this tab.","可先看示例或拖入两条视频，全程在本地完成。");
    const overlap = r.partial ? en("Overlap only: ","仅重叠区域：") : "";
    const span = frameName(r.start)+"–"+frameName(r.end);
    const detail = r.stride === 1 ? en("Every frame at ","逐帧采样 · ") + r.fps + " fps" :
      en("Every ","每隔 ") + r.stride + en(" frames. Short changes may be missed."," 帧采样，短暂变化可能漏检。");
    return overlap + "A " + span + " · " + detail;
  }

  function fail(e) {
    if (e?.name === "AbortError") return;
    state.error = e?.message || en("Could not compare these videos.","无法对比这些视频。");
    state.status = "";
    state.report = null;
    setMode("error");
  }
  const aborted = () => new DOMException("Cancelled","AbortError");
  function ensure(signal) {
    if (signal.aborted) throw aborted();
  }
  function issue(file) {
    return new Error(file + en(": cannot decode this video. Try an H.264 MP4 or another supported file.",
      "：无法解码，请改用 H.264 MP4 或浏览器支持的其他文件。"));
  }

  // Events, not a fixed delay, drive sampling. Abort listeners prevent an old
  // load or seek from writing into a newly selected pair.
  function waitFor(video, test, signal, timeout=12000) {
    return new Promise((resolve,reject) => {
      const events = ["loadedmetadata","loadeddata","seeked","canplay","timeupdate","error"];
      const timer = setTimeout(() => done(new Error(en(
        "Decoder timed out. Try a shorter, locally playable H.264 MP4.",
        "解码超时。请尝试更短、可在本机播放的 H.264 MP4。"))), timeout);
      function done(error) {
        clearTimeout(timer);
        events.forEach(name=>video.removeEventListener(name,check));
        signal.removeEventListener("abort",check);
        if (error) reject(error); else resolve();
      }
      function check() {
        if (signal.aborted) done(aborted());
        else if (video.error) done(issue(video.id.slice(-1)));
        else if (test()) done();
      }
      signal.addEventListener("abort",check,{once:true});
      events.forEach(name=>video.addEventListener(name,check));
      check();
    });
  }

  function computeRange() {
    const [a,b] = state.meta;
    const fps = Number($("fps").value), offset = $("offset").valueAsNumber;
    if (!Number.isInteger(offset) || !$("offset").checkValidity())
      throw new Error(en("Enter a whole-number B offset in frames.","B 偏移量必须是整数帧。"));
    if (Math.abs((a.width/a.height)/(b.width/b.height)-1) > .005)
      throw new Error(en("Aspect ratios differ. Use matching framing; no automatic crop is applied.",
        "两版宽高比不同。请提供相同构图的视频，工具不会自动裁切。"));
    const counts = [a,b].map(m=>Math.round(m.duration*fps));
    const start = Math.max(0,-offset), end = Math.min(counts[0],counts[1]-offset)-1;
    if (start > end) throw new Error(en("No overlapping frames. Reduce the offset or check both clips.",
      "没有重叠帧，请减小偏移量或检查两版视频。"));
    const totalFrames = end-start+1;
    const stride = Math.max(1,Math.ceil((totalFrames-1)/(budget-1)));
    const indices = [];
    for (let f=start;f<=end;f+=stride) indices.push(f);
    if (indices.at(-1)!==end) indices.push(end);
    return {fps,offset,start,end,totalFrames,stride,indices,
      partial: offset!==0 || counts[0]!==counts[1] || Math.abs(a.duration-b.duration)>0.5/fps};
  }

  function stopPlay() {
    ++state.playID;
    videos.forEach(v=>v.pause());
    state.playing = false;
    $("playShape").setAttribute("href","#playIcon");
    $("play").setAttribute("aria-label",t("play"));
    $("play").title = t("play");
  }
  function detach() {
    stopPlay();
    state.busy?.abort();
    state.seek?.abort();
    state.busy = state.seek = null;
    for (const v of videos) {
      v.removeAttribute("src");
      v.load();
    }
    state.urls.forEach(u=>URL.revokeObjectURL(u));
    state.urls = [];
    state.meta = [];
    state.report = state.range = null;
    state.frame = 0;
    state.delta = false;
    state.status = state.error = "";
    $("peaks").replaceChildren();
    for (const id of ["freeze","diffFrame","timeline"]) $(id).width=1;
    $("tooltip").hidden=true;
    $("wipe").value = "50";
    wipe();
  }
  function wipe() {
    $("stage").style.setProperty("--wipe",$("wipe").value+"%");
    $("wipe").setAttribute("aria-valuetext","A "+$("wipe").value+"%, B "+(100-$("wipe").value)+"%");
  }
  async function loadPair(files, runDemo=false) {
    detach();
    state.files = files;
    state.isDemo = runDemo;
    if (!files.every(Boolean)) {setMode("idle");return;}
    const controller = new AbortController();
    const signal = controller.signal;
    state.busy = controller;
    $("progressText").textContent = en("Opening both clips","打开两版视频");
    $("progress").removeAttribute("value");
    setMode("loading");
    try {
      await Promise.all(videos.map(async (v,i) => {
        if (!files[i].size) throw issue(i ? "B" : "A");
        const url = URL.createObjectURL(files[i]);
        state.urls.push(url);
        v.src = url;
        v.load();
        await waitFor(v,()=>v.readyState >= 2,signal,20000);
        if (!Number.isFinite(v.duration) || v.duration<=0 || !v.videoWidth || !v.videoHeight)
          throw issue(i ? "B" : "A");
      }));
      ensure(signal);
      state.meta = videos.map(v => ({
        width:v.videoWidth, height:v.videoHeight, duration:v.duration
      }));
      state.busy = null;
      if (!align()) return;
      if (runDemo) await scan();
    } catch (e) {
      if (signal.aborted) return;
      controller.abort();
      detach();
      fail(e);
    }
  }
  function align() {
    stopPlay();
    state.seek?.abort();
    state.status=state.error="";
    state.range=state.report=null;
    state.delta=false;
    if (!state.meta.length) {setMode("idle");return false;}
    try {
      const range=computeRange();
      state.range=range;
      $("scrub").min=range.start;
      $("scrub").max=range.end;
      state.frame=range.start;
      setMode("ready");
      jump(range.start);
      return true;
    } catch (e) {fail(e);return false;}
  }

  async function seekAt(frame,signal,fraction=.25) {
    ensure(signal);
    const {fps,offset} = state.range;
    await Promise.all(videos.map(async(v,i)=>{
      const target = Math.min(v.duration-1e-6,(frame+(i ? offset:0)+fraction)/fps);
      if (Math.abs(v.currentTime-target)>1e-6) v.currentTime = target;
      await waitFor(v,()=>!v.seeking && v.readyState>=2,signal);
    }));
    ensure(signal);
  }
  async function jump(frame) {
    if (state.busy || !state.range) return;
    stopPlay();
    state.seek?.abort();
    const c = new AbortController();
    state.seek=c;
    const f = clamp(Math.round(frame),state.range.start,state.range.end);
    showPosition(f);
    try {
      await seekAt(f,c.signal);
      if (state.delta) differenceView();
    } catch(e) {
      if (!c.signal.aborted) fail(e);
    } finally {
      if (state.seek===c) state.seek=null;
    }
  }
  function showPosition(frame) {
    state.frame=frame;
    const r=state.range;
    $("currentScore").textContent="";
    if (!r) return;
    $("scrub").value=frame;
    $("scrub").setAttribute("aria-valuetext",frameName(frame));
    $("frameA").textContent=frameName(frame);
    $("frameB").textContent=frameName(frame+r.offset);
    $("time").textContent=(frame/r.fps).toFixed(3)+" s";
    $("prev").disabled=frame===r.start;
    $("next").disabled=frame===r.end;
    $("play").disabled=r.totalFrames<2;
    if (!state.report) return;
    const sample=state.report.samples.find(s=>s.frame===frame);
    $("currentScore").textContent=sample?fmt(sample.score):en("Not sampled","未采样");
    for (const button of $("peaks").children)
      button.setAttribute("aria-current",String(Number(button.dataset.frame)===frame));
    drawTimeline();
  }

  async function playback() {
    if (!state.range || state.busy) return;
    if (state.playing) {jump(state.frame);return;}
    state.seek?.abort();
    if (state.delta) {state.delta=false;setMode(state.mode);}
    const r=state.range, [a,b]=videos;
    const first=state.frame===r.end ? r.start:state.frame;
    const id=++state.playID;
    state.playing=true;
    $("playShape").setAttribute("href","#pauseIcon");
    $("play").setAttribute("aria-label",t("pause"));
    $("play").title=t("pause");
    const c=new AbortController();
    state.seek=c;
    try {
      await seekAt(first,c.signal);
      if (id!==state.playID) return;
      await Promise.all(videos.map(v=>v.play()));
      const tick=()=>{
        if (id!==state.playID) return;
        const frame=Math.floor(a.currentTime*r.fps+.0001);
        if (a.ended || b.ended || frame>r.end) {jump(r.end);return;}
        const target=a.currentTime+r.offset/r.fps;
        if (!b.seeking && Math.abs(target-b.currentTime)>.8/r.fps)
          b.currentTime=clamp(target,0,b.duration-1e-6);
        if (frame!==state.frame) showPosition(clamp(frame,r.start,r.end));
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    } catch(e) {
      if (id===state.playID) {
        stopPlay();
        fail(new Error(en("Playback blocked. Use frame stepping or try a different codec.",
          "无法播放。请尝试逐帧查看或改用其他编码。")));
      }
    }
  }

  function makeGrid(longEdge) {
    const {width,height}=state.meta[0];
    const scale = longEdge / Math.max(width,height);
    const w=Math.max(1,Math.round(width*scale)),h=Math.max(1,Math.round(height*scale));
    const canvas=document.createElement("canvas");
    canvas.width=w;canvas.height=h;
    const context=canvas.getContext("2d",{willReadFrequently:true,alpha:false});
    if (!context) throw new Error(en("This browser has no 2D canvas.","浏览器无法使用二维画布。"));
    function read(video) {
      context.drawImage(video,0,0,w,h);
      return context.getImageData(0,0,w,h);
    }
    return {width:w,height:h,read};
  }
  function differenceView() {
    const grid=makeGrid(Math.min(960,Math.max(state.meta[0].width,state.meta[0].height)));
    const a=grid.read(videos[0]), b=grid.read(videos[1]).data;
    for (let i=0;i<a.data.length;i+=4)
      for (let j=i;j<i+3;j++) a.data[j]=4*Math.abs(a.data[j]-b[j]);
    const canvas=$("diffFrame");
    canvas.width=grid.width;canvas.height=grid.height;
    canvas.getContext("2d").putImageData(a,0,0);
  }
  function score(grid,frames) {
    const a=grid.read(frames[0]).data,b=grid.read(frames[1]).data;
    let sum=0;
    for(let i=0;i<a.length;i+=4) {
      sum+=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);
    }
    return 100*sum/(grid.width*grid.height*3*255);
  }
  // A seeked event can precede actual presentation by one compositing tick.
  // Read the frame whose timestamp we checked, not the live video again.
  async function measure(grid,frame,signal,timestamps) {
    const {fps,offset}=state.range;
    const reads=[];
    for (let attempt=0;attempt<3;attempt++) {
      await seekAt(frame,signal,[.25,.5,.375][attempt]);
      if (timestamps) {
        for (let retry=0;retry<5;retry++) {
          ensure(signal);
          const pair=[];
          try {
            for (const v of videos) pair.push(new VideoFrame(v));
            if (pair.every((f,i)=>Math.abs(f.timestamp*fps/1e6-frame-(i?offset:0))<.12))
              return score(grid,pair);
          } finally {
            pair.forEach(f=>f.close());
          }
          await new Promise(resolve=>setTimeout(resolve,8));
        }
      } else {
        // Browsers without VideoFrame cannot expose decoded timestamps.
        // Seek twice inside the frame, and break ties with a third read.
        await new Promise(resolve=>setTimeout(resolve,24));
        ensure(signal);
        const value=score(grid,videos);
        if (reads.includes(value)) return value;
        reads.push(value);
      }
    }
    throw new Error(en(
      "Cannot confirm the decoded frame at A "+frameName(frame)+". Check the selected fps and use matching constant-rate clips.",
      "无法确认 A "+frameName(frame)+" 的解码帧。请检查帧率，使用两条相同恒定帧率的视频。"));
  }
  function maxima(samples,fps) {
    const candidates=samples.filter((s,i)=>s.score>0 &&
      (!i || s.score>=samples[i-1].score) &&
      (i===samples.length-1 || s.score>=samples[i+1].score));
    candidates.sort((a,b)=>b.score-a.score || a.frame-b.frame);
    const selected=[];
    for (const item of candidates) {
      if (selected.every(p=>Math.abs(p.frame-item.frame)>=fps/4)) selected.push(item);
      if (selected.length===5) break;
    }
    return selected;
  }
  function snapshot() {
    const element=$("freeze"),src=videos[0];
    const scale=Math.min(1,900/Math.max(src.videoWidth,src.videoHeight));
    element.width=Math.max(1,Math.round(src.videoWidth*scale));
    element.height=Math.max(1,Math.round(src.videoHeight*scale));
    element.getContext("2d").drawImage(src,0,0,element.width,element.height);
  }
  async function scan() {
    if (state.busy) return;
    if (!state.meta.length) {await loadPair(state.files);if(!state.meta.length)return;}
    if (!state.range && !align()) return;
    stopPlay();
    state.seek?.abort();
    state.report=null;state.delta=false;
    state.error=state.status="";
    const c=new AbortController();
    state.busy=c;
    const r=state.range, previous=state.frame;
    const samples=[];
    try {
      snapshot();
      $("progress").max=r.indices.length;
      $("progress").value=0;
      $("progressText").textContent="0 / "+r.indices.length;
      setMode("scanning");
      const grid=makeGrid(160);
      const timestamps=typeof VideoFrame==="function";
      for (const frame of r.indices) {
        const value=await measure(grid,frame,c.signal,timestamps);
        ensure(c.signal);
        samples.push({frame,bFrame:frame+r.offset,score:value});
        $("progress").value=samples.length;
        $("progressText").textContent=samples.length+" / "+r.indices.length;
        if (samples.length%8===0) await new Promise(resolve=>setTimeout(resolve,0));
        ensure(c.signal);
      }
      const peaks=maxima(samples,r.fps);
      const focus=peaks[0]?.frame ?? r.start;
      await seekAt(focus,c.signal);
      ensure(c.signal);
      state.report={schema:1,files:state.meta.map(({width,height,duration},i)=>({slot:i?"B":"A",width,height,duration})),fps:r.fps,offset:r.offset,
        start:r.start,end:r.end,totalFrames:r.totalFrames,stride:r.stride,sampleCount:samples.length,
        metric:{name:"mean absolute RGB channel difference (%)",width:grid.width,height:grid.height,
          formula:"100 * sum(abs(A-B)) / (255 * width * height * 3)",seekFraction:.25,validation:timestamps?"decoded timestamps":"repeated seeks"},
        interpretation:"Constant-rate common timeline; frame numbers are zero-based. Browser seeks and decoded colors are approximate. Pixel change is not defect detection.",
        samples,peaks};
      state.frame=focus;
      state.busy=null;
      setMode("finished");
    } catch(e) {
      if (c.signal.aborted) return;
      c.abort();
      state.busy=null;
      state.frame=previous;
      fail(e);
      if (state.range) jump(previous);
    }
  }
  function cancel() {
    if (!state.busy) return;
    state.busy.abort();
    state.busy=null;
    if (!state.meta.length) detach();
    state.status="cancelled";
    state.report=null;
    setMode(state.range?"ready":"idle");
    if (state.range) jump(state.frame);
  }

  function renderReport() {
    const report=state.report;
    const changes=report.samples.filter(s=>s.score>0);
    const n=changes.length;
    const span=n && n===changes.at(-1).frame-changes[0].frame+1 ?
      " · "+frameName(changes[0].frame)+(n>1?"–"+frameName(changes.at(-1).frame):"") : "";
    $("headline").textContent=(n ?
      en(n+(n===1?" sample differs":" samples differ"),n+" 个采样点有差异") :
      en("No differences in this sample","本次采样未见差异"))+span;
    $("summary").textContent=report.sampleCount + " / " + report.totalFrames + en(" frames"," 帧");
    $("rangeStart").textContent=frameName(report.start);
    $("rangeEnd").textContent=frameName(report.end);
    $("peaks").replaceChildren();
    if (!report.peaks.length) {
      const empty=document.createElement("p");
      empty.textContent=en("No differences at the sampled times and resolution.","在已采样时间点和分辨率下未见差异。");
      $("peaks").append(empty);
    }
    for (const peak of report.peaks) {
      const button=document.createElement("button");
      button.dataset.frame=peak.frame;
      const frame=document.createElement("span"),time=document.createElement("span"),percent=document.createElement("b");
      frame.textContent=frameName(peak.frame);
      time.textContent=(peak.frame/report.fps).toFixed(3)+" s";
      percent.textContent=fmt(peak.score);
      button.append(frame,time,percent);
      button.onclick=()=>jump(peak.frame);
      $("peaks").append(button);
    }
  }
  function drawTimeline() {
    if (!state.report || $("results").hidden) return;
    const {samples,start,end,peaks}=state.report;
    const canvas=$("timeline"), context=canvas.getContext("2d");
    const ratio=Math.min(2,window.devicePixelRatio||1),width=canvas.clientWidth,height=canvas.clientHeight;
    if (!width || !height) return;
    const w=Math.round(width*ratio), h=Math.round(height*ratio);
    if (canvas.width!==w || canvas.height!==h) {canvas.width=w;canvas.height=h;}
    context.setTransform(ratio,0,0,ratio,0,0);
    context.clearRect(0,0,width,height);
    const max=peaks[0]?.score || 1, floor=height-6;
    const x=frame=>6+(width-12)*(frame-start)/Math.max(1,end-start);
    const y=s=>floor-(floor-14)*s/max;
    context.lineWidth=1;
    context.strokeStyle="#363f41";
    for(let i=0;i<4;i++) {
      const level=Math.round(floor-(floor-14)*i/3)+.5;
      context.beginPath();context.moveTo(0,level);context.lineTo(width,level);context.stroke();
    }
    const fill=context.createLinearGradient(0,0,0,height);
    fill.addColorStop(0,"#8cddd382");fill.addColorStop(1,"#8cddd304");
    context.beginPath();context.moveTo(x(start),floor);
    for(const point of samples) context.lineTo(x(point.frame),y(point.score));
    context.lineTo(x(end),floor);context.closePath();context.fillStyle=fill;context.fill();
    context.beginPath();
    for (const point of samples) context.lineTo(x(point.frame),y(point.score));
    context.strokeStyle="#8cddd3";context.lineWidth=1.8;context.stroke();
    context.strokeStyle="#f6bc72";context.lineWidth=1.5;
    context.beginPath();context.moveTo(x(state.frame),0);context.lineTo(x(state.frame),height);context.stroke();
    for(const point of peaks) {
      context.fillStyle = state.frame===point.frame?"#f6bc72":"#8cddd3";
      context.beginPath();context.arc(x(point.frame),y(point.score),4,0,Math.PI*2);context.fill();
    }
    canvas.setAttribute("aria-valuemin",start);
    canvas.setAttribute("aria-valuemax",end);
    canvas.setAttribute("aria-valuenow",state.frame);
    canvas.setAttribute("aria-valuetext",frameName(state.frame));
  }
  function indexAt(event) {
    const box=$("timeline").getBoundingClientRect();
    const p=clamp((event.clientX-box.left-6)/Math.max(1,box.width-12),0,1);
    const {samples,start,end}=state.report;
    const frame=start+p*(end-start);
    return samples.reduce((a,b)=>Math.abs(a.frame-frame)<=Math.abs(b.frame-frame)?a:b);
  }
  $("timeline").onpointermove=event=>{
    if (!state.report) return;
    const sample=indexAt(event);
    const tip=$("tooltip");
    tip.hidden=false;
    tip.textContent=frameName(sample.frame)+" · "+fmt(sample.score);
    tip.style.left=clamp(event.clientX-$("timeline").getBoundingClientRect().left,74,$("timeline").clientWidth-74)+"px";
  };
  $("timeline").onpointerleave=()=>{$("tooltip").hidden=true;};
  $("timeline").onclick=e=>{if(state.report)jump(indexAt(e).frame);};
  $("timeline").onkeydown=e=>{
    if (!state.report || !["ArrowLeft","ArrowRight","Home","End"].includes(e.key)) return;
    e.preventDefault();
    const samples=state.report.samples;
    const target=e.key==="Home"?samples[0]:e.key==="End"?samples.at(-1):
      e.key==="ArrowLeft"?samples.findLast(s=>s.frame<state.frame):samples.find(s=>s.frame>state.frame);
    if(target)jump(target.frame);
  };
  function download() {
    if(!state.report)return;
    const data=JSON.stringify(state.report,null,2)+"\n";
    const anchor=document.createElement("a");
    anchor.href=URL.createObjectURL(new Blob([data],{type:"application/json"}));
    anchor.download="framepeak-report.json";
    document.body.append(anchor);anchor.click();anchor.remove();
    setTimeout(()=>URL.revokeObjectURL(anchor.href),5000);
  }

  function example() {
    try {
      const files=["before","after"].map(key=>{
        const binary=atob(demo[key]),bytes=new Uint8Array(binary.length);
        for(let i=0;i<bytes.length;i++) bytes[i]=binary.charCodeAt(i);
        return new File([bytes],key+".mp4",{type:"video/mp4"});
      });
      $("fps").value="24";$("offset").value="0";
      loadPair(files,true);
    } catch (e) {fail(e);}
  }
  function changeFiles(list,slot=null) {
    if (state.busy) return;
    const files=Array.from(list);
    if (!files.length) return;
    if (files.length===2 && slot===null) {loadPair(files);return;}
    if (files.length===1 && slot!==null) {
      const next=state.files.slice();next[slot]=files[0];loadPair(next);return;
    }
    $("alert").hidden=false;
    $("alert").textContent=en("Choose two files together, or one in each labeled slot.",
      "请同时选择两条视频，或分别放进 A 和 B。");
  }
  for (const [id,index] of [["fileA",0],["fileB",1],["pair",null]])
    $(id).onchange=e=>{changeFiles(e.target.files,index);e.target.value="";};
  window.addEventListener("dragover",e=>{e.preventDefault();if(!state.busy)$("files").classList.add("active");});
  window.addEventListener("dragleave",e=>{if(!e.relatedTarget)$("files").classList.remove("active");});
  window.addEventListener("drop",e=>{
    e.preventDefault();$("files").classList.remove("active");
    const slot=e.target.closest(".file");
    const position=slot && e.dataTransfer.files.length===1 ? Number(slot.querySelector("input").id==="fileB"):null;
    changeFiles(e.dataTransfer.files,position);
  });
  $("demo").onclick=$("sampleAgain").onclick=example;
  $("reset").onclick=()=>{
    detach();
    state.files=[null,null];state.isDemo=false;
    $("fps").value="24";$("offset").value="0";setMode("idle");
  };
  $("swap").onclick=()=>{ $("offset").value=String(-(Number($("offset").value)||0));loadPair([...state.files].reverse()); };
  $("fps").onchange=$("offset").oninput=align;
  $("scan").onclick=scan;
  $("cancel").onclick=cancel;
  $("play").onclick=playback;
  $("wipe").oninput=wipe;
  $("scrub").oninput=()=>jump(Number($("scrub").value));
  $("prev").onclick=()=>jump(state.frame-1);
  $("next").onclick=()=>jump(state.frame+1);
  $("delta").onclick=()=>{
    state.delta=!state.delta;
    setMode(state.mode);
    jump(state.frame);
  };
  $("report").onclick=download;
  $("language").onclick=()=>{
    stopPlay();
    zh=!zh;locale();setMode(state.mode);
  };
  window.addEventListener("resize",drawTimeline);
  window.addEventListener("keydown",e=>{
    if (e.defaultPrevented || e.altKey || e.metaKey || e.ctrlKey) return;
    if (e.key==="Escape" && state.busy) {cancel();return;}
    if (state.busy || !state.range || e.target.matches("input, select, textarea, summary, #timeline")) return;
    if (e.key==="ArrowLeft" || e.key==="ArrowRight") {
      e.preventDefault();jump(state.frame + (e.key==="ArrowLeft"?-1:1));
    } else if (e.code==="Space" && !e.target.closest("button")) {
      e.preventDefault();playback();
    }
  });
  document.addEventListener("visibilitychange",()=>{if (document.hidden && state.playing) jump(state.frame);});
  window.addEventListener("pagehide",e=>{if(!e.persisted)detach();});
  locale();
  setMode("idle");
})();
