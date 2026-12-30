// The review page: the rough cut (bring pieces back, cut words, approve) or the finished video (react at a moment).
const T = {
  ro: {
    cutK: "Montajul brut", cutH: "Uită-te la montaj. Ce e tăiat apare tăiat în text, cu motivul. Apasă ▶ ca să auzi o bucată tăiată, „Pune înapoi” ca s-o readuci. Ca să tai ceva: trage cu mouse-ul peste cuvinte (sau Shift + săgeți) și apasă Delete. Când îți place, aprobă montajul.",
    finK: "Videoul tău", finH: "Oprește la orice moment și spune-mi ce crezi. Fiecare notă îl învață pe editorul tău ce îți place.",
    apply: "Aplică schimbările", approve: "Aprob montajul", approved: "Aprobat ✓", filmed: "Filmat", cut: "montaj",
    rendering: "Pregătesc montajul nou…", renderErr: "Montajul nu s-a putut face: spune-i asistentului tău.", stale: "Schimbările nu sunt încă în video: apasă „Aplică schimbările”.",
    back: "Pune înapoi", cutSel: "Taie cuvintele alese", backSel: "Pune înapoi cuvintele alese", clear: "Renunță", keys: "Săgeți: alt cuvânt · Shift + săgeți: mai multe · Delete: taie · Enter: pune înapoi · Spațiu: ascultă · Ctrl sau Cmd + Z: anulează",
    alreadyCut: "Cuvintele alese sunt deja tăiate. Enter le pune înapoi.", alreadyIn: "Cuvintele alese sunt deja în montaj.", empty: "Nu mai rămâne niciun cuvânt în montaj: pune ceva înapoi.", undo: "Anulează ultima", pending: "În așteptare",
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
    cutK: "The rough cut", cutH: "Watch the cut. What was cut shows crossed out in the text, with the reason. Press ▶ to hear a cut piece, “Bring back” to restore it. To cut something: drag over the words (or Shift + arrows) and press Delete. When you like it, approve the cut.",
    finK: "Your video", finH: "Stop at any moment and tell me what you think. Every note teaches your editor what you like.",
    apply: "Apply my changes", approve: "Approve the cut", approved: "Approved ✓", filmed: "Filmed", cut: "cut",
    rendering: "Making the new cut…", renderErr: "The cut could not be made: tell your assistant.", stale: "Your changes are not in the video yet: press “Apply my changes”.",
    back: "Bring back", cutSel: "Cut the chosen words", backSel: "Bring back the chosen words", clear: "Cancel", keys: "Arrows: another word · Shift + arrows: several · Delete: cut · Enter: bring back · Space: listen · Ctrl or Cmd + Z: undo",
    alreadyCut: "These words are already cut. Enter brings them back.", alreadyIn: "These words are already in the cut.", empty: "No word is left in the cut: bring something back.", undo: "Undo the last one", pending: "Waiting",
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
let S = null, L = T.ro, sel = null, reaction = null, polling = false;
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
  const ap = el("button", "", L.apply + (S.edits.length ? ` (${groups()})` : ""));
  ap.disabled = running || (!S.edits.length && S.render.current); ap.onclick = () => (flat.some((x) => x.stays) ? queue(() => { redo = []; return api("/api/apply", {}); }).then((ok) => ok && poll()) : toast(L.empty));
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

// Every word, cut or not, can be chosen: `flat` lists them in order, `sel` holds two places in it (where the choice began, where it is now).
let flat = [], redo = [], line = Promise.resolve();
const groups = () => new Set(S.edits.map((e, i) => e.g ?? "one" + i)).size;           // one action = one change, even when it cut several pieces
const chosen = () => (sel ? flat.slice(Math.min(sel.a, sel.b), Math.max(sel.a, sel.b) + 1) : []);
function stays(f, w) {                                                                // in the cut once the waiting changes are applied: the last one decides
  let k = w.k;
  S.edits.forEach((e) => { if (e.file === f && w.s >= e.t0 - 0.01 && w.e <= e.t1 + 0.01) k = e.op === "restore"; });
  return k;
}
function pieces(list, op) {                                                           // the chosen words this would change, as unbroken pieces
  const out = [];
  list.forEach((x) => {
    if (x.stays !== (op === "remove")) return;
    const p = out[out.length - 1];
    if (p && p.f === x.f && p.i1 === x.i - 1) p.i1 = x.i; else out.push({ f: x.f, i0: x.i, i1: x.i });
  });
  return out.map((p) => { const W = S.words[p.f].slice(p.i0, p.i1 + 1); return { op, file: p.f, t0: W[0].s, t1: W[W.length - 1].e, text: W.map((x) => x.w).join(" ") }; });
}
// A change shows at once and is saved behind it, one after the other, so quick key presses never wait or overtake each other.
let saving = 0;
function queue(fn) {
  saving++;
  line = line.then(fn).then((j) => { saving--; if (!saving && j) { S = j.state; drawCut(); } return true; },
                            async () => { saving--; if (!saving) { S = await api("/api/state"); drawCut(); } return false; });
  return line;
}
function put(edits) {
  const g = Math.max(0, ...S.edits.map((e) => e.g || 0)) + 1;
  S.edits.push(...edits.map((e) => ({ ...e, g }))); drawCut(); queue(() => api("/api/edit", { edits }));
}
function change(op, step = 0) {
  const list = chosen(), edits = pieces(list, op); if (!list.length) return;
  if (!edits.length) return toast(op === "remove" ? L.alreadyCut : L.alreadyIn);
  const from = flat.indexOf(list[0]), to = flat.indexOf(list[list.length - 1]);
  if (step) { let n = step < 0 ? from - 1 : to + 1; while (flat[n] && !flat[n].stays) n += step; if (!flat[n]) n = step < 0 ? from : to; sel = { a: n, b: n }; } else sel = null;
  redo = []; put(edits); paint(true);
}
function undo() {
  const last = S.edits[S.edits.length - 1]; if (!last) return;
  const gone = last.g == null ? [last] : S.edits.filter((e) => e.g === last.g);
  redo.push(gone); S.edits = S.edits.filter((e) => !gone.includes(e)); drawCut(); queue(() => api("/api/undo", {}));
}
function again() { const edits = redo.pop(); if (edits) put(edits); }

function drawBar() {
  const b = $("bar"); b.innerHTML = "";
  const list = chosen(), out = list.filter((x) => x.stays).length, back = list.length - out;
  if (out) { const c = el("button", "primary small", `${L.cutSel} (${out})`); c.onclick = () => change("remove"); b.append(c); }
  if (back) { const c = el("button", "small", `${L.backSel} (${back})`); c.onclick = () => change("restore"); b.append(c); }
  if (list.length) { const x = el("button", "small", L.clear); x.onclick = () => { sel = null; drawBar(); paint(); }; b.append(x); }
  if (S.edits.length) {
    const p = el("span", "pending", `${L.pending}: ` + S.edits.slice().reverse().map((e) => `${e.op === "restore" ? L.restoreLbl : L.removeLbl} «${e.text.slice(0, 40)}»`).join(" · "));
    const u = el("button", "small", L.undo); u.onclick = undo; b.append(p, u);
  } else if (!list.length) b.append(el("span", "pending", L.keys));
}

function drawTranscript() {
  const box = $("transcript"); box.innerHTML = ""; box.tabIndex = 0; box.classList.add("cutting"); window._kept = []; flat = [];
  S.words.forEach((W, f) => {
    if (S.words.length > 1) box.append(el("h2", "", `${L.file} ${f + 1}: ${S.files[f]}`));
    const word = (i) => {
      const w = W[i], s = el("span", "w" + (w.k && w.c == null ? " nofocus" : ""), w.w + " "); s.dataset.n = flat.length;
      flat.push({ f, i, w, s, stays: stays(f, w) });
      if (w.c != null) window._kept.push([w.c, w.c + (w.e - w.s), s]);
      return s;
    };
    let i = 0;
    while (i < W.length) {
      if (W[i].k) { box.append(word(i)); i++; continue; }
      let j = i; while (j + 1 < W.length && !W[j + 1].k && W[j + 1].why === W[i].why) j++;
      const span = el("span", "rm"), first = flat.length, t0 = W[i].s, t1 = W[j].e;
      for (let n = i; n <= j; n++) span.append(word(n));
      const last = flat.length - 1, pl = el("button", "small", "▶"); pl.title = L.listen; pl.onclick = () => play(f, t0, t1);
      span.append(el("span", "why", L.why[W[i].why] || W[i].why), " ", pl, " ");
      if (flat.slice(first).some((x) => !x.stays)) { const bk = el("button", "small", L.back); bk.onclick = () => { sel = { a: first, b: last }; change("restore"); }; span.append(bk); }
      box.append(span, " "); i = j + 1;
    }
  });
  if (sel && !(flat[sel.a] && flat[sel.b])) sel = null;
  paint();
}

function paint(follow) {
  const lo = sel ? Math.min(sel.a, sel.b) : -1, hi = sel ? Math.max(sel.a, sel.b) : -1;
  flat.forEach((x, n) => {
    x.s.classList.toggle("sel", n >= lo && n <= hi);
    x.s.classList.toggle("goes", x.w.k && !x.stays); x.s.classList.toggle("comes", !x.w.k && x.stays);
  });
  if (follow && sel) flat[sel.b].s.scrollIntoView({ block: "nearest" });
}
function choose(n, extend, follow) { sel = extend && sel ? { a: sel.a, b: n } : { a: n, b: n }; drawBar(); paint(follow); }

// ---- the mouse: click a word, drag over several, Shift + click for a longer stretch ----
let dragging = false;
const wordAt = (ev) => { const s = S && S.mode === "cut" && ev.target.closest && ev.target.closest("#transcript .w"); return s ? +s.dataset.n : null; };
$("transcript").addEventListener("pointerdown", (ev) => { const n = wordAt(ev); if (n == null || ev.button || ev.pointerType === "touch") return; dragging = true; choose(n, ev.shiftKey); });
$("transcript").addEventListener("pointerover", (ev) => { const n = wordAt(ev); if (dragging && n != null && sel && n !== sel.b) choose(n, true); });
document.addEventListener("pointerup", () => (dragging = false));
document.addEventListener("pointercancel", () => (dragging = false));
$("transcript").addEventListener("click", (ev) => {
  const n = wordAt(ev); if (n == null) return;
  if (ev.pointerType === "touch") choose(n);
  if (sel && sel.a === sel.b && flat[n].w.c != null) video.currentTime = flat[n].w.c;
});

// ---- the keyboard ----
function nextLine(n, dir) {                                                            // the word above or below, nearest to this one
  const r = (k) => flat[k].s.getClientRects()[0], at = r(n), x = at.left + at.width / 2; let best = null, y = null;
  for (let k = n + dir; flat[k]; k += dir) {
    const q = r(k); if (Math.abs(q.top - at.top) < at.height / 2) continue;
    if (y == null) y = q.top; else if (Math.abs(q.top - y) >= q.height / 2) break;
    const d = Math.abs(q.left + q.width / 2 - x); if (best == null || d < best.d) best = { k, d };
  }
  return best ? best.k : n;
}
document.addEventListener("keydown", (ev) => {
  if (!S || S.mode !== "cut" || !flat.length || ["TEXTAREA", "INPUT", "VIDEO"].includes(ev.target.tagName)) return;
  const k = ev.key, cmd = ev.metaKey || ev.ctrlKey, box = $("transcript"), did = () => ev.preventDefault();
  if (cmd && k.toLowerCase() === "z") { did(); return ev.shiftKey ? again() : undo(); }
  if (cmd && k.toLowerCase() === "y") { did(); return again(); }
  if (cmd) return;
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -1, ArrowDown: 1 }[k];
  if (step && (sel || document.activeElement === box)) {
    did(); if (!sel) return choose(0, false, true);
    const n = k === "ArrowUp" || k === "ArrowDown" ? nextLine(sel.b, step) : Math.min(flat.length - 1, Math.max(0, sel.b + step));
    return choose(n, ev.shiftKey, true);
  }
  if (!sel) return;
  if (k === "Escape") { did(); sel = null; drawBar(); return paint(); }
  if (k === "Delete" || k === "Backspace") { did(); return change("remove", k === "Delete" ? 1 : -1); }
  if (ev.target.tagName === "BUTTON") return;                                          // Enter and Space press the button
  if (k === "Enter") { did(); return change("restore"); }
  if (k === " ") {
    did(); if (!video.paused) return video.pause(); if (!listen.paused) return listen.pause();
    const c = chosen(), one = c[0], end = c.filter((x) => x.f === one.f).pop();
    if (one.w.c != null) { video.currentTime = one.w.c; video.play(); } else play(one.f, one.w.s, end.w.e);
  }
});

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
    const s = await api("/api/state"); if (saving) S.render = s.render; else S = s;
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
