// The review page: the rough cut (bring pieces back, cut words, approve) or the finished video (react at a moment).
const T = {
  ro: {
    cutK: "Montajul brut", cutH: "Uită-te la montaj. Ce e tăiat apare tăiat în text, cu motivul. Apasă ▶ ca să auzi o bucată tăiată, „Pune înapoi” ca s-o readuci. Ca să tai ceva: apasă primul cuvânt, apoi Shift + ultimul cuvânt. Când îți place, aprobă montajul.",
    finK: "Videoul tău", finH: "Oprește la orice moment și spune-mi ce crezi. Fiecare notă îl învață pe editorul tău ce îți place.",
    apply: "Aplică schimbările", approve: "Aprob montajul", approved: "Aprobat ✓", filmed: "Filmat", cut: "montaj",
    rendering: "Pregătesc montajul nou…", renderErr: "Montajul nu s-a putut face: spune-i asistentului tău.", stale: "Schimbările nu sunt încă în video: apasă „Aplică schimbările”.",
    back: "Pune înapoi", cutSel: "Taie cuvintele alese", clear: "Renunță", undo: "Anulează ultima", pending: "schimbări în așteptare",
    noteAt: "Notă la", save: "Salvează", notes: "Notele tale", file: "Fișierul", listen: "Ascultă",
    onScreen: "Pe ecran", nothing: "doar tu", approvedMsg: "Montaj aprobat. Spune-i asistentului: „am aprobat montajul”.",
    reactions: { "remove": "scoate", "too much": "prea mult", "too little": "prea puțin", "wrong word": "cuvânt greșit", "too fast": "prea repede", "keep this": "păstrează asta", "more like this": "mai mult așa" },
    why: { filler: "sunet de umplutură", outtake: "vorbă între dubluri", restart: "început greșit", retake: "dublă repetată", repeat: "cuvinte repetate", offscript: "nu e în text", you: "tăiat de tine" },
    kinds: { caption: "subtitrare", picture: "imagine", sound: "sunet", zoom: "zoom", drawing: "desen", layout: "fundal", "b-roll": "b-roll" },
    restoreLbl: "Pune înapoi", removeLbl: "Taie",
    sbK: "Storyboard-ul videoului", sbH: "Așa va arăta, scenă cu scenă. Atinge o poză ca să o vezi mare. Cere o schimbare sau scoate ce nu vrei; când totul e bine, aprobă și abia atunci se face videoul.",
    sbOk: "Aprobă storyboard-ul", sbSend: "Trimite schimbările", sbDone: "Aprobat ✓ Spune-i asistentului: „am aprobat storyboard-ul”.", sbSent: "Trimis ✓ Spune-i asistentului: „am cerut schimbări în storyboard”.",
    keep: "✓ Bine", change: "✎ Schimbă", drop: "✕ Scoate", what: "Ce să schimb la scena asta?", general: "Ceva pentru tot videoul? (opțional)", youOnly: "doar tu și subtitrarea", move: "Vezi cum se mișcă", bigger: "Vezi mai mare", heard: "sunet:",
    shots: { you: "tu", room: "text în spatele tău", split: "jumătate de ecran", full: "ecran plin", broll: "filmare" }, cam: { in: "camera se apropie o dată", out: "camera se depărtează o dată" },
    sounds: { zoom: "zoom", whoosh: "foșnet", pop: "pop", marker: "marker", paper: "hârtie", typing: "tastat", riser: "crescendo", hit: "lovitură", bell: "clopoțel" }, stays: "rămâne", drawing: "Pregătesc scena…",
    sbKinds: { picture: "imagine", text: "text", drawing: "desen", layout: "pagină", broll: "b-roll" }, light: "începe cu o lumină scurtă",
    moments: { tags: "cuvinte bifate", corners: "colțuri în jurul feței", call: "un apel", send: "ceva care pleacă", fill: "pătrățele care se umplu", roll: "numărul care se rotește", slider: "de la… la…", ring: "cercul", waves: "două voci", network: "puncte care se unesc" },
  },
  en: {
    cutK: "The rough cut", cutH: "Watch the cut. What was cut shows crossed out in the text, with the reason. Press ▶ to hear a cut piece, “Bring back” to restore it. To cut something: click the first word, then Shift + click the last word. When you like it, approve the cut.",
    finK: "Your video", finH: "Stop at any moment and tell me what you think. Every note teaches your editor what you like.",
    apply: "Apply my changes", approve: "Approve the cut", approved: "Approved ✓", filmed: "Filmed", cut: "cut",
    rendering: "Making the new cut…", renderErr: "The cut could not be made: tell your assistant.", stale: "Your changes are not in the video yet: press “Apply my changes”.",
    back: "Bring back", cutSel: "Cut the chosen words", clear: "Cancel", undo: "Undo the last one", pending: "changes waiting",
    noteAt: "Note at", save: "Save", notes: "Your notes", file: "File", listen: "Listen",
    onScreen: "On screen", nothing: "just you", approvedMsg: "Cut approved. Tell your assistant: “I approved the rough cut”.",
    reactions: { "remove": "remove", "too much": "too much", "too little": "too little", "wrong word": "wrong word", "too fast": "too fast", "keep this": "keep this", "more like this": "more like this" },
    why: { filler: "filler sound", outtake: "talk between takes", restart: "false start", retake: "repeated take", repeat: "repeated words", offscript: "not in the script", you: "cut by you" },
    kinds: { caption: "caption", picture: "picture", sound: "sound", zoom: "zoom", drawing: "drawing", layout: "layout", "b-roll": "b-roll" },
    restoreLbl: "Bring back", removeLbl: "Cut",
    sbK: "The video's storyboard", sbH: "This is how it will look, scene by scene. Tap a photo to see it big. Ask for a change or remove what you don't want; when all is well, approve, and only then is the video made.",
    sbOk: "Approve the storyboard", sbSend: "Send my changes", sbDone: "Approved ✓ Tell your assistant: “I approved the storyboard”.", sbSent: "Sent ✓ Tell your assistant: “I asked for changes to the storyboard”.",
    keep: "✓ Good", change: "✎ Change", drop: "✕ Remove", what: "What should change in this scene?", general: "Anything about the whole video? (optional)", youOnly: "just you and the caption", move: "See it move", bigger: "See it bigger", heard: "sound:",
    shots: { you: "you", room: "text behind you", split: "half a screen", full: "full screen", broll: "footage" }, cam: { in: "the camera moves in once", out: "the camera moves out once" },
    sounds: { zoom: "zoom", whoosh: "swoosh", pop: "pop", marker: "marker", paper: "paper", typing: "typing", riser: "riser", hit: "hit", bell: "bell" }, stays: "stays", drawing: "Drawing the scene…",
    sbKinds: { picture: "picture", text: "text", drawing: "drawing", layout: "page", broll: "b-roll" }, light: "opens with a flash of light",
    moments: { tags: "ticked words", corners: "corners around the face", call: "a call", send: "something on its way", fill: "squares that fill up", roll: "the number that turns", slider: "from… to…", ring: "the ring", waves: "two voices", network: "dots that join" },
  },
};
let S = null, L = T.ro, sel = null, anchor = null, reaction = null, polling = false;
const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
const video = $("video"), listen = $("listen");

