/* Shotfoil is a static, offline viewer. It never executes a command. */
"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const el = (tag, text, css) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (css) node.className = css;
    return node;
  };
  const svg = name => document.createElementNS("http://www.w3.org/2000/svg", name);
  const icon = name => {
    const node = svg("svg"), shape = svg("use");
    node.setAttribute("class","ico");
    node.setAttribute("aria-hidden","true");
    shape.setAttribute("href","#shape-" + name);
    node.append(shape);
    return node;
  };
  const label = (button, text) => {
    button.title = text;
    button.setAttribute("aria-label", text);
  };
  const button = (title, click, css, symbol) => {
    const btn = el("button", title, css);
    if (symbol) btn.prepend(icon(symbol));
    btn.type = "button";
    btn.onclick = click;
    return btn;
  };
  const storage = {
    get(key, fallback) {
      try { return JSON.parse(localStorage.getItem("shotfoil." + key)) ?? fallback; }
      catch { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem("shotfoil." + key, JSON.stringify(value)); }
      catch { /* Private windows may block storage. Session controls still work. */ }
    }
  };
  const words = {
    reversed:["Reverse source order","倒序取材"], sourceFrames:["Source in","源帧起点"],
    compareCopy:["Both takes use frame 36. Drag the divider to see how a smaller moon reveals the far ring.","两版取自第 36 帧。拖动分界线，观察缩小月球后显露的远侧星环。"],
    compare:["Compare","对比"], exit:["Exit compare","退出对比"], wipe:["Drag to compare the two stills","拖动滑块对比两张静帧"],
    editCut:["Edit timing","编辑节奏"], editTitle:["Three-beat edit","三段式剪辑"], download:["Download plan.json","下载 plan.json"],
    dissolve:["Dip to black","淡入淡出"], cut:["Cut","硬切"], beat:["Beat","段落"], caption:["Caption","字幕"],
    tr:["Transition","转场"], boundary:["Cut point","切点"], unit:["frames","帧"], bad:["Use up to 80 plain characters. Avoid brackets, control codes and backslashes.","最多 80 个纯文本字符，避免尖括号、花括号、控制字符和反斜杠。"],
    savePlan:["Save your latest download as plan.json next to rushes.py. Run the command there. Use a new --out folder each time.","把最新下载的文件命名为 plan.json，放在 rushes.py 旁边。在该目录运行命令，每次换一个新的 --out 目录。"],
    demoCut:["Open edit-01/cut.mp4 to see your cut.","打开 edit-01/cut.mp4 查看成片。"],
    planCut:["Edit files only. For video, supply a matching 24 fps clip with --plate.","只导出剪辑文件。要生成视频，请用 --plate 指定时长和画幅匹配的 24 fps 素材。"],
    first:["Establish","开场"], middle:["Turn","转折"], last:["Resolve","收束"],
    desk: ["Style desk", "镜头风格台"], sheet: ["Contact sheet", "风格选片"],
    add: ["Add a local library","导入本地风格库"], strip: ["Frame strip","时间切片"],
    brief: ["Make a brief","制作导演单"], commands: ["Commands","运行命令"],
    recipe: ["Open local recipe ↗","查看本地配方 ↗"], empty: ["No matches in this selection.","当前条件没有匹配的风格。"],
    reset: ["Clear filters","重置筛选"], more: ["Load more","加载更多"],
    local: ["Local workspace","本地工作区"], keys: ["← → Browse · / Search · B Bookmark", "← → 切换 · / 搜索 · B 收藏"],
    original: ["Original study","原创样片"], styles: ["local styles","个本地风格"], style: ["Style","风格"],
    play: ["Play film","播放样片"], noMedia: ["No local media. Use the recipe or CLI.","本地素材缺失，请查看配方或使用命令行。"],
    noVideo: ["Film unavailable. Showing the local still.","影片无法播放，已切换到本地静帧。"],
    still: ["Still","静帧"], film: ["Film","短片"], noStill: ["No still","无静帧"],
    save: ["Bookmark this look","收藏此风格"], unsave: ["Remove bookmark","取消收藏"], pinned: ["Saved","已收藏"],
    next: ["Next style","下一个风格"], prev: ["Previous style","上一个风格"],
    search: ["Search #, subject, or tag","搜索编号、主体、标签"], filters: ["Filters","筛选"],
    apply: ["Apply filters","应用筛选"], any: ["Any","不限"], videos: ["Has a film","含预览短片"],
    code: ["Has C++ source","含 C++ 源码"], second: ["Has a second take","含第二版"],
    availability: ["Available locally","本地素材"], camera: ["Camera","机位"], movement: ["Motion","运动"],
    family: ["Family","类别"], scale: ["Scale","尺度"], light: ["Lighting","光线"], mood: ["Mood","情绪"],
    colour: ["Colour","色调"], look: ["Look","画面"], close: ["Close","关闭"],
    copy: ["Copy","复制"], copied: ["Copied","已复制"], manual: ["Select and copy the text below.","请选中并复制下方文本。"],
    guide: ["Local library","本地风格库"], setup: ["Run these commands in the Shotfoil project folder. The explorer only reads local files.","在 Shotfoil 项目目录运行命令。浏览器只读取本地文件。"],
    install: ["Install the library (requires internet)","下载风格库（需联网）"], existing: ["Or index an existing checkout. Replace the example path.","或使用已有仓库，替换为实际路径。"],
    open: ["Open your indexed library","打开索引后的风格库"], shortcut: ["Use the Shotfoil logo to return to the original study.","点击 Shotfoil 标志返回原创样片。"],
    inspect: ["Inspect style","查看风格"], extract: ["Extract editable source","提取可编辑代码"],
    plan: ["Draft a shot plan","生成镜头计划"], render: ["Render a film","渲染短片"],
    trust: ["Review the extracted C++ first. The render command compiles and runs code from the selected checkout.","请先检查提取的 C++。渲染命令将编译并执行所选仓库中的代码。"],
    missing: ["No C++ source was indexed for this look.","该风格没有可用的本地 C++ 源文件。"],
    direction: ["What happens in your shot?","你的镜头里发生了什么？"], story: ["A night train passes. One window stays lit.","夜车驶过，只有一扇窗还亮着。"],
    aspect: ["Frame","画幅"], seconds: ["Duration","时长"], preview: ["Director’s brief","导演单"],
    copyBrief: ["Copy brief","复制导演单"], storyDefault: ["Describe a new scene here.","在这里填写你的新场景。"],
    sample: ["Amber and ice-blue particle rings slip past a dark planet. Their light breaks into ripples across the sea.","琥珀色与冰蓝色粒子环绕过暗星，在海面上碎成一片波光。"],
    demo: ["Tidal Orrery","潮汐星仪"], selected: ["Selected","已选择"], position: ["Seek to","跳至"],
    transfer: ["Adaptation","改编方向"], risk: ["Review","检查点"], credit: ["Library · petergpt & contributors","风格库 · petergpt 及贡献者"],
  };
  const terms = {
    Drift:"漂移", Celestial:"天体", Architecture:"建筑", Atmosphere:"氛围", Cinematography:"摄影", Graphics:"图形", Materials:"材质", Nature:"自然", Optics:"光学", Painting:"绘画", Paper:"纸艺", Print:"印刷", Puppetry:"木偶", Science:"科学", Sculpture:"雕塑", Surrealism:"超现实", Textile:"纺织",
    Awe:"震撼", Dreamlike:"梦幻", Eerie:"诡异", Elegant:"优雅", Kinetic:"动感", Mischievous:"顽皮", Playful:"俏皮", Quiet:"静谧", Tender:"温柔", Tense:"紧张",
    Cosmic:"宇宙", Intimate:"近景", Landscape:"风景", Macro:"微距", Microscopic:"微观", Monumental:"宏大", Room:"室内", Street:"街道",
    "Change focus":"移焦", "Fly through":"穿越", Follow:"跟随", Handheld:"手持", Locked:"固定", Orbit:"环绕", Overhead:"俯拍", Pan:"横摇", "Pull back":"拉远", "Push in":"推进", Tilt:"纵摇", Track:"跟拍",
    Assembly:"组装", Balance:"平衡", Collision:"碰撞", Flight:"飞行", Flow:"流动", Gesture:"姿态", Growth:"生长", Impact:"冲击", Pursuit:"追逐", Release:"释放", Reveal:"显现", Rupture:"破裂", Transformation:"变形", Turn:"转身", Unfold:"展开",
    Backlit:"逆光", Chiaroscuro:"明暗对照", Daylight:"日光", Emissive:"自发光", "False colour":"伪彩色", Firelight:"火光", Night:"夜景", Overcast:"阴天", Reflected:"反射光", Studio:"棚拍", Sunset:"日落", Transmitted:"透射光", Underwater:"水下",
    Blue:"蓝色", Gold:"金色", Green:"绿色", Neutral:"中性", Orange:"橙色", Pink:"粉色", Red:"红色", Teal:"青色", Violet:"紫色",
    rain:"雨", whale:"鲸", water:"水", particles:"粒子", ocean:"海洋", stars:"星星", glass:"玻璃", train:"火车", city:"城市", snow:"雪", fire:"火", smoke:"烟", sky:"天空", light:"光", moon:"月亮", code:"代码", digital:"数字", night:"夜"
  };
  let zh = storage.get("zh", navigator.language.startsWith("zh")) === true;
  const t = key => words[key][Number(zh)];
  const term = value => zh && Object.hasOwn(terms, value) ? terms[value] : value;
  const fields = ["camera","movement","light","mood","scale","family"];
  const demo = {number:"demo", id:"demo", name:"Tidal Orrery", preview:"orrery.mp4", still:"orrery.webp",
    family:"Celestial", movement:"Orbit", mood:"Awe", scale:"Monumental", camera:"Drift", light:"Emissive",
    palette:["#091220","#1e495e","#8bc4df","#d48b4d","#ffe2af"], source:true};
  const title = row => row === demo ? t("demo") : row.name;
  const rows = JSON.parse($("catalog").textContent);
  const all = [demo, ...rows];
  const byNumber = new Map(all.map(row => [String(row.number), row]));
  const byId = new Map(rows.map(row => [row.id, row]));
  const pins = storage.get("pinned", []);
  const saved = new Set(Array.isArray(pins) ? pins.filter(id => byNumber.has(String(id))) : []);
  let current = byNumber.get(location.hash.slice(1)) || demo;
  let selection = [], filters = {}, onlySaved = false, limit = 50;
  let timer, story = "", aspect = "16:9", duration = "6";
  let reference = null, wipePosition = 50;
  const edits = new Map();
  const tidy = value => String(value).normalize("NFKC").toLocaleLowerCase().trim();
  const index = new Map(rows.map(row => {
    const text = [row.name,row.id,row.look,row.colour,...row.tags,...row.subjects,...fields.map(f => row[f])];
    const aliases = text.flatMap(s => [s,...s.split(/\s+/)]).map(s => Object.hasOwn(terms,s) ? terms[s] : "");
    return [row,tidy([...text,...aliases,aliases.join("")].join(" "))];
  }));

  function toast(text) {
    $("toast").textContent = text;
    $("toast").hidden = false;
    clearTimeout(timer);
    timer = setTimeout(() => { $("toast").hidden = true; }, 1800);
  }
  function panel(heading) {
    $("panelTitle").textContent = heading;
    $("content").replaceChildren();
    if (!$("drawer").open) $("drawer").showModal();
    $("drawer").scrollTop = 0;
    return $("content");
  }
  async function copy(value, sender) {
    try {
      await navigator.clipboard.writeText(value);
    } catch {
      const temp = el("textarea");
      temp.value = value;
      temp.readOnly = true;
      ($("drawer").open ? $("content") : document.body).append(temp);
      temp.select();
      let done = false;
      try { done = document.execCommand("copy"); } catch { /* manual fallback */ }
      temp.remove();
      if (!done) {
        const content = panel(t("copy"));
        temp.rows = 7;
        content.append(el("p",t("manual")),temp);
        temp.focus();
        temp.select();
        return;
      }
    }
    if ($("drawer").open && sender) {
      const old = [...sender.childNodes];
      sender.textContent = "✓ " + t("copied");
      sender.disabled = true;
      setTimeout(() => { sender.replaceChildren(...old); sender.disabled = false; },1300);
    } else toast(t("copied") + (value.startsWith("#") ? " · " + value : ""));
  }
  function command(name, line) {
    const group = el("div"), wrap = el("div",null,"cmd");
    const btn = button("",() => copy(line,btn),"","copy");
    label(btn,t("copy") + " · " + name);
    wrap.append(el("code",line),btn);
    group.append(el("strong",name),wrap);
    return group;
  }
  const cli = "python3 rushes.py ";
  function help() {
    panel(t("guide")).append(el("p",t("setup")),command(t("install"),cli+"install"),
      command(t("existing"),cli+"init --source /path/to/cpp-3d-styles"),
      command(t("open"),cli+"browse"),el("p",t("shortcut")));
  }
  function commands() {
    const id = current.number;
    const body = panel(t("commands") + " · " + title(current));
    body.append(el("p",t("setup")),command(t("inspect"),cli+"show "+id),
      command(t("plan"),cli+"plan "+id+' --story "A night train passes. One window stays lit." --seconds '+duration+" --aspect "+aspect));
    if (current.source) {
      body.append(command(t("extract"),cli+"extract "+id+" study-"+id));
      if (current !== demo) body.append(el("p",t("trust"),"warn"));
      body.append(command(t("render"),cli+"render "+id+(current===demo ? "" : " --trust-source")+" --out film.mp4"));
    } else body.append(el("p",t("missing"),"warn"));
  }
  function select(caption, options, selected, callback) {
    const group = el("label",caption), control = el("select");
    for (const [key,value] of options) control.add(new Option(value,key,false,key===selected));
    control.onchange = () => callback(control.value);
    group.append(control);
    return group;
  }
  function brief() {
    const body = panel(t("brief"));
    const input = el("textarea"), details = el("div",null,"split"), output = el("textarea");
    input.placeholder = t("story");
    input.maxLength = 5000;
    input.value = story;
    input.rows = 2;
    const storyLabel = el("label",t("direction"));
    storyLabel.append(input);
    const look = fields.filter(f=>current[f]).map(f=>t(f)+": "+term(current[f])).join(" · ");
    const update = () => {
      const lines = [t("preview")+" · "+(current === demo ? "Shotfoil" : "#"+current.number)+" / "+title(current),
        duration+"s · "+aspect, story.trim() || t("storyDefault"), "", look,
        current === demo ? t("sample") : current.mechanism];
      if (current.transfer) lines.push(t("transfer")+": "+current.transfer);
      if (current.risk) lines.push(t("risk")+": "+current.risk);
      if (current.palette.length) lines.push(current.palette.join(" "));
      lines.push(zh ? "保留光影与运动逻辑，围绕新主体重构场景。先看动态预览，再交付可编辑代码与成片。" :
        "Keep the light and motion, rebuild the scene around the new subject. Review a motion test before delivering the film and editable code.");
      output.value = lines.join("\n");
    };
    input.oninput = () => { story = input.value; update(); };
    details.append(select(t("aspect"),["16:9","9:16","1:1","4:5","2.39:1"].map(s=>[s,s]),aspect,v=>{aspect=v;update();}),
      select(t("seconds"),["6","10","12","15","20","30"].map(s=>[s,s+"s"]),duration,v=>{duration=v;update();}));
    const preview = el("label",t("preview"));
    output.rows = 8;
    output.readOnly = true;
    preview.append(output);
    const copyBtn = button(t("copyBrief"),()=>copy(output.value,copyBtn),"primary","copy");
    update();
    body.append(storyLabel,details,preview,copyBtn);
    input.focus();
  }
  function editCut() {
    const body=panel(t("editTitle"));
    const row=current;
    const savedEdit=edits.get(row.number);
    const data=savedEdit || {seconds:Number(duration),aspect,
      marks:[Math.round(Number(duration)*24*.22),Math.round(Number(duration)*24*.69)],
      overlays:["","",""],transitions:["cut","cut","cut"]};
    edits.set(row.number,data);
    const meta=el("div",null,"split");
    const sizes=[...Array(118)].map((_,i)=>[String(i+3),(i+3)+"s"]);
    const secondsField=select(t("seconds"),sizes,String(data.seconds),value=>{
      const newSeconds=Number(value);
      data.marks=data.marks.map(mark=>Math.round(mark*newSeconds/data.seconds));
      data.seconds=newSeconds;
      data.marks[0]=Math.min(newSeconds*24-16,Math.max(8,data.marks[0]));
      data.marks[1]=Math.min(newSeconds*24-8,Math.max(data.marks[0]+8,data.marks[1]));
      draw();
    });
    const aspectField=select(t("aspect"),["16:9","9:16","4:5","1:1","2.39:1"].map(s=>[s,s]),data.aspect,value=>{
      data.aspect=value;
      draw();
    });
    secondsField.lastElementChild.id="cutSeconds";
    aspectField.lastElementChild.id="cutAspect";
    meta.append(secondsField,aspectField);
    const strip=el("div",null,"beatStrip"), boundaries=el("div",null,"split"),
      labels=[t("first"),t("middle"),t("last")], ranges=[], hints=[], text=[], durations=[];
    const details=el("div",null,"beatDetails");
    const order=el("label",null,"sourceOrder"), reverse=el("input"), sourceStarts=el("span");
    reverse.type="checkbox";
    reverse.id="reverseSource";
    reverse.checked=!!data.reverse;
    reverse.onchange=()=>{ data.reverse=reverse.checked; draw(); };
    order.append(reverse,document.createTextNode(t("reversed")),sourceStarts);
    const sourceIn=(edges,i)=> data.reverse ? data.seconds*24-edges[i+1] : edges[i];
    const notice=el("div",null,"cutNote");
    const submit=button(t("download"),download,"primary");
    submit.id="exportCut";
    for (let i=0; i<3; i++) {
      const track=el("span");
      strip.append(track);
      const line=el("div",null,"beatRow");
      const measurement=el("span"), name=el("strong",labels[i]);
      const heading=el("div");
      heading.append(name,measurement);
      durations.push(measurement);
      const input=el("input");
      input.id="caption"+i;
      input.type="text";
      input.placeholder=t("caption")+" "+(i+1);
      input.value=data.overlays[i];
      label(input,input.placeholder);
      input.maxLength=80;
      input.oninput=()=>{data.overlays[i]=input.value;draw();};
      const transition=select("",[["cut",t("cut")],["dip",t("dissolve")]],data.transitions[i],value=>{
        data.transitions[i]=value;
      }).lastElementChild;
      transition.id="transition"+i;
      transition.disabled=i===0;
      label(transition,t("tr")+" "+(i+1));
      text.push(input);
      line.append(heading,input,transition);
      details.append(line);
      if (i===2) continue;
      const group=el("label"), inputRange=el("input"), hint=el("span");
      inputRange.type="range";
      inputRange.id="boundary"+(i+1);
      inputRange.oninput=()=>{ data.marks[i]=Number(inputRange.value); draw(); };
      hints.push(hint);
      ranges.push(inputRange);
      group.append(hint,inputRange);
      boundaries.append(group);
    }
    function draw() {
      const edges=[0,...data.marks,data.seconds*24];
      const compatible=row===demo && data.seconds===6 && data.aspect==="16:9";
      const rejected=text.some(node=>/[<>{}\\\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(node.value));
      submit.disabled=rejected;
      for (let i=0;i<3;i++) {
        const start=edges[i], end=edges[i+1]-1, length=end-start+1;
        strip.children[i].style.flexGrow=length;
        strip.children[i].textContent=length+"f";
        durations[i].textContent=String(start).padStart(3,"0")+"–"+String(end).padStart(3,"0");
        if (i===2) continue;
        ranges[i].min=edges[i]+8;
        ranges[i].max=edges[i+2]-8;
        ranges[i].value=edges[i+1];
        hints[i].textContent=t("boundary")+" "+(i+1)+" · "+edges[i+1]+"f";
      }
      sourceStarts.textContent=t("sourceFrames")+" · "+[0,1,2].map(i=>sourceIn(edges,i)).join(" / ");
      const hint=el("p",t(rejected?"bad":"savePlan"));
      if (rejected) hint.className="warn";
      notice.replaceChildren(hint);
      if (!rejected) {
        const line=cli+"cut plan.json"+(compatible?" --plate explorer/orrery.mp4":"")+" --out edit-01";
        notice.append(command(t("editCut"),line).lastElementChild,el("p",t(compatible?"demoCut":"planCut")));
      }
    }
    function download() {
      const edges=[0,...data.marks,data.seconds*24];
      const output={style:row.number,id:row.id,name:row.name,fps:24,seconds:data.seconds,aspect:data.aspect,
        story, camera:row.camera,light:row.light,palette:row.palette,
        beats:labels.map((label,i)=>({label,start:edges[i],end:edges[i+1]-1,
          source_start:sourceIn(edges,i),overlay:data.overlays[i],transition:data.transitions[i]}))};
      const blob=new Blob([JSON.stringify(output,null,2)+"\n"],{type:"application/json"});
      const anchor=el("a");
      anchor.href=URL.createObjectURL(blob);
      anchor.download="plan.json";
      body.append(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(()=>URL.revokeObjectURL(anchor.href),5000);
    }
    body.append(el("p",title(row)+"  /  24 fps"),meta,strip,boundaries,order,details,submit,notice);
    draw();
  }
  function reset() {
    $("search").value = "";
    filters = {};
    onlySaved = false;
    results();
  }
  function filterPanel() {
    const draft = {...filters};
    const grid = el("div",null,"split");
    for (const field of ["family","mood","camera","movement","light","scale","colour","availability"]) {
      const options = field === "availability" ?
        [["preview",t("videos")],["source",t("code")],["second",t("second")]] :
        [...new Set(rows.map(row => row[field]).filter(Boolean))].sort().map(s=>[s,term(s)]);
      if (!options.length) continue;
      grid.append(select(t(field),[["",t("any")],...options],draft[field] || "",value=>{
        if (value) draft[field] = value;
        else delete draft[field];
      }));
    }
    const actions = el("div",null,"actions");
    actions.append(button(t("reset"),()=>{ $("drawer").close(); reset(); },"secondary"),
      button(t("apply"),()=>{ $("drawer").close(); filters=draft; results(); },"primary"));
    panel(t("filters")).append(grid,actions);
  }
  function results(expand=false) {
    if (!expand) limit=50;
    const query = tidy($("search").value);
    const parts = query.split(/\s+/).filter(Boolean);
    const tests = Object.entries(filters);
    selection = rows.filter(row => {
      if (onlySaved && !saved.has(row.number)) return false;
      if (!tests.every(([k,v]) => k === "availability" ? row[v] : row[k] === v)) return false;
      return parts.every(part => /^#?\d+$/.test(part) ?
        Number(part.replace("#","")) === row.number : index.get(row).includes(part));
    });
    if (onlySaved && saved.has("demo") && !query && !tests.length) selection.unshift(demo);
    $("applied").replaceChildren();
    for (const [key,value] of tests) {
      const text = key === "availability" ? t({preview:"videos",source:"code",second:"second"}[value]) : term(value);
      $("applied").append(button(text+" ×",()=>{delete filters[key];results();}));
    }
    $("filterText").textContent = t("filters") + (tests.length ? " · "+tests.length : "");
    $("pinned").setAttribute("aria-pressed",String(onlySaved));
    $("pinCount").textContent = t("pinned") + (saved.size ? " "+saved.size : "");
    $("count").textContent = String(selection.length);
    $("cards").replaceChildren(...selection.slice(0,limit).map(card));
    $("more").hidden = limit >= selection.length;
    $("empty").hidden = selection.length !== 0;
    $("paging").hidden = !selection.length || (selection.length === 1 && selection[0] === current);
  }
  function card(row) {
    const btn = button(null,()=>choose(row,true),"card");
    btn.dataset.number = String(row.number);
    const image = el("span",null,"thumb"), caption = el("span",null,"caption");
    if (row.still) {
      const img = el("img");
      img.loading = "lazy";
      img.decoding = "async";
      img.alt = "";
      img.onerror = () => img.replaceWith(el("span",t("noStill")));
      img.src = row.still;
      image.append(img);
    } else image.append(el("span",t("noStill")));
    if (saved.has(row.number)) image.append(icon("pin"));
    caption.append(el("span",row===demo ? "SF" : "#"+String(row.number).padStart(3,"0"),"number"),el("span",title(row)));
    btn.append(image,caption);
    btn.classList.toggle("active",current===row);
    btn.setAttribute("aria-current",String(current===row));
    label(btn,caption.textContent);
    return btn;
  }
  function bookmark() {
    if (saved.has(current.number)) saved.delete(current.number);
    else saved.add(current.number);
    storage.set("pinned",[...saved]);
    updatePin();
    results(true);
  }
  function updatePin() {
    const on = saved.has(current.number);
    label($("pin"), t(on?"unsave":"save"));
    $("pin").setAttribute("aria-pressed",String(on));
    $("pin").hidden = !rows.length;
  }
  function choose(row,scroll=false) {
    if (!row) return;
    if (row === demo || current === demo || !row.still || row === reference) reference = null;
    current = row;
    if (location.hash !== "#"+row.number) {
      try { history.replaceState(null,"","#"+row.number); }
      catch { location.hash = row.number; }
    }
    show();
    for (const btn of $("cards").children) {
      const active = btn.dataset.number===String(row.number);
      btn.classList.toggle("active",active);
      btn.setAttribute("aria-current",String(active));
    }
    $("paging").hidden=!selection.length || (selection.length===1 && selection[0]===current);
    if (scroll) window.scrollTo({top:0,behavior:"instant"});
  }
  function step(n) {
    if (!selection.length) return;
    const index = selection.indexOf(current);
    const target = index < 0 ? (n<0 ? selection.length-1 : 0) :
      (index+n+selection.length)%selection.length;
    choose(selection[target],true);
  }
  function swatch(color) {
    const btn = button(null,()=>copy(color));
    label(btn,t("copy")+" "+color);
    // SVG fill is restricted to six hexadecimal digits by show().
    const block=svg("svg"), rect=svg("rect");
    rect.setAttribute("width","100%");
    rect.setAttribute("height","100%");
    rect.setAttribute("fill",color);
    block.append(rect);
    btn.append(block);
    return btn;
  }
  function displayMedia(row) {
    const screen = $("screen");
    const old = screen.querySelector("video");
    if (old) old.pause();
    const missing = () => {
      screen.replaceChildren(el("p",t("noMedia"),"notice"));
      $("format").textContent=t("noStill");
    };
    function still() {
      if (!row.still) return missing();
      const img=el("img");
      img.alt=title(row);
      img.onerror=()=>{if (screen.contains(img)) missing();};
      img.src=row.still;
      $("format").textContent=t("still")+" / "+row.still.split(".").pop().toUpperCase();
      screen.replaceChildren(img);
    }
    if (!row.preview) return still();
    const video=el("video");
    video.playsInline=true;
    video.preload="auto";
    video.loop=true;
    video.muted=true;
    video.controls=false;
    video.setAttribute("aria-label",title(row));
    if (row.still) video.poster=row.still;
    video.onerror=()=>{
      if (!screen.contains(video)) return;
      $("timeline").hidden=true;
      if (row.still) toast(t("noVideo"));
      still();
    };
    $("format").textContent=t("film")+" / "+row.preview.split(".").pop().toUpperCase();
    video.onloadedmetadata=()=>{
      if (!screen.contains(video) || !Number.isFinite(video.duration) || reference) return;
      $("format").textContent=t("film")+" / "+video.videoWidth+" × "+video.videoHeight+" / "+video.duration.toFixed(1)+"s";
    };
    const play = button(t("play"),()=>{
      video.controls=true;
      video.play().catch(()=> { if (screen.contains(video)) toast(t("noVideo")); });
    },"play");
    video.onplay = () => play.remove();
    screen.replaceChildren(video,play);
    video.src=row.preview;
    if (!rows.length) frameStrip(video);
  }
  function frameStrip(main) {
    const frames=$("frames"), atlas=el("img");
    const indices=[0,24,48,72,96,120,143];
    $("runtime").textContent="144 "+t("unit")+" / 24 fps";
    atlas.onload=()=>{
      if (!$("screen").contains(main) || reference) return;
      frames.replaceChildren();
      indices.forEach((frame,index)=>{
        const btn=button(null,()=>{
          main.pause();
          main.currentTime=frame/24;
          main.controls=true;
          $("screen").querySelector(".play")?.remove();
        });
        const canvas=el("canvas");
        canvas.width=384;
        canvas.height=216;
        canvas.getContext("2d").drawImage(atlas,index*384,0,384,216,0,0,384,216);
        const stamp="0:"+String(Math.floor(frame/24)).padStart(2,"0")+":"+String(frame%24).padStart(2,"0");
        label(btn,t("position")+" "+stamp);
        btn.append(canvas,el("span",stamp));
        frames.append(btn);
      });
      main.ontimeupdate=()=>{
        if (!$("screen").contains(main)) return;
        const now=main.currentTime*24;
        const nearest=indices.reduce((a,b)=> Math.abs(a-now)<Math.abs(b-now)?a:b);
        [...frames.children].forEach((b,i)=>b.classList.toggle("active",indices[i]===nearest));
      };
      main.ontimeupdate();
      $("timeline").hidden=false;
    };
    atlas.src="strip.webp";
  }
  function compare() {
    if (reference) {
      reference=null;
      show();
      return;
    }
    wipePosition=50;
    if (current===demo) reference=demo;
    else {
      reference=current;
      const nearby=current.near.map(id=>byId.get(id)).filter(row=>row && row.still && row!==current);
      const next=nearby.find(row=>selection.includes(row)) ||
        selection.find(row=>row!==current && row.still && row!==demo) || nearby[0] ||
        rows.find(row=>row!==current && row.still);
      if (next) { choose(next); return; }
      reference=demo;
    }
    show();
  }
  function splitView() {
    const screen=$("screen"), original=current===demo;
    screen.querySelector("video")?.pause();
    const a=el("img"), b=el("img"), slider=el("input");
    const tagA=el("span",original?"A · 0.185f":"A · "+(reference===demo?t("demo"):"#"+reference.number),"plate a");
    const tagB=el("span",original?"B · 0.115f":"B · #"+current.number,"plate b");
    a.alt=original?"MOON_RADIUS 0.185f":title(reference);
    b.alt=original?"MOON_RADIUS 0.115f":title(current);
    a.onerror=b.onerror=()=>{
      if (!screen.contains(slider)) return;
      reference=null;
      toast(t("noStill"));
      show();
    };
    a.src=original?"take-a.webp":reference.still;
    b.src=original?"take-b.webp":current.still;
    a.className="front";
    const marker=el("span","↔","marker");
    slider.type="range";
    slider.id="wipe";
    slider.min=0; slider.max=100;
    slider.value=wipePosition;
    label(slider,t("wipe"));
    slider.oninput=()=>{
      wipePosition=Number(slider.value);
      screen.style.setProperty("--wipe",wipePosition+"%");
      slider.setAttribute("aria-valuetext","A "+wipePosition+"% · B "+(100-wipePosition)+"%");
    };
    screen.replaceChildren(b,a,tagA,tagB,marker,slider);
    slider.oninput();
    $("format").textContent=original ? "MOON_RADIUS · F036" : "A / B";
    if (original) {
      $("scene").textContent="A / B · MOON_RADIUS";
      $("mechanism").textContent=t("compareCopy");
    }
    $("timeline").hidden=true;
  }
  function show() {
    const row=current;
    const heading=title(row);
    document.title=heading+" · Shotfoil";
    $("title").textContent=heading;
    $("scene").textContent=row===demo ? "Shotfoil / "+t("original") : t("style")+" #"+row.number+" / "+row.id;
    $("mechanism").textContent=row===demo ? t("sample") : row.mechanism || row.tags.join(" · ");
    $("facts").replaceChildren();
    for (const field of fields) {
      const pair=el("div");
      pair.append(el("dt",t(field)),el("dd",term(row[field]) || "–"));
      $("facts").append(pair);
    }
    $("palette").replaceChildren(...row.palette.filter(c=>/^#[0-9a-f]{6}$/i.test(c)).slice(0,6).map(swatch));
    $("recipe").hidden=!row.recipe;
    if (row.recipe) $("recipe").href=row.recipe;
    else $("recipe").removeAttribute("href");
    updatePin();
    $("compare").hidden = !row.still;
    $("compare").setAttribute("aria-pressed",String(!!reference));
    $("compareText").textContent=t(reference ? "exit" : "compare");
    if (reference) splitView();
    else displayMedia(row);
  }
  function refresh() {
    document.documentElement.lang=zh?"zh-CN":"en";
    document.querySelectorAll("[data-t]").forEach(n=>{n.textContent=t(n.dataset.t);});
    $("library").hidden=!rows.length;
    $("keys").hidden=!rows.length;
    $("credit").textContent=rows.length ? t("credit") : "Shotfoil / C++";
    $("language").textContent=zh?"EN":"中文";
    $("status").textContent=rows.length ? rows.length+" "+t("styles") : t("guide");
    $("search").placeholder=t("search");
    label($("search"),t("search"));
    label($("prev"),t("prev"));
    label($("next"),t("next"));
    label($("close"),t("close"));
    show();
    results(true);
  }
  $("brand").onclick=event=>{event.preventDefault();reset();choose(demo,true);};
  $("language").onclick=()=>{zh=!zh;storage.set("zh",zh);refresh();};
  $("prev").onclick=()=>step(-1);
  $("next").onclick=()=>step(1);
  $("guide").onclick=$("add").onclick=help;
  $("brief").onclick=brief;
  $("compare").onclick=compare;
  $("editCut").onclick=editCut;
  $("commands").onclick=commands;
  $("close").onclick=()=>$("drawer").close();
  $("drawer").onclick=event=>{
    if(event.target!==$("drawer")) return;
    const box=$("drawer").getBoundingClientRect();
    if(event.clientX<box.left || event.clientX>box.right || event.clientY<box.top || event.clientY>box.bottom) $("drawer").close();
  };
  $("search").oninput=()=>results();
  $("search").onkeydown=event=>{
    if(event.key==="Enter" && !event.isComposing && selection.length) {
      $("search").blur();
      choose(selection[0],true);
    }
  };
  $("filter").onclick=filterPanel;
  $("more").onclick=()=>{ limit+=50;results(true); };
  $("pinned").onclick=()=>{onlySaved=!onlySaved;results();};
  $("pin").onclick=bookmark;
  $("reset").onclick=reset;
  window.addEventListener("hashchange",()=>{
    const row=byNumber.get(location.hash.slice(1));
    if (row && row!==current) choose(row,true);
  });
  document.addEventListener("keydown",event=>{
    if (!rows.length || event.altKey || event.ctrlKey || event.metaKey || $("drawer").open ||
        event.target.matches("input,video,select,textarea") || event.isComposing) return;
    if (event.key==="/") {event.preventDefault();$("search").focus();$("search").select();}
    if (event.key==="ArrowRight") step(1);
    if (event.key==="ArrowLeft") step(-1);
    if (event.key.toLowerCase()==="b" && !event.repeat) bookmark();
  });
  refresh();
})();
