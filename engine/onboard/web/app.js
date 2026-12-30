// The onboarding page: draws the steps from /api/steps, saves each answer to /api/answer at once.
// `/` is onboarding v4 (four short steps, only about the video: engine/onboard/taste.py), `/v3` the v3 page with the example cards. Same script.
const MODE = location.pathname.startsWith("/v3") ? 3 : 4;
const UI = {
  ro: { back: "Înapoi", next: "Continuă", finish: "Finalizează", saved: "salvat ✓", saving: "se salvează…", skip: "Sari peste", more: "vezi mai multe", less: "mai puține",
        da: "da", poate: "poate", nu: "niciodată", rec: "recomandat pentru tine", soon: "exemplu în pregătire", drop: "Trage fișierele aici sau",
        choose: "alege fișiere", own: "Încarcă fontul tău (.ttf / .otf)", catalog: "Vezi mai multe efecte (catalogul HyperFrames, 400+)", copy: "Copiază răspunsurile",
        stepOf: (i, n) => `Pasul ${i} din ${n}`, stepsLeft: k => k === 0 ? "ultimul" : k === 1 ? "mai e unul" : `mai sunt ${k}${k % 100 >= 20 || (k % 100 === 0) ? " de" : ""} pași`,
        copied: "Copiat ✓", done: "Gata! Am scris stilul în profil. Poți închide pagina: asistentul tău are acum rezumatul.", sample: "Aceeași frază, pe cadrul tău", title: "Onboarding",
        sumh: "Ce am înțeles", nothing: "(încă nimic)", fmt: "Format", step: "pas", brand: "Brand book-ul tău are prioritate la fonturi și culori: asistentul le ia de acolo.",
        rfGo: "Descarcă și analizează", rfCookies: "Folosește login-ul meu din Chrome (pentru postări care cer cont, ex. Instagram). Rămâne pe calculatorul tău.",
        rfStates: { queued: "în așteptare", downloading: "se descarcă…", measuring: "se analizează…", done: "gata", error: "eroare" }, rfDrop: "Sau trage aici fișiere video",
        rfSum: "Media referințelor", rfShot: "s / plan", rfCuts: "tăieturi / min", rfNo: "yt-dlp lipsește: rulează ./setup/install.sh",
        ownPop: "Încarcă pop-ul tău (.wav / .mp3)", views: "vizualizări", wpm: "cuvinte/min", refsQ: "Lipește 20–30 de linkuri de clipuri ale ALTOR creatori al căror stil îți place (minimum 5; Instagram, YouTube, TikTok), câte unul pe rând.",
        okViral: n => `Am primit ${clipRo(n)}. Le descarc pe calculatorul tău (folderul de mai jos), le transcriu și pun în documentul tău scriptul fiecăruia, cu structura lui de storytelling. Documentul îl descarci la final, la ultimul pas. Lucrează în fundal: poți merge mai departe.`,
        okRefs: n => `Am primit ${clipRo(n)}. Le descarc pe calculatorul tău (folderul de mai jos) și le analizez ca piese de design: ritm, culori, momentele cu animație. După ce termini onboarding-ul, asistentul le folosește ca să-ți propună stilul, iar lista lor intră în documentul tău. Lucrează în fundal: poți merge mai departe.`,
        openDir: "Deschide folderul", minN: n => `Ai ${n}. Pune cel puțin 5, ca analiza să aibă din ce compara.`, count: (n, m) => `${n} din maximum ${m}`,
        propWait: "Propunerea apare aici după ce asistentul tău studiază clipurile care îți plac. Apasă „Continuă” până la final și „Finalizează”: asistentul pregătește propunerea, apoi redeschide pagina aici.",
        propOk: "îmi place", propChange: "altceva", propNote: "Ce ai vrea în schimb?",
        docH: "Documentul tău", docP: "Tot ce ai completat (răspunsurile, cum vorbești, scripturile clipurilor tale care au mers, clipurile care îți plac și stilul ales) e într-un singur document. Descarcă-l și încarcă-l asistentului tău AI: din el îți face identitatea video și ghidul de scriptare (hook-uri, cuvintele tale, structuri, acțiunea de final). Dacă lucrezi cu asistentul din acest repo, îl are deja.",
        docMd: "Descarcă documentul (.md)", docZip: "Descarcă documentul cu imaginile (.zip)",
        pvGo: "vezi pe clipul meu", pvPrep: "se pregătește clipul tău…", pvBusy: "se randează…", pvBack: "înapoi la exemplu", pvErr: "nu s-a putut randa", pvNote: "Clipul tău e pregătit în fundal (transcriere, fețe). Durează cam un minut." },
  en: { back: "Back", next: "Continue", finish: "Finish", saved: "saved ✓", saving: "saving…", skip: "Skip", more: "see more", less: "show fewer",
        da: "yes", poate: "maybe", nu: "never", rec: "recommended for you", soon: "example coming", drop: "Drop files here or",
        choose: "choose files", own: "Upload your own font (.ttf / .otf)", catalog: "See more effects (HyperFrames catalog, 400+)", copy: "Copy my answers",
        stepOf: (i, n) => `Step ${i} of ${n}`, stepsLeft: k => k === 0 ? "the last one" : `${k} left`,
        copied: "Copied ✓", done: "Done! Your style is written to the profile. You can close this page: your assistant has the summary now.", sample: "The same phrase, on your frame", title: "Onboarding",
        sumh: "What I understood", nothing: "(nothing yet)", fmt: "Format", step: "step", brand: "Your brand book comes first for fonts and colours: the assistant takes them from there.",
        rfGo: "Download and analyse", rfCookies: "Use my Chrome login (for posts that need an account, e.g. Instagram). It stays on your computer.",
        rfStates: { queued: "waiting", downloading: "downloading…", measuring: "analysing…", done: "done", error: "error" }, rfDrop: "Or drop video files here",
        rfSum: "Across your references", rfShot: "s / shot", rfCuts: "cuts / min", rfNo: "yt-dlp is missing: run ./setup/install.sh",
        ownPop: "Upload your pop (.wav / .mp3)", views: "views", wpm: "words/min", refsQ: "Paste 20–30 links to videos by OTHER creators whose style you like (at least 5; Instagram, YouTube, TikTok), one per line.",
        okViral: n => `Got ${n === 1 ? "1 video" : n + " videos"}. I'm downloading them onto your computer (the folder below), transcribing them and putting each script in your document with its storytelling structure. You download the document at the end, on the last step. It works in the background: you can move on.`,
        okRefs: n => `Got ${n === 1 ? "1 video" : n + " videos"}. I'm downloading them onto your computer (the folder below) and studying them as design pieces: pace, colours, the moments with animation. When you finish the onboarding, the assistant uses them to propose your style, and their list goes into your document. It works in the background: you can move on.`,
        openDir: "Open the folder", minN: n => `You have ${n}. Add at least 5, so the analysis has something to compare.`, count: (n, m) => `${n} of at most ${m}`,
        propWait: "The proposal appears here once your assistant has studied the videos you like. Press “Continue” to the end and “Finish”: the assistant prepares the proposal, then reopens the page here.",
        propOk: "I like it", propChange: "something else", propNote: "What would you like instead?",
        docH: "Your document", docP: "Everything you filled in (your answers, how you speak, the scripts of your best videos, the videos you like and the style you chose) is in one document. Download it and give it to your AI assistant: it builds your video identity and your scripting guide from it (hooks, your own words, structures, the final call to action). If you work with this repo's assistant, it already has it.",
        docMd: "Download the document (.md)", docZip: "Download the document with the images (.zip)",
        pvGo: "see it on my clip", pvPrep: "getting your clip ready…", pvBusy: "rendering…", pvBack: "back to the example", pvErr: "could not render", pvNote: "Your clip is being prepared in the background (transcript, faces). About a minute." },
};
const VOTE = ["da", "poate", "nu"];
const clipRo = n => n === 1 ? "un clip" : (n % 100 >= 20 || n % 100 === 0 ? `${n} de clipuri` : `${n} clipuri`);   // 1 clip, 2–19 clipuri, 20+ de clipuri
let PVS = { steps: [], clips: [] }, PV = {}, REC = { rec: {}, brand: [], sentence: {} }, DATA, S = { answers: {}, current: "A1", files: {} }, idx = 0, lang = "ro";
const timers = {};
const $ = (q, el = document) => el.querySelector(q);
const L = o => (o && (o[lang] || o.ro)) || "";
const tr = k => UI[lang][k];
const ans = id => S.answers[id];
const recFor = (sid, scope) => ((REC.rec[sid] || {})[scope]) || [];      // [{id, why, score}] from engine/matching.py
const recOf = (sid, scope, oid) => recFor(sid, scope).find(r => r.id === oid);
async function refreshPv() { try { PVS = await (await fetch("/api/preview/state")).json(); } catch (e) {} }
const pvClip = fmt => PVS.clips.find(c => c.fmt === (fmt === "all" || !fmt ? formats()[0] : fmt));
async function pvRun(s, o, fmt) {
  const k = `${s.id}|${fmt}|${o.id}`; PV[k] = { busy: true }; render();
  const r = await api("/api/preview", { step: s.id, option: o.id, fmt: fmt === "all" ? null : fmt });
  if (r.error) { PV[k] = { err: r.error }; return render(); }
  for (;;) {
    await new Promise(x => setTimeout(x, 1500)); const j = await (await fetch("/api/preview/job?id=" + r.job)).json();
    if (j.state === "done") { PV[k] = { url: j.url, show: true }; break; }
    if (j.state === "error") { PV[k] = { err: j.error }; break; }
  }
  render();
}
function pvButton(s, o, fmt) {
  if (!PVS.steps.includes(s.id)) return null;
  const c = pvClip(fmt); if (!c) return null; const k = `${s.id}|${fmt}|${o.id}`, st = PV[k] || {};
  const label = st.busy ? tr("pvBusy") : st.err ? tr("pvErr") : c.state !== "ready" ? tr("pvPrep") : st.url ? (st.show ? tr("pvBack") : tr("pvGo")) : tr("pvGo");
  return h("button", { class: "pv" + (st.busy || c.state !== "ready" ? " wait" : ""), title: st.err || c.error || null, disabled: st.busy || (c.state !== "ready" && !st.url),
    onclick: e => { e.stopPropagation(); if (st.url) { st.show = !st.show; render(); } else pvRun(s, o, fmt); } }, label);
}
async function refreshRec() { try { REC = await (await fetch("/api/recommend")).json(); } catch (e) {} }