function toast(msg, ms = 4000) { const t = $("toast"); t.textContent = msg; t.style.display = "block"; clearTimeout(t._h); t._h = setTimeout(() => (t.style.display = "none"), ms); }
async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok) { toast(j.error || "error"); throw new Error(j.error); }
  return j;
}
async function load() { S = await api("/api/state"); L = T[S.lang] || T.en; document.documentElement.lang = S.lang; draw(); }
async function post(path, body) { const j = await api(path, body || {}); S = j.state || S; draw(); return j; }

function draw() {
  $("title").textContent = S.name;
  document.body.classList.toggle("board", S.mode === "storyboard");
  if (S.mode === "storyboard") return drawBoard();
  const src = S.video; if (video.dataset.src !== src) { const t = video.currentTime; video.src = src; video.dataset.src = src; if (t) video.currentTime = t; }
  if (S.mode === "cut") drawCut(); else drawFinal();
  drawNotes();
}

// ---- rough cut -----------------------------------------------------------------------------------------------------------
function drawCut() {
  $("kicker").textContent = L.cutK; $("help").textContent = L.cutH;
  const a = $("actions"); a.innerHTML = "";
  const running = S.render.state === "running";
  const ap = el("button", "", L.apply + (S.edits.length ? ` (${S.edits.length})` : ""));
  ap.disabled = running || (!S.edits.length && S.render.current); ap.onclick = () => post("/api/apply").then(poll);
  const ok = el("button", "primary", S.status === "approved" ? L.approved : L.approve);
  ok.disabled = running || S.edits.length > 0 || !S.render.current || S.status === "approved";
  ok.onclick = () => post("/api/approve").then(() => toast(L.approvedMsg, 9000));
  a.append(ap, ok);
  let st = `${L.filmed} ${mmss(S.raw)} → ${L.cut} ${mmss(S.render.seconds || S.seconds)}`;
  if (running) st += " · " + L.rendering; else if (S.render.state === "error") st += " · " + L.renderErr; else if (!S.render.current) st += " · " + L.stale;
  $("stat").textContent = st;
  drawBar(); drawTranscript();
  if (running) poll();
}

function inEdit(f, w, op) { return S.edits.some((e) => e.op === op && e.file === f && w.s >= e.t0 - 0.01 && w.e <= e.t1 + 0.01); }

function drawBar() {
  const b = $("bar"); b.innerHTML = "";
  if (sel) {
    const n = sel.i1 - sel.i0 + 1;
    const c = el("button", "primary small", `${L.cutSel} (${n})`);
    c.onclick = () => { const W = S.words[sel.f]; post("/api/edit", { op: "remove", file: sel.f, t0: W[sel.i0].s, t1: W[sel.i1].e, text: W.slice(sel.i0, sel.i1 + 1).map((x) => x.w).join(" ") }); sel = null; };
    const x = el("button", "small", L.clear); x.onclick = () => { sel = null; draw(); };
    b.append(c, x);
  }
  if (S.edits.length) {
    b.append(el("span", "pending", `${S.edits.length} ${L.pending}: ` + S.edits.map((e) => `${e.op === "restore" ? L.restoreLbl : L.removeLbl} «${e.text.slice(0, 40)}»`).join(" · ")));
    const u = el("button", "small", L.undo); u.onclick = () => post("/api/undo"); b.append(u);
  }
}

function drawTranscript() {
  const box = $("transcript"); box.innerHTML = ""; window._kept = [];
  S.words.forEach((W, f) => {
    if (S.words.length > 1) box.append(el("h2", "", `${L.file} ${f + 1}: ${S.files[f]}`));
    let i = 0;
    while (i < W.length) {
      const w = W[i];
      if (!w.k) {
        let j = i; while (j + 1 < W.length && !W[j + 1].k && W[j + 1].why === w.why) j++;
        const span = el("span", "rm" + (inEdit(f, w, "restore") ? " back" : ""));
        span.append(el("span", "", W.slice(i, j + 1).map((x) => x.w).join(" ")), el("span", "why", L.why[w.why] || w.why));
        const t0 = w.s, t1 = W[j].e, text = W.slice(i, j + 1).map((x) => x.w).join(" ");
        const pl = el("button", "small", "▶"); pl.title = L.listen; pl.onclick = () => play(f, t0, t1);
        const bk = el("button", "small", L.back); bk.onclick = () => post("/api/edit", { op: "restore", file: f, t0, t1, text });
        span.append(" ", pl, " ", bk);
        box.append(span, " "); i = j + 1; continue;
      }
      const s = el("span", "w" + (w.c == null ? " nofocus" : ""), w.w);
      if (sel && sel.f === f && i >= sel.i0 && i <= sel.i1) s.classList.add("sel");
      if (inEdit(f, w, "remove")) s.style.textDecoration = "line-through";
      const idx = i;
      s.onclick = (ev) => {
        if (ev.shiftKey && anchor && anchor.f === f) sel = { f, i0: Math.min(anchor.i, idx), i1: Math.max(anchor.i, idx) };
        else { anchor = { f, i: idx }; sel = { f, i0: idx, i1: idx }; if (w.c != null) { video.currentTime = w.c; } }
        drawBar(); drawTranscript();
      };
      if (w.c != null) window._kept.push([w.c, w.c + (w.e - w.s), s]);
      box.append(s, " "); i++;
    }
  });
}