async function api(path, body, method = "POST") {
  const r = await fetch(path, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  return r.json();
}
function save(id, value) {        // one timer per answer: a step that saves several answers (v4 facts) loses none
  S.answers[id] = value; $("#saved").textContent = tr("saving");
  clearTimeout(timers[id]); timers[id] = setTimeout(async () => { await api("/api/answer", { id, value: S.answers[id], current: steps()[idx].id, v: MODE }); $("#saved").textContent = tr("saved"); }, 250);
}
const formats = () => ({ "9:16": ["9:16"], "16:9": ["16:9"], both: ["9:16", "16:9"] }[ans("A2") || "9:16"]);
const steps = () => DATA.steps.filter(s => !s.only_path || s.only_path === stylePath());      // the reference path skips the example steps
function h(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (v !== false && v != null) e.setAttribute(k, v === true ? "" : v); }
  for (const c of kids.flat()) if (c != null) e.append(c.nodeType ? c : document.createTextNode(c));
  return e;
}

// ---------------------------------------------------------------- the rail and the progress
const groups = () => DATA.phases || DATA.sessions;            // v3: phases A-D; v4: one part per step
const groupOf = s => s.phase || s.session;
function rail() {
  const r = $("#rail"); r.innerHTML = ""; if (MODE === 4) { document.body.classList.add("short"); return; }      // four steps: the bar says it all
  r.append(h("h1", {}, tr("title")));
  for (const ph of groups()) {
    const box = h("div", { class: "ph" }, h("h2", {}, `${ph.id} · ${L(ph.title)}`));
    steps().forEach((s, i) => { if (groupOf(s) === ph.id) box.append(h("a", { class: (i === idx ? "on " : "") + (answered(s) ? "done" : ""), onclick: () => go(i) }, `${s.id}  ${L(s.title)}`)); });
    r.append(box);
  }
}
function progress() {                                         // where they are: one bar in parts (the sessions), the step, how many are left
  const all = steps(), n = all.length, left = n - 1 - idx, bar = $("#bar"); bar.innerHTML = "";
  for (const ph of groups()) {
    const at = all.map((s, i) => groupOf(s) === ph.id ? i : -1).filter(i => i >= 0); if (!at.length) continue;
    const done = Math.max(0, Math.min(at.length, idx + 1 - at[0]));
    bar.append(h("div", { class: "part" + (at.includes(idx) ? " on" : done ? " past" : ""), style: `flex:${at.length}`, onclick: MODE === 4 && at[0] < idx && !T.file ? () => go(at[0]) : () => {} }, h("i", {}, h("u", { style: `width:${(done / at.length) * 100}%` })), h("small", {}, L(ph.title))));
  }
  $("#stepno").textContent = tr("stepOf")(idx + 1, n); $("#left").textContent = tr("stepsLeft")(left);
  bar.setAttribute("aria-valuemin", 1); bar.setAttribute("aria-valuemax", n); bar.setAttribute("aria-valuenow", idx + 1); bar.setAttribute("aria-valuetext", tr("stepOf")(idx + 1, n));
}
const answered = s => ans(s.id) !== undefined && ans(s.id) !== null && ans(s.id) !== "";

// ---------------------------------------------------------------- step renderers
function render() {
  const s = steps()[idx]; const root = $("#step"); root.innerHTML = ""; stopPolls(); T.leave = null;
  const ph = groups().find(p => p.id === groupOf(s));
  root.append(MODE === 4 ? "" : h("p", { class: "kicker" }, `${ph.id} · ${L(ph.title)}`), s.id === "V10" ? "" : h("h2", { class: "t" }, L(s.title)));      // the eye test: the room goes to the two videos
  if (s.help) root.append(h("p", { class: "help" }, L(s.help)));
  if (s.question) root.append(h("div", { class: "q" }, L(s.question)));
  setNext(true);
  ({ language: rChoice, choice: rChoice, multi: rMulti, text: rText, textarea: rText, fields: rFields, sliders: rSliders, groups: rGroups,
     upload: rUpload, cards: rCards, viral: rViral, stylepath: rStylePath, proposal: rProposal, summary: rSummary, info: () => {}, final: rFinal,
     facts: rFacts, board: rBoard, directions: rDirections, eyetest: rEyeTest, elements: rElements, finish: rFinish }[s.type] || (() => {}))(s, root);
  $("#back").style.visibility = idx && !T.file ? "visible" : "hidden";      // once saved, the page has nothing behind it
  const last = idx === steps().length - 1;
  $("#next").textContent = last ? "" : tr("next"); $("#next").style.display = last ? "none" : "";
  $("#back").textContent = tr("back"); progress();
  rail(); window.scrollTo(0, 0);
}
function rChoice(s, root) {
  const v = ans(s.id) ?? s.default; if (ans(s.id) === undefined && s.default) save(s.id, s.default);
  const box = h("div", { class: "opts" });
  s.options.forEach(o => box.append(h("button", { class: "chip" + (v === o.id ? " on" : ""), onclick: () => { save(s.id, o.id); if (s.type === "language") { lang = o.id; document.documentElement.lang = lang; } render(); } }, L(o.label))));
  root.append(box);
}
function rMulti(s, root) {
  let v = ans(s.id); if (v === undefined) { v = s.id === "D1" ? { all: { multi: s.options.filter(o => o.default).map(o => o.id) } } : []; save(s.id, v); }
  const cur = s.id === "D1" ? v.all.multi : v; const box = h("div", { class: "opts" });
  s.options.forEach(o => box.append(h("button", { class: "chip" + (cur.includes(o.id) ? " on" : ""), onclick: () => {
    const n = cur.includes(o.id) ? cur.filter(x => x !== o.id) : [...cur, o.id]; save(s.id, s.id === "D1" ? { all: { multi: n } } : n); render(); } }, L(o.label))));
  root.append(box);
}
function rText(s, root) {
  const el = s.type === "text" ? h("input", { type: "text" }) : h("textarea"); el.value = ans(s.id) || ""; el.placeholder = L(s.placeholder);
  el.addEventListener("input", () => save(s.id, el.value)); root.append(el);
}
function rFields(s, root) {
  const v = ans(s.id) || {}; const g = h("div", { class: s.fields.length > 3 ? "grid2" : "" });
  s.fields.forEach(f => {
    let el;
    if (f.kind === "textarea") el = h("textarea");
    else if (f.kind === "select") { el = h("select"); f.choices.forEach(([k, lab]) => el.append(h("option", { value: k }, lab))); }
    else if (f.kind === "color") el = h("input", { type: "color" });
    else el = h("input", { type: "text", placeholder: f.placeholder || "" });
    el.value = v[f.id] ?? f.default ?? (f.choices ? f.choices[0][0] : "");
    if (v[f.id] === undefined && (f.default || f.choices)) { v[f.id] = el.value; save(s.id, v); }
    el.addEventListener("input", () => { v[f.id] = el.value; save(s.id, v); });
    g.append(h("label", { class: "f" }, h("span", {}, L(f.label)), el));
  });
  root.append(g);
}
function rSliders(s, root) {
  const v = ans(s.id) || {};
  s.sliders.forEach(sl => {
    const inp = h("input", { type: "range", min: -2, max: 2, step: 1, value: v[sl.id] ?? 0 });
    inp.addEventListener("input", () => { v[sl.id] = +inp.value; save(s.id, v); });
    root.append(h("div", { class: "slider" }, h("span", {}, L(sl.left)), inp, h("span", {}, L(sl.right))));
  });
}
function rGroups(s, root) {
  const v = ans(s.id) || {};
  s.groups.forEach(g => {
    const cur = v[g.id] ?? ((recFor(s.id, g.id)[0] || {}).id || (g.options.find(o => o.default) || {}).id); if (v[g.id] === undefined && cur) { v[g.id] = cur; save(s.id, v); }
    const box = h("div", { class: "opts" });
    g.options.forEach(o => { const rc = recOf(s.id, g.id, o.id);
      box.append(h("button", { class: "chip" + (v[g.id] === o.id ? " on" : "") + (rc ? " rec" : ""), title: rc ? L(rc.why) : null, onclick: () => { v[g.id] = o.id; save(s.id, v); render(); } }, L(o.label), rc ? " ✦" : "")); });
    if (g.sounds) {                                          // C16: hear each pop; "own" = upload your own
      const play = f => { const a = new Audio("/sfx/" + f + "?t=" + Date.now()); a.play(); };
      [...box.children].forEach((btn, i) => { const o = g.options[i], f = o.id === "own" ? v.pop_file : g.sounds[o.id];
        if (f) btn.append(h("span", { class: "play", title: "▶", onclick: e => { e.stopPropagation(); play(f); } }, " ▶")); });
      if (v[g.id] === "own") {
        const inp = h("input", { type: "file", accept: "audio/*", onchange: async () => { const f = inp.files[0]; if (!f) return;
          await fetch(`/api/upload?kind=sfx&name=${encodeURIComponent(f.name)}`, { method: "POST", body: f }); v.pop_file = f.name; S.answers[s.id] = v; render(); } });
        box.append(h("label", { class: "f", style: "margin-top:10px;width:100%" }, h("span", {}, tr("ownPop") + (v.pop_file ? ` — ${v.pop_file}` : "")), inp));
      }
    }
    const rg = recFor(s.id, g.id)[0]; root.append(h("div", { class: "grp" }, h("b", {}, L(g.label)), box, rg ? h("small", { class: "why" }, "✦ " + tr("rec") + ": " + L(rg.why)) : null));
  });
}
function rUpload(s, root) {
  const files = () => S.files[s.kind] || [];
  const list = h("div", { class: "files" }), prog = h("div", { class: "prog" }, h("i")); prog.style.display = "none";
  const paint = () => { list.innerHTML = ""; files().forEach(f => list.append(h("div", { class: "file" }, f, h("button", { onclick: async () => { await fetch(`/api/upload?kind=${s.kind}&name=${encodeURIComponent(f)}`, { method: "DELETE" }); S.files[s.kind] = files().filter(x => x !== f); sync(); paint(); } }, "✕")))); };
  const sync = () => save(s.id, { ...(ans(s.id) || {}), files: files() });
  const upload = fl => [...fl].forEach(f => {
    const x = new XMLHttpRequest(); prog.style.display = ""; x.open("POST", `/api/upload?kind=${s.kind}&name=${encodeURIComponent(f.name)}`);
    x.upload.onprogress = e => { $("i", prog).style.width = `${(e.loaded / e.total) * 100}%`; };
    x.onload = () => { prog.style.display = "none"; S.files[s.kind] = [...new Set([...files(), JSON.parse(x.responseText).file])]; sync(); paint(); if (s.kind === "clip") refreshPv(); };
    x.send(f);
  });
  const inp = h("input", { type: "file", accept: s.accept, multiple: !!s.multiple, hidden: true, onchange: () => upload(inp.files) });
  const drop = h("div", { class: "drop" }, tr("drop") + " ", h("a", { href: "#", onclick: e => { e.preventDefault(); inp.click(); } }, tr("choose")), inp);
  ["dragover", "dragenter"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", e => upload(e.dataTransfer.files));
  root.append(drop, prog, list);
  if (s.link) { const t = h("input", { type: "text", placeholder: "https://" }); t.value = (ans(s.id) || {}).link || ""; t.addEventListener("input", () => save(s.id, { ...(ans(s.id) || {}), files: files(), link: t.value })); root.append(h("label", { class: "f", style: "margin-top:18px" }, h("span", {}, L(s.link)), t)); }
  if (s.skip) root.append(h("div", { style: "margin-top:16px" }, h("button", { class: "chip", onclick: () => { save(s.id, { ...(ans(s.id) || {}), skipped: true }); go(idx + 1); } }, L(s.skip))));
  paint();
}
// ---------------------------------------------------------------- videos to download: the references (C0) and the creator's own best videos (B9)
const VD = {}, vdTimer = {};
function rVideos(kind, root, text, onText) {
  const api0 = kind === "refs" ? "/api/refs" : "/api/viral", files = kind === "refs" ? "/refs/" : "/viral/";
  const ta = h("textarea", { rows: kind === "refs" ? 8 : 5, placeholder: "https://www.instagram.com/reel/…\nhttps://www.youtube.com/watch?v=…" }); ta.value = text || "";
  ta.addEventListener("input", () => onText(ta.value));
  const ck = h("input", { type: "checkbox" }); const go = h("button", { class: "big primary", style: "margin-top:14px" }, tr("rfGo"));
  const list = h("div", { class: "refs" }), sum = h("div", { class: "sum", hidden: true }), conf = h("div", { class: "sum conf", hidden: true });
  const paint = () => {
    const R0 = VD[kind]; list.innerHTML = ""; if (!R0) return;
    const n = R0.items.length; conf.hidden = !n; conf.innerHTML = "";
    if (n) conf.append(h("p", {}, (kind === "refs" ? tr("okRefs") : tr("okViral"))(n)),
      h("p", { class: "dir" }, h("code", {}, R0.dir), " ", h("button", { class: "chip", onclick: () => api("/api/reveal", { kind }) }, tr("openDir"))),
      h("p", { class: n < (R0.min || 5) ? "warn" : "help" }, n < (R0.min || 5) ? tr("minN")(n) : tr("count")(n, R0.limit || 30)));
    if (!R0.ytdlp) list.append(h("p", { class: "help" }, tr("rfNo")));
    R0.items.forEach(it => {
      const m = it.metrics || {}, sc = it.script || {}, st = it.stats || {}, pal = (m.palette || []).map(([hx]) => h("i", { class: "sw", style: `background:${hx}` }));
      const own = kind === "viral";            // own talking-head videos: scene detection misses jump cuts, so no shot/cut numbers
      const facts = [m.format, !own && m.mean_shot_s ? `${m.mean_shot_s} ${tr("rfShot")}` : null, !own && m.cuts_per_minute != null ? `${m.cuts_per_minute} ${tr("rfCuts")}` : null,
                     st.view_count ? `${st.view_count.toLocaleString()} ${tr("views")}` : null, sc.words_per_minute ? `${sc.words_per_minute} ${tr("wpm")}` : null].filter(Boolean).join(" · ");
      list.append(h("div", { class: "ref " + it.state },
        it.sheets && it.sheets[0] ? h("img", { src: files + it.sheets[0], loading: "lazy" }) : h("div", { class: "ph" }),
        h("div", { class: "rt" }, h("b", {}, it.title || it.url || it.file), h("small", {}, (tr("rfStates")[it.state] || it.state) + (facts ? " · " + facts : "")),
          sc.hook ? h("small", { class: "hook" }, "„" + sc.hook + "”") : null, it.error ? h("small", { class: "err" }, it.error) : null, pal.length ? h("div", { class: "pal" }, pal) : null),
        h("button", { class: "x", title: "×", onclick: async () => { VD[kind] = await (await fetch(`/api/refs?${kind === "refs" ? "ref" : "viral"}=${it.id}`, { method: "DELETE" })).json(); paint(); } }, "×")));
    });
    const S2 = R0.summary; sum.hidden = !(S2 && kind === "refs");
    if (S2 && kind === "refs") { sum.innerHTML = ""; sum.append(h("p", {}, h("b", {}, tr("rfSum") + ": "), `${S2.count} · ${S2.mean_shot_s} ${tr("rfShot")} · ${S2.cuts_per_minute} ${tr("rfCuts")}`), h("div", { class: "pal" }, S2.palette.map(hx => h("i", { class: "sw", style: `background:${hx}` })))); }
  };
  const here = steps()[idx].id;
  const poll = async () => { VD[kind] = await (await fetch(api0)).json(); paint(); clearTimeout(vdTimer[kind]);
    if (VD[kind].items.some(it => ["queued", "downloading", "measuring", "transcribing"].includes(it.state)) && steps()[idx].id === here) vdTimer[kind] = setTimeout(poll, 3000); };
  go.onclick = async () => { VD[kind] = await api(api0, { text: ta.value, cookies: ck.checked ? "chrome" : null }); onText(ta.value, true); paint(); poll(); };
  const up = async fl => { for (const f of fl) await fetch(`/api/upload?kind=${kind === "refs" ? "ref" : "viral"}&name=${encodeURIComponent(f.name)}`, { method: "POST", body: f }); poll(); };
  const inp = h("input", { type: "file", accept: "video/*", multiple: true, hidden: true, onchange: () => up(inp.files) });
  const drop = h("div", { class: "drop", style: "margin-top:14px" }, tr("rfDrop") + " ", h("a", { href: "#", onclick: e => { e.preventDefault(); inp.click(); } }, tr("choose")), inp);
  ["dragover", "dragenter"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", e => up(e.dataTransfer.files));
  root.append(ta, h("label", { class: "ck" }, ck, " ", tr("rfCookies")), go, drop, conf, sum, list); poll();
}
function rViral(s, root) { rVideos("viral", root, typeof ans(s.id) === "string" ? ans(s.id) : "", (v, sent) => { if (!sent) save(s.id, v); else S.answers[s.id] = v; }); }
const stylePath = () => { const v = ans("C0"); return (v && typeof v === "object" ? v.path : v) || "refs"; };
function rStylePath(s, root) {
  const v = typeof ans(s.id) === "object" && ans(s.id) ? ans(s.id) : { path: "refs" }; if (!ans(s.id)) save(s.id, v);
  const box = h("div", { class: "cards wide2" });
  s.options.forEach(o => box.append(h("div", { class: "card choice" + (v.path === o.id ? " on" : ""), onclick: () => { v.path = o.id; save(s.id, { ...v }); render(); } },
    h("div", { class: "m" }, h("b", {}, L(o.label)), o.desc ? h("small", {}, L(o.desc)) : null))));
  root.append(box);
  if (v.path === "refs") { root.append(h("div", { class: "q", style: "margin-top:26px" }, tr("refsQ"))); rVideos("refs", root, v.links || "", (txt, sent) => { v.links = txt; if (!sent) save(s.id, { ...v }); else S.answers[s.id] = { ...v }; }); }
}
async function rProposal(s, root) {
  const pr = await (await fetch("/api/proposal")).json();
  if (!pr.items || !pr.items.length) { root.append(h("div", { class: "sum" }, h("p", {}, tr("propWait")))); return; }
  const grid = h("div", { class: "cards" });
  pr.items.forEach((it, i) => {
    const note = h("textarea", { rows: 2, placeholder: tr("propNote"), hidden: it.decision !== "change" }); note.value = it.note || "";
    const send = async (d) => { await api("/api/proposal", { i, decision: d, note: note.value }); render(); };
    note.addEventListener("change", () => send("change"));
    grid.append(h("div", { class: "card vote" + (it.decision === "ok" ? " on" : "") },
      it.preview ? h("div", { class: "media" }, h("video", { src: "/proposal/" + it.preview, muted: true, loop: true, playsinline: true, autoplay: true })) : null,
      h("div", { class: "m" }, h("b", {}, it.label || it.step), it.why ? h("small", {}, it.why) : null),
      h("div", { class: "vote3" }, h("button", { class: "da" + (it.decision === "ok" ? " on" : ""), onclick: () => send("ok") }, tr("propOk")),
        h("button", { class: "nu" + (it.decision === "change" ? " on" : ""), onclick: () => { note.hidden = false; send("change"); } }, tr("propChange"))), note));
  });
  root.append(grid);
}
function cardMedia(s, o, fmt) {
  const path = o.fx ? "/fx/" + o.fx : `/ex/${s.id}/${fmt && fmt !== "all" ? fmt.replace(":", "x") + "_" : ""}${o.id}.mp4`;     // C13: the effect's own preview
  if (s.id === "C1" || s.id === "C2") {   // the font steps show the phrase in the font itself
    const fam = { serif: "'Instrument Serif', Georgia, serif", sans: "'Plus Jakarta Sans', system-ui, sans-serif", mono: "'Geist Mono', ui-monospace, monospace", hand: "'Caveat', cursive",
                  instrument_serif: "'Instrument Serif', serif", plus_jakarta: "'Plus Jakarta Sans', sans-serif", fraunces: "'Fraunces', serif", inter: "'Inter', sans-serif", manrope: "'Manrope', sans-serif", caveat: "'Caveat', cursive", geist_mono: "'Geist Mono', monospace", own: "inherit" }[o.id];
    return h("div", { class: "media txt", style: `font-family:${fam};` + (["inter", "manrope", "caveat", "geist_mono", "mono", "hand"].includes(o.id) ? "font-weight:700" : "") }, lang === "ro" ? "Mănâncă moderat, proteine" : "Eat moderately, protein");
  }
  if (s.still) {                                             // a still is enough (the accent): no video
    const m = h("div", { class: "media" }), im = h("img", { src: path.replace(/\.mp4$/, ".jpg"), alt: L(o.label), loading: "lazy" });
    im.addEventListener("error", () => { m.innerHTML = ""; m.append(tr("soon")); }); m.append(im); return m;
  }
  const m = h("div", { class: "media" }); const v = h("video", { src: path, muted: true, loop: true, playsinline: true, autoplay: true, preload: "metadata" });
  v.addEventListener("error", () => { m.innerHTML = ""; m.append(tr("soon")); }); m.append(v); return m;
}
function rCards(s, root) {
  const v = ans(s.id) || {}; const fmts = s.per_format ? formats() : ["all"];
  const showFmt = fmts.length > 1;
  fmts.forEach(fmt => {
    const opts = s.options_by_format ? s.options_by_format[fmt] : s.options; if (!opts) return;
    const cur = v[fmt] = v[fmt] || {};
    if (!s.vote && cur.pick === undefined) { const r = recFor(s.id, fmt)[0], d = (r && opts.find(o => o.id === r.id)) || opts.find(o => o.default); if (d) { cur.pick = d.id; save(s.id, v); } }
    if (s.per_format) root.append(h("div", { class: "fmt" }, `${tr("fmt")} ${fmt}`));
    if (PVS.steps.includes(s.id) && fmt === fmts[0] && PVS.clips.some(c => c.state !== "ready" && c.state !== "none" && c.state !== "error")) root.append(h("p", { class: "help" }, tr("pvNote")));
    if (REC.brand.includes(s.id) && fmt === fmts[0]) root.append(h("p", { class: "help brandnote" }, tr("brand")));
    const wide = fmt === "16:9"; const grid = h("div", { class: "cards" + (wide ? " wide" : "") }); let moreBox = null;
    opts.forEach(o => {
      const card = h("div", { class: "card" + (s.vote ? " vote" : "") + (!s.vote && cur.pick === o.id ? " on" : ""),
        onclick: s.vote ? null : () => { cur.pick = o.id; save(s.id, v); render(); } });
      const rc = recOf(s.id, fmt, o.id);
      const pr = PV[`${s.id}|${fmt}|${o.id}`], media = pr && pr.url && pr.show ? h("div", { class: "media" }, h("video", { src: pr.url, muted: true, loop: true, playsinline: true, autoplay: true })) : cardMedia(s, o, fmt);
      card.append(media, h("div", { class: "m" }, h("b", {}, L(o.label)), o.desc ? h("small", {}, L(o.desc)) : null, rc ? h("small", { class: "why" }, L(rc.why)) : null));
      if (rc) card.append(h("span", { class: "badge" }, tr("rec")));
      const pb = pvButton(s, o, fmt); if (pb) card.append(pb);
      if (s.vote) { const vt = h("div", { class: "vote3" });
        if (!cur.votes) { cur.votes = {}; if (s.vote_default) { opts.forEach(x => { cur.votes[x.id] = s.vote_default; }); save(s.id, v); } }
        VOTE.forEach(k => vt.append(h("button", { class: k + (cur.votes[o.id] === k ? " on" : ""), onclick: () => { cur.votes[o.id] = cur.votes[o.id] === k ? undefined : k; save(s.id, v); render(); } }, tr(k)))); card.append(vt); }
      if (o.more) { moreBox = moreBox || h("div", { class: "cards" + (wide ? " wide" : ""), style: "margin-top:16px", hidden: true }); moreBox.append(card); } else grid.append(card);
    });
    root.append(grid);
    if (moreBox) { const btn = h("button", { class: "more", onclick: () => { moreBox.hidden = !moreBox.hidden; btn.textContent = moreBox.hidden ? tr("more") : tr("less"); } }, tr("more")); root.append(btn, moreBox); }
    if (s.extra) {
      const seg = h("div", { class: "seg" }); const d = s.extra.options.find(o => o.default);
      if (cur.extra === undefined && d) cur.extra = d.id;
      s.extra.options.forEach(o => seg.append(h("button", { class: cur.extra === o.id ? "on" : "", onclick: () => { cur.extra = o.id; save(s.id, v); render(); } }, L(o.label))));
      root.append(h("div", {}, seg));
    }
    if (s.upload_option && cur.pick === s.upload_option) {
      const inp = h("input", { type: "file", accept: ".ttf,.otf", onchange: async () => { const f = inp.files[0]; if (!f) return; await fetch(`/api/upload?kind=font&name=${encodeURIComponent(f.name)}`, { method: "POST", body: f }); cur.own_file = f.name; save(s.id, v); render(); } });
      root.append(h("label", { class: "f", style: "margin-top:18px" }, h("span", {}, tr("own") + (cur.own_file ? ` — ${cur.own_file}` : "")), inp));
    }
  });
  if (s.vote) root.append(h("p", { class: "help", style: "margin-top:22px" }, h("a", { class: "ext", href: "https://hyperframes.heygen.com/catalog", target: "_blank", rel: "noopener" }, tr("catalog") + " ↗")));
}
function summaryText() {
  const a = S.answers, b1 = a.B1 || {}, b3 = a.B3 || {}, b7 = a.B7 || {}, t = a.B6 || {};
  const T = (k, neg, pos) => (t[k] ?? 0) <= -1 ? neg : (t[k] ?? 0) >= 1 ? pos : null;
  const tone = [T("energy", ["calm", "calm"], ["energic", "energetic"]), T("mood", ["serios", "serious"], ["jucăuș", "playful"]), T("visual", ["minimalist", "minimal"], ["bogat vizual", "visually rich"]),
                T("price", ["premium", "premium"], ["accesibil", "accessible"]), T("role", ["expert", "expert"], ["prietenos", "friendly"])].filter(Boolean).map(x => x[lang === "ro" ? 0 : 1]);
  const rows = [[lang === "ro" ? "Ce faci" : "What you do", b1.business], [lang === "ro" ? "Misiune" : "Mission", a.B2], [lang === "ro" ? "Publicul" : "Audience", b3.who],
                [lang === "ro" ? "Problema lor" : "Their problem", b3.problem], [lang === "ro" ? "Ton" : "Tone", tone.join(", ")],
                [lang === "ro" ? "Platforme" : "Platforms", (a.B4 || []).join(", ")], [lang === "ro" ? "Clipuri" : "Videos", [b7.length, b7.pace, b7.density].filter(Boolean).join(" · ")]];
  return rows.filter(r => r[1]);
}
function rSummary(s, root) {
  const rows = summaryText(); const box = h("div", { class: "sum" });
  if (REC.sentence && REC.sentence[lang]) box.append(h("p", { class: "lead" }, REC.sentence[lang]));
  if (!rows.length) box.append(h("p", {}, tr("nothing"))); rows.forEach(([k, v]) => box.append(h("p", {}, h("b", {}, k + ": "), v))); root.append(box);
}
function rFinal(s, root) {
  const out = h("pre", { class: "out", hidden: true });
  const fin = h("button", { class: "big primary", onclick: async () => { const r = await api("/api/finish", {}); out.hidden = false; out.textContent = tr("done") + "\n\n" + r.summary + (r.warnings.length ? "\n\n⚠ " + r.warnings.join("\n⚠ ") : ""); fin.disabled = true; } }, tr("finish"));
  const cp = h("button", { class: "big", onclick: async () => { const t = await (await fetch("/api/copy")).text(); try { await navigator.clipboard.writeText(t); cp.textContent = tr("copied"); } catch (e) { out.hidden = false; out.textContent = t; } } }, tr("copy"));
  root.append(h("div", {}, fin, cp), out,
    h("div", { class: "sum", style: "margin-top:26px" }, h("h3", {}, tr("docH")), h("p", {}, tr("docP")),
      h("div", { style: "display:flex;gap:12px;flex-wrap:wrap;margin-top:12px" }, h("a", { class: "big", href: "/api/document", download: "" }, tr("docMd")), h("a", { class: "big", href: "/api/document.zip", download: "" }, tr("docZip")))));
}
// ================================================================ onboarding v4: the taste (engine/onboard/taste.py)
const U4 = {
  ro: { waiting: "Asistentul pregătește asta. Apare aici singur.", rendering: "se randează pe clipul tău…", queued: "în așteptare…", err: "nu s-a putut randa", noClip: "Lipsește clipul tău: spune-i asistentului.",
        pick: "Aleg asta", mix: "Sau ia părți din două:", axis: { type: "Litere", density: "Densitate", motion: "Mișcare", sound: "Sunet", colour: "Culoare" }, seeMix: "Vezi amestecul", confirm: "Confirm direcția",
        chosen: "Direcția aleasă ✓", builtFrom: "Construită din:", tap: "Atinge cuvântul care contează", hit: "Am ghicit ✓", miss: "N-am ghicit",
        pairOf: (i, n) => `Perechea ${i} din ${n}`, settled: "Am înțeles deja:", doneEye: "Testul e gata.",
        drop: "renunț", elNone: "Încă nu e nimic aici.", elRedo: "Notat. Spune-i asistentului:", elLeft: n => `Mai ai de ales la ${n}.`, keepThese: "Salvează alegerile",
        finish: "Finalizează", finishing: "Se salvează…", notYet: "Mai e un pas înainte: întoarce-te și alege stilul, apoi fă testul ochiului.", dl: "Descarcă stilul tău (.md)",
        savedAll: "Gata, stilul tău e salvat. Poți închide pagina.", nextVideo: "Întoarce-te la asistent și dă-i primul tău video filmat. Dacă mai desenează grafică din capturile tale, ți-o arată separat.",
        scene: { hook: "Începutul", point: "Ideea", example: "Exemplul", ending: "Finalul" },
        kind: { you: "tu", around: "tu, cu ceva mic", room: "text în spatele tău", split: "jumătate de ecran", full: "ecran plin", graphic: "grafică" },
        film: "Videoul tău, cadru cu cadru", tapPhoto: "Atinge o poză ca să o vezi mare.", boardWait: "Desenez pozele pe clipul tău…", drawing: "se desenează…", bigger: "Vezi mai mare",
        moreOpts: "Mai multe opțiuni (sunt deja alese)", listen: "Ascultă", beforeAfter: ["înainte", "după"], rows: ["filmare", "tu"], three: ["intră", "stă", "iese"], yesN: n => n ? (n === 1 ? "o alegere" : `${n} alese`) : "nimic ales", keptN: (n, m) => n === m ? "toate" : n ? `${n} din ${m}` : "niciunul", rec: "✦ recomandat" },
  en: { waiting: "Your assistant is preparing this. It appears here by itself.", rendering: "rendering on your clip…", queued: "waiting…", err: "could not render", noClip: "Your clip is missing: tell your assistant.",
        pick: "I pick this", mix: "Or take parts of two:", axis: { type: "Type", density: "Density", motion: "Motion", sound: "Sound", colour: "Colour" }, seeMix: "See the mix", confirm: "Confirm the direction",
        chosen: "Direction chosen ✓", builtFrom: "Built from:", tap: "Tap the word that matters", hit: "I guessed it ✓", miss: "I guessed wrong",
        pairOf: (i, n) => `Pair ${i} of ${n}`, settled: "Already understood:", doneEye: "The test is done.",
        drop: "drop it", elNone: "Nothing here yet.", elRedo: "Noted. Tell your assistant:", elLeft: n => `${n} left to choose.`, keepThese: "Save my choices",
        finish: "Finish", finishing: "Saving…", notYet: "One step is missing: go back, choose your look, then take the eye test.", dl: "Download your style (.md)",
        savedAll: "Done, your look is saved. You can close this page.", nextVideo: "Go back to your assistant and give it your first filmed video. If it is still drawing graphics from your screenshots, it will show them to you separately.",
        scene: { hook: "The opening", point: "The idea", example: "The example", ending: "The ending" },
        kind: { you: "you", around: "you, something small", room: "text behind you", split: "half a screen", full: "full screen", graphic: "graphic" },
        film: "Your video, shot by shot", tapPhoto: "Tap a photo to see it big.", boardWait: "Drawing the photos on your clip…", drawing: "drawing…", bigger: "See it bigger",
        moreOpts: "More options (already chosen for you)", listen: "Listen", beforeAfter: ["before", "after"], rows: ["footage", "you"], three: ["coming in", "on screen", "going out"], yesN: n => n ? `${n} chosen` : "none chosen", keptN: (n, m) => n === m ? "all of them" : n ? `${n} of ${m}` : "none", rec: "✦ recommended" },
};
const t4 = k => U4[lang][k];
const T = { polls: [], done: false, doc: null, file: null, mix: null };
function stopPolls() { T.polls.forEach(clearTimeout); T.polls = []; }
function poll(fn, ms = 3000) { const here = idx; const tick = async () => { if (idx !== here) return; const again = await fn(); if (again && idx === here) T.polls.push(setTimeout(tick, ms)); }; tick(); }
function setNext(ok) { const b = $("#next"); if (b) { b.disabled = !ok; b.style.opacity = ok ? "" : ".45"; } }
function rFacts(s, root) {
  const g = h("div", { class: "facts" });
  s.asks.forEach(f => {
    const get = () => f.field ? ((ans(f.step) || {})[f.field]) : ans(f.step);
    const put = x => { if (f.field) save(f.step, { ...(ans(f.step) || {}), [f.field]: x }); else save(f.step, x); };
    let el;
    if (f.kind === "line") { el = h("input", { type: "text" }); el.value = get() || ""; el.addEventListener("input", () => put(el.value)); }
    else if (f.kind === "color") { el = h("input", { type: "color" }); el.value = get() || f.default; el.addEventListener("input", () => put(el.value)); }
    else if (f.kind === "text") { el = h("textarea", { rows: 2 }); el.value = get() || ""; el.addEventListener("input", () => put(el.value)); }
    else if (f.kind === "select") { el = h("select"); f.choices.forEach(([k, lab]) => el.append(h("option", { value: k }, lab))); el.value = get() || ""; if (!get()) el.selectedIndex = -1; el.addEventListener("change", () => put(el.value)); }
    else {
      el = h("div", { class: "opts" }); const multi = f.kind === "multi";
      const paint = () => { el.innerHTML = ""; const cur = get() ?? (multi ? [] : null);
        f.options.forEach(o => el.append(h("button", { class: "chip" + ((multi ? cur.includes(o.id) : cur === o.id) ? " on" : ""), onclick: () => {
          if (multi) put(cur.includes(o.id) ? cur.filter(x => x !== o.id) : [...cur, o.id]);
          else if (f.field) put(o.id); else put(o.id);
          paint(); } }, L(o.label)))); };
      paint();
    }
    g.append(h(f.options ? "div" : "label", { class: "f" }, h("span", {}, L(f.label)), el));      // a label would press its first button
  });
  root.append(g);
}
function videoOf(job) {
  if (!job) return h("div", { class: "media" }, t4("noClip"));
  if (job.state === "done") {       // plays at once, silent; the controls turn the sound on
    const v = h("video", { src: job.url, controls: true, loop: true, playsinline: true, autoplay: true, preload: "metadata" }); v.muted = true;
    return h("div", { class: "media" }, v);
  }
  return h("div", { class: "media" }, job.state === "error" ? t4("err") : job.state === "queued" ? t4("queued") : t4("rendering"));
}
async function rDirections(s, root) {
  const box = h("div"); root.append(box); setNext(false);
  let base = null, take = {}, D = null;
  const paint = () => {
    box.innerHTML = "";
    if (!D.ready) { box.append(h("p", { class: "sum" }, t4("waiting"))); return; }
    if (D.choice && base === null) { base = D.choice.base; take = { ...(D.choice.take || {}) }; }
    const cols = h("div", { class: "dirs" });
    D.directions.forEach(x => cols.append(h("div", { class: "card dir" + (base === x.id ? " on" : "") }, videoOf(x.preview),
      h("div", { class: "m" }, h("b", {}, x.name), h("small", {}, t4("builtFrom") + " " + String(x.built_from || "").replace(/^(din|from)\s+/i, "")),
        h("ul", { class: "axes" }, D.axes.map(a => h("li", {}, h("span", {}, t4("axis")[a]), " ", x.axes[a])))),
      h("button", { class: "pv", onclick: () => { base = x.id; take = {}; T.mix = null; paint(); } }, base === x.id ? "✓ " + t4("pick") : t4("pick")))));
    box.append(cols);
    if (base) {
      const tbl = h("table", { class: "mix" }, h("tr", {}, h("th", {}), D.directions.map(x => h("th", {}, x.name))));
      D.axes.forEach(a => tbl.append(h("tr", {}, h("td", {}, t4("axis")[a]), D.directions.map(x => h("td", {}, h("input", { type: "radio", name: "ax_" + a, checked: (take[a] || base) === x.id,
        onchange: () => { if (x.id === base) delete take[a]; else take[a] = x.id; T.mix = null; paint(); } }), " ", x.axes[a])))));
      const mixed = Object.keys(take).length > 0;
      const btns = h("div", { style: "margin-top:14px" });
      if (mixed) btns.append(h("button", { class: "big", onclick: async () => { T.mix = await api("/api/taste/mix", { base, take }); paint(); pollMix(); } }, t4("seeMix")));
      btns.append(h("button", { class: "big primary", onclick: async () => { const r = await api("/api/taste/choose", { base, take }); if (r.ok) { D.choice = { base, take }; paint(); } } }, D.choice && D.choice.base === base && JSON.stringify(D.choice.take || {}) === JSON.stringify(take) ? t4("chosen") : t4("confirm")));
      box.append(h("div", { class: "sum" }, h("p", { class: "lead" }, t4("mix")), tbl, T.mix && mixed ? h("div", { class: "mixv" }, videoOf(T.mix)) : null, btns));
    }
    setNext(!!D.choice);
  };
  const pollMix = () => poll(async () => { if (!T.mix || !T.mix.key) return false; T.mix = { ...T.mix, ...(await (await fetch("/api/full?key=" + T.mix.key)).json()) }; paint(); return T.mix.state !== "done" && T.mix.state !== "error"; });
  let seen = "";      // redraw only when something changed, so a playing video is not restarted every few seconds
  poll(async () => { D = await (await fetch("/api/taste/directions")).json(); const sig = JSON.stringify(D); if (sig !== seen) { seen = sig; paint(); }
    return !D.ready || D.directions.some(x => !x.preview || !["done", "error"].includes(x.preview.state)); }, 4000);
}
async function rEyeTest(s, root) {
  const box = h("div", { class: "eye" }); root.append(box); setNext(false);
  let E = null, shown = 0, shownId = null, after = null;
  const send = async (p, choice) => {
    box.querySelectorAll("button").forEach(b => { b.disabled = true; });      // one click, one choice
    const r = await api("/api/taste/pick", { id: p.id, pick: choice, seconds: (performance.now() - shown) / 1000 });
    if (r.error) return; after = { id: p.id, ...r }; E = await (await fetch("/api/taste/eye")).json(); paint();
  };
  const paint = () => {
    box.innerHTML = "";
    if (!E || !E.ready) { box.append(h("p", { class: "sum" }, t4("waiting"))); return; }
    if (E.done) { box.append(h("div", { class: "score" }, h("p", { class: "big" }, E.score.text[lang] || E.score.text.ro), h("p", { class: "help" }, t4("doneEye")))); setNext(true); return; }
    const p = E.pairs.find(x => x.id === E.current); if (!p) return;
    if (shownId !== p.id) { shownId = p.id; shown = performance.now(); }
    const n = E.picked.length + E.skipped.length + 1;
    box.append(h("p", { class: "kicker" }, t4("pairOf")(n, E.pairs.length) + (after ? " · " + (after.hit ? t4("hit") : t4("miss")) : "")));
    if (p.question) box.append(h("p", { class: "q" }, p.question));
    if (p.kind === "word") {
      box.append(h("p", { class: "help" }, t4("tap")), h("div", { class: "words" }, p.words.map(w => h("button", { class: "chip", onclick: () => send(p, w) }, w))));
    } else {
      const ab = h("div", { class: "ab" + (p.near ? " near" : "") }), seenBoth = ["a", "b"].every(k => ["done", "error"].includes(((p.preview || {})[k] || {}).state));      // no choice before both can be seen
      ["a", "b"].forEach(k => ab.append(h("div", { class: "card side" }, h("button", { class: "big primary", disabled: !seenBoth, onclick: () => send(p, k) }, `${k.toUpperCase()} · ${p[k].label}`),
        photoOf((p.preview || {})[k], p[k].label))));      // the choice above the photo: always on the screen
      box.append(ab);
    }
    if (E.settled.length) box.append(h("p", { class: "help" }, t4("settled") + " " + E.settled.join(", ")));
  };
  let seen = "";
  poll(async () => { E = await (await fetch("/api/taste/eye")).json();
    const p = E.ready && !E.done ? E.pairs.find(x => x.id === E.current) : null;
    const sig = JSON.stringify([E.ready, E.done, E.current, p && p.preview]); if (sig !== seen) { seen = sig; paint(); }
    return !E.done; }, 2000);      // the next pairs are still being drawn while they choose
}
// ---- photos: a tap makes one big (arrows go through the row, Escape or a tap closes it)
function enlarge(urls, i, says) {
  const im = h("img", { alt: "" }), cap = h("p"), box = h("div", { class: "zoomed", role: "dialog", "aria-modal": "true", tabindex: "-1", onclick: () => shut() }, im, cap);
  const show = n => { i = (n + urls.length) % urls.length; im.src = urls[i]; cap.textContent = says ? says[i] : ""; };
  const keys = e => { if (e.key === "Escape") shut(); if (e.key === "ArrowRight") show(i + 1); if (e.key === "ArrowLeft") show(i - 1); };
  const back = document.activeElement, shut = () => { document.removeEventListener("keydown", keys); box.remove(); if (back && back.focus) back.focus(); };
  document.addEventListener("keydown", keys); show(i); document.body.append(box); box.focus();
}
function photoOf(job, says) {                     // one still of a job, or what it is waiting for
  if (!job) return h("div", { class: "media" }, t4("noClip"));
  if (job.state === "done" && job.stills) return h("button", { class: "media shot", "aria-label": t4("bigger"), onclick: () => enlarge(job.stills, 0, [says || ""]) }, h("img", { src: job.stills[0], alt: says || "" }));
  return h("div", { class: "media" }, job.state === "error" ? t4("err") : t4("drawing"));
}
function film(P, D) {                              // the eight photos of their video, in order
  const urls = P.stills.filter(Boolean), says = P.frames.map((f, i) => `${i + 1}. ${t4("scene")[f.role]}: ${t4("kind")[f.kind]}`), list = says.filter((x, i) => P.stills[i]);
  return h("ol", { class: "film" }, P.frames.map((f, i) => h("li", { class: f.draw ? "has" : "" },
    P.stills[i] ? h("button", { class: "shot", "aria-label": says[i], onclick: () => enlarge(urls, urls.indexOf(P.stills[i]), list) }, h("img", { src: P.stills[i], alt: "" }))
      : h("div", { class: "ph" }, P.state === "error" ? t4("err") : t4("drawing")),
    h("small", {}, h("b", {}, i + 1), " ", t4("kind")[f.kind]))));
}
let playing = null;
function hear(urls) {                              // one after another, and only one sound at a time
  if (playing) playing.pause(); const a = new Audio(urls[0]); playing = a; if (urls.length > 1) a.onended = () => { if (playing === a) hear(urls.slice(1)); }; a.play();
}
const has = (pick, [k, v]) => [].concat(pick[k] ?? []).some(x => [].concat(v).includes(x));
const shown = (c, pick) => (!c.only || Object.entries(c.only).every(e => has(pick, e))) && (!c.any || Object.entries(c.any).some(e => has(pick, e)));      // a category that only makes sense with some answers of the others
const chosenN = (c, n) => c.opt_in ? t4("yesN")(n) : t4("keptN")(n, c.options.length);
// ---- their look: the video as photos of their own clip, and every option as a photo. What I recommend is already chosen
async function rBoard(s, root) {
  const strip = h("div", { class: "strip" }), cats = h("div"), more = h("details", { class: "moreopts" }); setNext(false);
  let D = await (await fetch("/api/taste/board")).json();
  if (!D.ready) { const old = await (await fetch("/api/taste/directions")).json(); if (old.ready) return rDirections(s, root); }   // a profile from before the storyboard
  const wait = h("p", { class: "sum" }, t4("waiting")); root.append(wait, strip, cats, more);
  let pick = null, P = null, photos = {}, asked = 0;
  const isOn = (c, o) => c.multi ? (pick[c.id] || []).includes(o.id) : pick[c.id] === o.id;
  const choose = (c, o) => {
    if (c.multi) pick = { ...pick, [c.id]: c.options.map(x => x.id).filter(x => (x === o.id) !== (pick[c.id] || []).includes(x)) };      // a tap takes it out, another brings it back
    else if (pick[c.id] === o.id) return; else pick = { ...pick, [c.id]: o.id };
    paintCats(); load();
  };
  const paintStrip = () => {
    strip.innerHTML = ""; if (!P) { strip.append(h("p", { class: "sum" }, D.preview === undefined ? t4("noClip") : t4("drawing"))); return; }
    strip.classList.toggle("busy", P.state !== "done"); strip.append(h("div", { class: "strip-h" }, h("b", {}, t4("film")), h("small", { role: "status" }, P.state === "error" ? (P.error || t4("err")) : P.state === "done" ? t4("tapPhoto") : t4("boardWait"))), film(P, D));
  };
  const load = async () => {                       // asked again until every photo is there; an older choice stops asking
    const mine = ++asked, r = await api("/api/taste/board/preview", { pick }); if (mine !== asked) return;
    if (r.frames) { if (P && r.state !== "done") r.stills = r.stills.map((u, i) => u || (r.frames[i].kind === P.frames[i].kind ? P.stills[i] : null)); P = r; paintStrip(); if (["done", "error"].includes(r.state)) return; }
    timers.board = setTimeout(() => { if (root.isConnected && strip.isConnected && mine === asked) load(); }, 1500);
  };
  const face = () => (P && P.stills[0]) || null;
  const still = (cid, id) => ((photos[cid] || {})[id] || {}).still || null;
  const img = (u, st) => u ? h("img", { src: u, alt: "", ...(st ? { style: st } : {}) }) : h("span", { class: "ph" }, t4("drawing"));
  const pictures = (c, o) => {
    if (c.show === "extras" && o.photo === "until") return h("span", { class: "pics until" }, img(still("extras", "broll") || face()), h("span", { class: "rows", "aria-hidden": "true" }, t4("rows").map(x => h("span", {}, h("b", {}, x), h("i"), h("i")))));      // both rows are cut at the same place
    if (c.show === "extras" && o.photo === "two") return h("span", { class: "pics two" }, [0, 1].map(i => h("span", { class: "crop", "data-n": t4("beforeAfter")[i] }, img(face(), i ? "filter:url(#deeper)" : ""))));
    if (c.show === "extras" && o.photo === "waves") return h("span", { class: "pics waves", "aria-hidden": "true" }, [0, 1].map(i => h("span", { "data-n": t4("beforeAfter")[i] }, Array.from({ length: 34 }, (_, k) => h("i", { style: `height:${!i && k > 14 && k < 21 ? 4 : 22 + 62 * Math.abs(Math.sin(k * 1.7) * Math.cos(k * 0.6))}%` })))));
    if (["look", "text", "moments", "extras"].includes(c.show)) { const j = (photos[c.id] || {})[o.id]; return h("span", { class: "pics" }, j && j.still ? h("img", { src: j.still, alt: "" }) : h("span", { class: "ph" }, j && j.state === "error" ? t4("err") : t4("drawing"))); }
    if (o.photos) return h("span", { class: "pics" }, o.photos.map(u => h("img", { src: u, alt: "", loading: "lazy" })));
    if (c.show === "tone") { const of = D.categories.find(x => x.id === "surface").options.find(x => x.id === pick.surface); return h("span", { class: "pics" }, ((of || {}).photos || []).filter((u, i) => o.tones.includes(i)).map(u => h("img", { src: u, alt: "", loading: "lazy" }))); }      // the pair they chose just above
    if (c.show === "camera") return h("span", { class: "pics cam" }, o.zoom.map((z, i) => h("span", { class: "crop", "data-n": o.zoom.length > 1 ? t4("beforeAfter")[i] : "" }, face() ? h("img", { src: face(), alt: "", style: `transform:scale(${z === 1 ? 1 : 1 + (z - 1) * 2})` }) : h("span", { class: "ph" }))));
    if (c.show === "amount") return h("span", { class: "holds", "aria-hidden": "true" }, o.holds.map(x => h("i", { class: x ? "on" : "" })));
    return o.swatch ? h("i", { class: "sw", style: `background:${o.swatch}` }) : null;
  };
  const card = (c, o) => h("div", { class: `opt ${c.show}` + (o.near ? " near" : "") + (isOn(c, o) ? " on" : "") },
    h("button", { class: "pick", "aria-pressed": String(isOn(c, o)), onclick: () => choose(c, o) }, pictures(c, o),
      h("span", { class: "t" }, h("b", {}, o.label), o.note ? h("small", {}, o.note) : null, (c.opt_in ? ((D.hint || {})[c.id] || []).includes(o.id) : !c.multi && D.recommend[c.id] === o.id) ? h("em", {}, t4("rec")) : null)),
    (o.hear || []).length ? h("button", { class: "hear", onclick: () => hear(o.hear) }, t4("listen")) : null);
  const paintCats = () => {
    const open = more.open; cats.innerHTML = ""; more.innerHTML = ""; more.append(h("summary", {}, t4("moreOpts"))); more.open = open;
    D.categories.filter(c => shown(c, pick)).forEach(c => (c.more ? more : cats).append(h("section", { class: "cat", "aria-label": c.label },
      h("div", { class: "cat-h" }, h("b", {}, c.label, c.multi ? h("i", {}, " · " + chosenN(c, (pick[c.id] || []).length)) : null), c.what ? h("small", {}, c.what) : null, c.help ? h("small", {}, c.help) : c.why ? h("small", { class: "why" }, "✦ " + c.why) : null), h("div", { class: "optgrid " + c.show }, c.options.map(o => card(c, o))))));
  };
  const optionPhotos = () => poll(async () => {
    if (!cats.isConnected) return false;
    const now = await (await fetch("/api/taste/board/looks")).json(), was = JSON.stringify(photos); photos = now; const all = Object.values(now).flatMap(x => Object.values(x));
    if (JSON.stringify(now) !== was) paintCats();
    return all.some(x => !["done", "error"].includes(x.state));
  }, 3000);
  const start = () => { wait.remove(); pick = { ...(D.choice || D.recommend) }; P = D.preview || null; paintStrip(); paintCats(); load().then(paintCats); optionPhotos();
    T.leave = async () => { const r = await api("/api/taste/board/choose", { pick }); return !!r.ok; }; setNext(true); };      // "Continue" is the choice
  if (D.ready) return start();
  poll(async () => { D = await (await fetch("/api/taste/board")).json(); if (D.ready) start(); return !D.ready; }, 4000);
}
async function rElements(s, root) {      // after the onboarding: the graphics designed from their screenshots: keep, change (with a note) or drop
  if (T.done && T.file) return saved(root);
  const grid = h("div", { class: "cards mine" }), foot = h("div"); root.append(grid, foot); let seen = "";
  const src = it => "/proposal/" + encodeURIComponent(it.photo) + "?v=" + (it.rev || "");
  const said = L(s.tell).replace("{profile}", S.profile || "profiles/<name>");
  const load = async () => {
    const pr = await (await fetch("/api/proposal")).json(), its = pr.skip ? [] : (pr.items || []).map((it, i) => ({ ...it, i })).filter(x => !x.step);
    const change = its.filter(x => x.decision === "change").length, left = its.filter(x => !x.decision).length;
    const sig = JSON.stringify(its.map(x => [x.i, x.rev, x.decision])); if (sig === seen) return change > 0; seen = sig;
    grid.innerHTML = ""; foot.innerHTML = "";
    its.forEach(it => {
      const note = h("textarea", { rows: 2, placeholder: tr("propNote"), hidden: it.decision !== "change" }); note.value = it.note || "";
      const send = async d => { await api("/api/proposal", { i: it.i, decision: d, note: d === "change" ? note.value : "" }); poll(load, 5000); };
      note.addEventListener("change", () => api("/api/proposal", { i: it.i, decision: "change", note: note.value }));
      const b = (d, cls, txt) => h("button", { class: cls + (it.decision === d ? " on" : ""), onclick: () => send(d) }, txt);
      grid.append(h("div", { class: "card vote" + (it.decision === "ok" ? " on" : "") },
        it.photo ? h("button", { class: "shot three", "aria-label": t4("bigger"), onclick: () => enlarge([src(it)], 0, [it.label]) }, h("img", { src: src(it), alt: "" }), h("span", {}, t4("three").map(x => h("small", {}, x)))) : null,
        h("div", { class: "m" }, h("b", {}, it.label), it.why ? h("small", {}, it.why) : null),
        h("div", { class: "vote3" }, b("ok", "da", tr("propOk")), b("change", "poate", tr("propChange")), b("drop", "nu", t4("drop"))), note));
    });
    if (!its.length) foot.append(h("p", { class: "sum" }, t4("elNone")));
    else if (left) foot.append(h("p", { class: "help" }, t4("elLeft")(left)));
    if (change && !left) foot.append(h("div", { class: "tell" }, h("small", {}, t4("elRedo")), h("blockquote", {}, said)));
    if (its.length && !change && !left) foot.append(finishButton(t4("keepThese")));
    return change > 0;
  };
  poll(load, 5000);
}
// ---- done: what they chose, in one look, and Finish
function finishButton(label) {                                          // writes the style; the page stops here
  const out = h("div");
  const fin = h("button", { class: "big primary", onclick: async () => {
    fin.disabled = true; fin.textContent = t4("finishing");
    const x = await api("/api/finish", { v: 4 });
    if (!x.ok) { fin.disabled = false; fin.textContent = label; out.append(h("p", { class: "warn" }, t4("notYet"))); return; }
    T.done = true; T.doc = x.document; T.file = x.file; render();
  } }, label);
  return h("div", { class: "atnext" }, out, fin);      // where "Continue" was on the steps before
}
function saved(root) {
  root.querySelectorAll(":scope > .help, :scope > .q").forEach(x => x.remove());      // nothing left to press
  const box = h("div", { class: "sum" }, h("p", { class: "lead" }, t4("savedAll")), h("p", {}, t4("nextVideo"))); root.append(box); setNext(false);
  if (T.doc) box.append(h("a", { class: "big", style: "display:inline-block;margin-top:12px", href: URL.createObjectURL(new Blob([T.doc], { type: "text/markdown" })), download: T.file ? T.file.split(/[\\/]/).pop() : "style.md" }, t4("dl")));
}
async function rFinish(s, root) {
  if (T.done && T.file) return saved(root);
  const strip = h("div", { class: "strip still" }), list = h("div", { class: "sum" }); root.append(strip, list);
  const st = (await (await fetch("/api/taste/state")).json()).stage.id;
  if (["files", "handoff1", "look", "eyetest"].includes(st)) root.append(h("p", { class: "help warn" }, t4("notYet")));
  else root.append(finishButton(t4("finish")));
  let D = null;
  poll(async () => {
    D = await (await fetch("/api/taste/board")).json(); const P = D.preview; if (P && P.frames) { strip.innerHTML = ""; strip.append(film(P, D)); }
    if (D.choice && !list.childElementCount) D.categories.filter(c => shown(c, D.choice)).forEach(c => { if (c.multi) { const on = c.options.filter(x => (D.choice[c.id] || []).includes(x.id)); list.append(h("p", {}, h("b", {}, c.label + ": "), on.length && (c.opt_in || on.length < c.options.length) ? on.map(x => x.label.toLowerCase()).join(", ") : chosenN(c, on.length))); return; }
      const o = c.options.find(x => x.id === D.choice[c.id]); if (o) list.append(h("p", {}, h("b", {}, c.label + ": "), o.label + (o.note ? ` (${o.note})` : ""))); });
    return !!P && !["done", "error"].includes(P.state);
  }, 2000);
}

async function go(i) {
  idx = Math.max(0, Math.min(steps().length - 1, i)); S.current = steps()[idx].id; api("/api/current", { id: S.current, v: MODE });
  if (steps()[idx].phase === "C" || steps()[idx].type === "summary") await refreshRec(); render();
}

async function boot() {
  DATA = await (await fetch("/api/steps?v=" + MODE)).json(); S = Object.assign(S, await (await fetch("/api/state")).json());
  if (MODE === 4) { await api("/api/taste/start", {}); S.current = S.current4 || "V5"; T.done = !!S.done; }
  lang = ans("A1") || "ro"; document.documentElement.lang = lang;
  idx = Math.max(0, steps().findIndex(s => s.id === S.current)); await refreshRec();
  $("#next").onclick = async () => { const save = T.leave; if (save && !(await save())) return; go(idx + 1); }; $("#back").onclick = () => go(idx - 1);
  await refreshPv(); $("#top").style.display = ""; render();
  setInterval(async () => { const was = PVS.clips.map(c => c.state).join(); await refreshPv(); if (was !== PVS.clips.map(c => c.state).join() && PVS.steps.includes(steps()[idx].id)) render(); }, 3000);
}
boot();