function play(f, t0, t1) {
  video.pause(); listen.src = `/media/raw/${f}.wav`;
  listen.onloadedmetadata = () => { listen.currentTime = Math.max(0, t0 - 0.15); listen.play(); };
  listen.ontimeupdate = () => { if (listen.currentTime > t1 + 0.15) listen.pause(); };
  listen.load();
}

async function poll() {
  if (polling) return; polling = true;
  while (true) {
    await new Promise((r) => setTimeout(r, 2000));
    const s = await api("/api/state"); S = s;
    if (S.render.state !== "running") break;
  }
  polling = false; draw();
}

// ---- the storyboard, before the video is rendered ----------------------------------------------------------------------------
const playing = {};                 // scene id -> video url, once it has been made
function big(src) { const b = el("div", "bigpic"), i = el("img"); i.src = src; i.alt = ""; const end = () => { b.remove(); document.removeEventListener("keydown", key); }, key = (e) => { if (e.key === "Escape") end(); }; b.onclick = end; document.addEventListener("keydown", key); b.append(i); document.body.append(b); }
let general = null;
function drawBoard() {
  $("kicker").textContent = L.sbK; $("help").textContent = L.sbH; $("stat").textContent = ""; $("moment").innerHTML = ""; $("notes").innerHTML = ""; $("bar").innerHTML = "";
  const asked = S.scenes.filter((s) => s.decision && s.decision.decision !== "ok").length;
  const a = $("actions"); a.innerHTML = "";
  const gen = el("textarea"); gen.placeholder = L.general; gen.value = general ?? S.note ?? ""; gen.oninput = () => { general = gen.value; send.disabled = !asked && !gen.value.trim(); };
  const send = el("button", "", L.sbSend + (asked ? ` (${asked})` : ""));
  send.disabled = !asked && !gen.value.trim(); send.onclick = () => post("/api/storyboard", { note: gen.value }).then(() => toast(L.sbSent, 9000));
  const ok = el("button", "primary", S.status === "approved" ? L.sbDone.split(".")[0] : L.sbOk);
  ok.disabled = asked > 0 || S.status === "approved"; ok.onclick = () => post("/api/storyboard", { approve: true, note: gen.value }).then(() => toast(L.sbDone, 9000));
  a.append(send, ok);
  const box = $("transcript"); box.innerHTML = "";
  const grid = el("div", "scenes");
  S.scenes.forEach((s) => {
    const d = s.decision && s.decision.decision;
    const c = el("div", "scene " + (d || "")), pic = el("div", "pic"); let mv = null;
    if (playing[s.id]) { const v = el("video"); v.src = playing[s.id]; v.controls = true; v.autoplay = true; v.playsInline = true; pic.append(v); }
    else {
      const im = el("img"); im.src = s.image; im.loading = "lazy"; const b = el("button", "small playbtn", "▶");
      b.onclick = async () => { b.disabled = true; b.textContent = L.drawing; try { const r = await api("/api/play", { id: s.id }); playing[s.id] = r.video + "?t=" + Date.now(); draw(); } catch (e) { b.disabled = false; b.textContent = "▶ " + L.move; } };
      b.textContent = "▶ " + L.move; im.tabIndex = 0; im.alt = L.bigger; im.onclick = () => big(s.image); im.onkeydown = (e) => { if (e.key === "Enter") big(s.image); }; pic.append(im); mv = b;
    }
    const items = s.items.filter((i) => i.kind !== "moment" && !(i.kind === "layout" && s.shot && s.shot.background)).map((i) => `${L.sbKinds[i.kind] || i.kind}${i.label ? " «" + i.label.slice(0, 40) + "»" : ""}${i.stays ? " (" + L.stays + ")" : ""}`);
    const sh = s.shot || {}, tags = el("div", "tags"), tag = (t, k) => tags.append(el("span", k || "", t));
    if (sh.kind) tag(L.shots[sh.kind], sh.kind); if (sh.background) tag(sh.background.label[S.lang] || sh.background.label.ro); (sh.moments || []).forEach((m) => tag(L.moments[m] || m)); if (sh.light) tag(L.light); if (sh.camera) tag(L.cam[sh.camera]);
    if (sh.sounds) tag(L.heard + " " + sh.sounds.map((x) => L.sounds[x] || x).join(", "));
    c.append(pic, el("div", "when", `${S.scenes.indexOf(s) + 1} · ${mmss(s.t0)}–${mmss(s.t1)}`), tags, el("p", "said", s.words), el("p", "onscreen", `${L.onScreen}: ` + (items.length ? items.join(", ") : L.youOnly)));
    const chips = el("div", "chips");
    const ta = el("textarea"); ta.placeholder = L.what; ta.value = (s.decision && s.decision.note) || ""; ta.hidden = d !== "change";
    ta.onchange = () => { if (ta.value.trim()) post("/api/scene", { id: s.id, decision: "change", note: ta.value }); };
    [["ok", L.keep], ["change", L.change], ["remove", L.drop]].forEach(([k, lab]) => {
      const b = el("button", "small" + (d === k ? " on" : ""), lab);
      b.onclick = () => { if (k === "change") { ta.hidden = false; ta.focus(); return; } post("/api/scene", { id: s.id, decision: k }); };
      chips.append(b);
    });
    if (mv) chips.append(mv);
    c.append(chips, ta); grid.append(c);
  });
  box.append(grid, gen);
}

// ---- the finished video --------------------------------------------------------------------------------------------------
function drawFinal() {
  $("kicker").textContent = L.finK; $("help").textContent = L.finH; $("actions").innerHTML = ""; $("bar").innerHTML = "";
  $("stat").textContent = "";
  const box = $("transcript"); box.innerHTML = ""; window._kept = [];
  S.words.forEach((w) => {
    const s = el("span", "w", w.w); s.onclick = () => { video.currentTime = w.s; video.pause(); drawMoment(); };
    window._kept.push([w.s, w.e, s]); box.append(s, " ");
  });
  drawMoment();
}

function drawMoment() {
  if (S.mode !== "final") { $("moment").innerHTML = ""; return; }
  const t = video.currentTime || 0, m = $("moment"); m.innerHTML = "";
  const c = el("div", "card");
  c.append(el("b", "", `${L.noteAt} ${mmss(t)}`));
  const on = S.elements.filter((e) => e.t0 <= t && t <= e.t1);
  c.append(el("div", "onscreen", `${L.onScreen}: ` + (on.length ? on.map((e) => `${L.kinds[e.kind] || e.kind}${e.label ? " «" + e.label.slice(0, 40) + "»" : ""}`).join(", ") : L.nothing)));
  const chips = el("div", "chips");
  S.reactions.forEach((r) => { const b = el("button", "small" + (reaction === r ? " on" : ""), L.reactions[r] || r); b.onclick = () => { reaction = reaction === r ? null : r; drawMoment(); }; chips.append(b); });
  const ta = el("textarea"); ta.id = "notetext";
  const sv = el("button", "primary small", L.save);
  sv.onclick = async () => { await post("/api/note", { t, reaction, text: ta.value }); reaction = null; ta.value = ""; };
  c.append(chips, ta, el("div", "", ""), sv); m.append(c);
}

function drawNotes() {
  const n = $("notes"); n.innerHTML = "";
  const c = el("div", "card"); c.append(el("h3", "", L.notes));
  if (S.mode === "cut") {
    const ta = el("textarea"); const sv = el("button", "small", `${L.noteAt} ${mmss(video.currentTime || 0)} · ${L.save}`);
    sv.onclick = () => post("/api/note", { t: video.currentTime || 0, text: ta.value });
    video.ontimeupdate = tick; c.append(ta, sv);
  }
  S.notes.slice().reverse().forEach((x) => {
    const d = el("div", "n"); d.append(el("b", "", mmss(x.t) + " "), (x.reaction ? (L.reactions[x.reaction] || x.reaction) + (x.text ? " · " : "") : "") + (x.text || ""));
    d.onclick = () => (video.currentTime = x.t); c.append(d);
  });
  n.append(c);
}

function tick() {
  const t = video.currentTime;
  (window._kept || []).forEach(([a, b, s]) => s.classList.toggle("now", t >= a && t < b));
}
video.addEventListener("timeupdate", tick);
video.addEventListener("pause", () => { if (S && S.mode === "final") drawMoment(); });
video.addEventListener("seeked", () => { if (S && S.mode === "final" && video.paused) drawMoment(); });
load();
