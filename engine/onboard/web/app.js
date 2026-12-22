// The onboarding page: draws the steps from /api/steps, saves each answer to /api/answer at once.
// `/` is onboarding v4 (three sessions, the taste: engine/onboard/taste.py), `/v3` the v3 page with the example cards. Same script.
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
const groups = () => DATA.phases || DATA.sessions;            // v3: phases A-D; v4: sessions S1-S3
const groupOf = s => s.phase || s.session;
function rail() {
  const r = $("#rail"); r.innerHTML = ""; r.append(h("h1", {}, tr("title")));
  for (const ph of groups()) {
    const box = h("div", { class: "ph" }, h("h2", {}, `${ph.id} · ${L(ph.title)}`));
    steps().forEach((s, i) => { if (groupOf(s) === ph.id) box.append(h("a", { class: (i === idx ? "on " : "") + (answered(s) ? "done" : ""), onclick: () => go(i) }, MODE === 4 ? L(s.title) : `${s.id}  ${L(s.title)}`)); });
    r.append(box);
  }
}
function progress() {                                         // where they are: one bar in parts (the sessions), the step, how many are left
  const all = steps(), n = all.length, left = n - 1 - idx, bar = $("#bar"); bar.innerHTML = "";
  for (const ph of groups()) {
    const at = all.map((s, i) => groupOf(s) === ph.id ? i : -1).filter(i => i >= 0); if (!at.length) continue;
    const done = Math.max(0, Math.min(at.length, idx + 1 - at[0]));
    bar.append(h("div", { class: "part" + (at.includes(idx) ? " on" : done ? " past" : ""), style: `flex:${at.length}` }, h("i", {}, h("u", { style: `width:${(done / at.length) * 100}%` })), h("small", {}, L(ph.title))));
  }
  $("#stepno").textContent = tr("stepOf")(idx + 1, n); $("#left").textContent = tr("stepsLeft")(left);
  bar.setAttribute("aria-valuemin", 1); bar.setAttribute("aria-valuemax", n); bar.setAttribute("aria-valuenow", idx + 1); bar.setAttribute("aria-valuetext", tr("stepOf")(idx + 1, n));
}
const answered = s => ans(s.id) !== undefined && ans(s.id) !== null && ans(s.id) !== "";

// ---------------------------------------------------------------- step renderers
function render() {
  const s = steps()[idx]; const root = $("#step"); root.innerHTML = ""; stopPolls();
  const ph = groups().find(p => p.id === groupOf(s));
  root.append(h("p", { class: "kicker" }, `${ph.id} · ${L(ph.title)}`), h("h2", { class: "t" }, L(s.title)));
  if (MODE === 4 && ph.intro && steps().findIndex(x => groupOf(x) === ph.id) === idx) root.append(h("p", { class: "intro" }, L(ph.intro)));
  if (s.help) root.append(h("p", { class: "help" }, L(s.help)));
  if (s.question) root.append(h("div", { class: "q" }, L(s.question)));
  setNext(true);
  ({ language: rChoice, choice: rChoice, multi: rMulti, text: rText, textarea: rText, fields: rFields, sliders: rSliders, groups: rGroups,
     upload: rUpload, cards: rCards, viral: rViral, stylepath: rStylePath, proposal: rProposal, summary: rSummary, info: () => {}, final: rFinal,
     writing: rWriting, images: rImages, screens: rImages, facts: rFacts, audience: rAudience, board: rBoard, handoff: rHandoff, mirror: rMirror, directions: rDirections,
     eyetest: rEyeTest, elements: rElements, constitution: rConstitution, pilot: rPilot }[s.type] || (() => {}))(s, root);
  $("#back").style.visibility = idx ? "visible" : "hidden";
  const last = idx === steps().length - 1 || s.type === "constitution";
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
  ro: { paste: "Lipește un text scris de tine", ptitle: "Titlu (opțional): ex. newsletter martie", add: "Adaugă textul", words: "cuvinte", have: (n, a, b) => `Ai ${n}. ${b ? `Pune între ${a} și ${b}.` : `Pune cel puțin ${a}.`}`,
        enough: n => `${n} ✓`, links: "Ai și linkuri la clipurile din care sunt? (opțional)", tell: "Spune-i asistentului:", copyTell: "Copiază", copied: "Copiat ✓",
        waiting: "Aștept asistentul…", ready: "Gata ✓ Poți continua.", stage: "Unde suntem:", missing: "Lipsește încă:", kinds: { clip: "clipul", writing: "texte", love: "imagini iubite", dislike: "imagini nesuferite", caption: "capturi cu subtitrări", screenshot: "capturi cu grafică" },
        prepClip: "Clipul tău se pregătește pentru previzualizări (transcriere, decupaj). Durează câteva minute; poți continua.",
        t: "adevărat", f: "fals", c: "adevărat, dar vreau să schimb", why: "Ce ai vrea să schimbi?", ev: "Dovada", conflict: "Astea două se bat cap în cap. Care ești mai mult tu?", both: "amândouă", note: "De ce? (opțional)",
        answered: (a, b) => `${a} din ${b}`, rendering: "se randează pe clipul tău…", queued: "în așteptare…", err: "nu s-a putut randa", noClip: "Încarcă un clip (pasul „Clipul tău”) ca să vezi direcțiile pe tine.",
        pick: "Aleg asta", mix: "Sau ia părți din două:", axis: { type: "Litere", density: "Densitate", motion: "Mișcare", sound: "Sunet", colour: "Culoare" }, seeMix: "Vezi amestecul", confirm: "Confirm direcția",
        chosen: "Direcția aleasă ✓", builtFrom: "Construită din:", more: "Care e mai mult tu?", tap: "Atinge cuvântul care contează", whyQ: "N-am ghicit. De ce ai ales asta? (o frază)", send: "Trimite", skipWhy: "Sari",
        hit: "Am ghicit ✓", miss: "N-am ghicit", pairOf: (i, n) => `Perechea ${i} din ${n}`, settled: "Am înțeles deja:", doneEye: "Gata testul.",
        drop: "renunț", elNone: "Nimic de ales aici: mergi mai departe.", elRedo: "Notat. Când ai ales la toate, spune-i asistentului:", elLeft: n => `Mai ai de ales la ${n}.`,
        consWait: "Constituția apare aici după ce asistentul scrie regulile.", finish: "Finalizează", finishing: "Se scrie…", dl: "Descarcă documentul (.md)", written: "Scris în:",
        pilotDone: "Onboarding-ul e gata. Poți închide pagina.",
        audYes: "Da, asta e afacerea mea", audDone: "Confirmat ✓ Poți continua.", audSave: "Salvează corecturile", audWait: "Asistentul scrie profilul. Apare aici singur.",
        scene: { hook: "Începutul", point: "Ideea", example: "Exemplul", ending: "Finalul" }, play: "▶ Redă cu mișcare și sunet", boardYes: "Ăsta e storyboard-ul meu", boardDone: "Ales ✓ Poți continua.",
        boardWait: "Pregătesc cadrele pe clipul tău…", lookWait: "Îl desenez pe clipul tău…", demo: "▶ Vezi demo", rec: "✦ recomandat" },
  en: { paste: "Paste a text you wrote", ptitle: "Title (optional): e.g. March newsletter", add: "Add the text", words: "words", have: (n, a, b) => `You have ${n}. ${b ? `Add ${a} to ${b}.` : `Add at least ${a}.`}`,
        enough: n => `${n} ✓`, links: "Do you also have links to the videos they come from? (optional)", tell: "Tell your assistant:", copyTell: "Copy", copied: "Copied ✓",
        waiting: "Waiting for the assistant…", ready: "Done ✓ You can continue.", stage: "Where we are:", missing: "Still missing:", kinds: { clip: "your clip", writing: "texts", love: "loved images", dislike: "disliked images", caption: "caption screenshots", screenshot: "graphic screenshots" },
        prepClip: "Your clip is being prepared for the previews (transcript, cutout). It takes a few minutes; you can go on.",
        t: "true", f: "false", c: "true, but I want to change it", why: "What would you change?", ev: "Evidence", conflict: "These two contradict each other. Which is more you?", both: "both", note: "Why? (optional)",
        answered: (a, b) => `${a} of ${b}`, rendering: "rendering on your clip…", queued: "waiting…", err: "could not render", noClip: "Upload a clip (the “Your clip” step) to see the directions on yourself.",
        pick: "I pick this", mix: "Or take parts of two:", axis: { type: "Type", density: "Density", motion: "Motion", sound: "Sound", colour: "Colour" }, seeMix: "See the mix", confirm: "Confirm the direction",
        chosen: "Direction chosen ✓", builtFrom: "Built from:", more: "Which one is more you?", tap: "Tap the word that matters", whyQ: "I guessed wrong. Why did you pick this? (one sentence)", send: "Send", skipWhy: "Skip",
        hit: "I guessed it ✓", miss: "I guessed wrong", pairOf: (i, n) => `Pair ${i} of ${n}`, settled: "Already understood:", doneEye: "The test is done.",
        drop: "drop it", elNone: "Nothing to choose here: go on.", elRedo: "Noted. When you've chosen for all of them, tell your assistant:", elLeft: n => `${n} left to choose.`,
        consWait: "The constitution appears here once your assistant writes the rules.", finish: "Finish", finishing: "Writing…", dl: "Download the document (.md)", written: "Written to:",
        pilotDone: "The onboarding is done. You can close this page.",
        audYes: "Yes, that is my business", audDone: "Confirmed ✓ You can continue.", audSave: "Save my corrections", audWait: "Your assistant is writing the profile. It appears here by itself.",
        scene: { hook: "The opening", point: "The idea", example: "The example", ending: "The ending" }, play: "▶ Play with movement and sound", boardYes: "This is my storyboard", boardDone: "Chosen ✓ You can continue.",
        boardWait: "Drawing the frames on your clip…", lookWait: "Drawing it on your clip…", demo: "▶ Play the demo", rec: "✦ recommended" },
};
const t4 = k => U4[lang][k];
const T = { ev: null, polls: [], done: false, doc: null, file: null, mix: null, eye: null };
function stopPolls() { T.polls.forEach(clearTimeout); T.polls = []; }
function poll(fn, ms = 3000) { const here = idx; const tick = async () => { if (idx !== here) return; const again = await fn(); if (again && idx === here) T.polls.push(setTimeout(tick, ms)); }; tick(); }
function setNext(ok) { const b = $("#next"); if (b) { b.disabled = !ok; b.style.opacity = ok ? "" : ".45"; } }
async function evidence() { T.ev = await (await fetch("/api/taste/evidence")).json(); return T.ev; }
const evOf = kind => ((T.ev || {}).items || []).filter(x => x.kind === kind);
const swatches = pal => h("div", { class: "pal" }, (pal || []).map(([hx]) => h("i", { class: "sw", style: `background:${hx}` })));
function dropZone(accept, onFiles, label) {
  const inp = h("input", { type: "file", accept, multiple: true, hidden: true, onchange: () => onFiles(inp.files) });
  const d = h("div", { class: "drop" }, (label || tr("drop")) + " ", h("a", { href: "#", onclick: e => { e.preventDefault(); inp.click(); } }, tr("choose")), inp);
  ["dragover", "dragenter"].forEach(ev => d.addEventListener(ev, e => { e.preventDefault(); d.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => d.addEventListener(ev, e => { e.preventDefault(); d.classList.remove("over"); }));
  d.addEventListener("drop", e => onFiles(e.dataTransfer.files)); return d;
}
async function uploadAll(kind, fl, prog) {
  const errs = [];
  for (const f of fl) {
    if (prog) prog.textContent = `${f.name}…`;
    const r = await (await fetch(`/api/upload?kind=${kind}&name=${encodeURIComponent(f.name)}`, { method: "POST", body: f })).json();
    if (r.error) errs.push(`${f.name}: ${r.error === "type" ? (r.accept || []).join(" ") : r.error}`);
  }
  if (prog) prog.textContent = errs.join(" · "); return errs;
}
async function delEvidence(kind, name) { await fetch(`/api/upload?kind=${kind}&name=${encodeURIComponent(name)}`, { method: "DELETE" }); }
function countNote(s, n) {
  const ok = n >= (s.min || 0) && (!s.max || n <= s.max);
  return h("p", { class: ok ? "help ok" : "help warn" }, ok ? t4("enough")(n) : t4("have")(n, s.min, s.max));
}
function mark(s, n) { if ((ans(s.id) || {}).n !== n) save(s.id, { n }); }
async function rWriting(s, root) {
  const title = h("input", { type: "text", placeholder: t4("ptitle") }), ta = h("textarea", { rows: 8, placeholder: t4("paste") }), msg = h("p", { class: "help" });
  const add = h("button", { class: "big primary", style: "margin-top:12px", onclick: async () => {
    if (!ta.value.trim()) return; await api("/api/taste/text", { text: ta.value, title: title.value }); ta.value = ""; title.value = ""; paint(); } }, t4("add"));
  const list = h("div", { class: "files" }), note = h("div");
  const paint = async () => {
    await evidence(); const xs = evOf("writing"); list.innerHTML = ""; note.innerHTML = ""; note.append(countNote(s, xs.length)); mark(s, xs.length);
    xs.forEach(x => list.append(h("div", { class: "file" + (x.error ? " bad" : "") }, h("span", {}, h("b", {}, x.id + " "), x.name, " · ", `${x.words || 0} ${t4("words")}`, x.error ? h("small", { class: "err" }, " " + x.error) : null,
      x.excerpt ? h("small", { class: "ex" }, x.excerpt.slice(0, 140) + "…") : null),
      h("button", { onclick: async () => { await delEvidence("writing", x.name); paint(); } }, "✕"))));
  };
  root.append(title, ta, add, h("div", { style: "margin-top:18px" }, dropZone(s.accept, async fl => { await uploadAll("writing", fl, msg); paint(); })), msg, note, list); paint();
}
async function rImages(s, root) {
  const grid = h("div", { class: "thumbs" }), note = h("div"), msg = h("p", { class: "help" });
  const paint = async () => {
    await evidence(); const xs = evOf(s.kind); grid.innerHTML = ""; note.innerHTML = ""; note.append(countNote(s, xs.length)); mark(s, xs.length);
    xs.forEach(x => grid.append(h("div", { class: "thumb" + (s.kind === "dislike" ? " no" : "") }, x.thumb ? h("img", { src: "/" + encodeURI(x.thumb), loading: "lazy" }) : h("div", { class: "ph" }, x.error || "?"),
      h("div", { class: "tm" }, h("b", {}, x.id), swatches((x.measures || {}).palette)), h("button", { class: "x", onclick: async () => { await delEvidence(s.kind, x.name); paint(); } }, "×"))));
  };
  root.append(dropZone(s.accept, async fl => { await uploadAll(s.kind, fl, msg); paint(); }), msg, note, grid); paint();
  if (s.links) {
    const box = h("details", { class: "links" }, h("summary", {}, t4("links"))); root.append(box);
    const v = typeof ans("C0") === "object" && ans("C0") ? ans("C0") : { path: "refs" };
    rVideos("refs", box, v.links || "", (txt, sent) => { v.links = txt; if (!sent) save("C0", { ...v }); else S.answers.C0 = { ...v }; });
  }
}
function rFacts(s, root) {
  const g = h("div", { class: "facts" });
  s.asks.forEach(f => {
    const get = () => f.field ? ((ans(f.step) || {})[f.field]) : ans(f.step);
    const put = x => { if (f.field) save(f.step, { ...(ans(f.step) || {}), [f.field]: x }); else save(f.step, x); };
    let el;
    if (f.kind === "text") { el = h("textarea", { rows: 2 }); el.value = get() || ""; el.addEventListener("input", () => put(el.value)); }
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
    g.append(h("label", { class: "f" }, h("span", {}, L(f.label)), el));
  });
  root.append(g);
}
const ORDER = ["v3", "session1", "handoff1", "session2", "handoff2", "eyetest", "handoff3", "redo", "elements", "finish", "done"];
const AFTER = { handoff1: "session2", handoff2: "eyetest", handoff3: "redo" };
const past = (stage, step) => ORDER.indexOf(stage) >= ORDER.indexOf(AFTER[step]);
function rHandoff(s, root) {
  const said = L(s.tell).replace("{profile}", S.profile || "profiles/<name>");
  const cp = h("button", { class: "chip", onclick: async () => { try { await navigator.clipboard.writeText(said); cp.textContent = t4("copied"); } catch (e) {} } }, t4("copyTell"));
  const st = h("div", { class: "sum" }), extra = h("div");
  root.append(h("div", { class: "tell" }, h("small", {}, t4("tell")), h("blockquote", {}, said), cp), st, extra);
  setNext(false);
  poll(async () => {
    const r = await (await fetch("/api/taste/state")).json(); const ok = past(r.stage.id, s.stage);
    st.innerHTML = ""; st.append(h("p", { class: "lead" }, ok ? t4("ready") : t4("waiting")));
    if (s.stage === "handoff1" && (r.stage.missing || []).length) st.append(h("p", { class: "warn" }, t4("missing") + " " + r.stage.missing.map(([k, n, w]) => `${t4("kinds")[k] || k} ${n}/${w}`).join(", ")));
    extra.innerHTML = ""; if ((r.clips || []).some(c => c.state !== "ready" || (c.window || {}).state !== "ready")) extra.append(h("p", { class: "help" }, t4("prepClip")));
    setNext(ok); return !ok;
  }, 4000);
}
function evView(e) {
  if (e.kind === "image") return h("div", { class: "ev img" }, e.url ? h("img", { src: e.url }) : null, h("small", {}, [e.id, e.note].filter(Boolean).join(" · ")));
  if (e.kind === "quote") return h("div", { class: "ev quote" }, h("q", {}, e.text), h("small", {}, [e.source, e.note].filter(Boolean).join(" · ")));
  if (e.kind === "time") return h("div", { class: "ev time" }, e.url ? h("a", { href: e.url, target: "_blank" }, "▶ " + e.label) : h("b", {}, e.label), h("small", {}, " " + (e.note || "")));
  return h("div", { class: "ev fact" }, h("small", {}, e.text || ""));
}
async function rMirror(s, root) {
  const box = h("div", { class: "mirror" }), foot = h("div"); root.append(box, foot); setNext(false);
  const paint = m => {
    box.innerHTML = "";
    if (!m.ready) { box.append(h("p", { class: "sum" }, t4("waiting"))); return; }
    m.statements.forEach(x => {
      const note = h("textarea", { rows: 2, placeholder: t4("why"), hidden: x.answer !== "change" }); note.value = x.note || "";
      const send = async a => { const r = await api("/api/taste/answer", { id: x.id, answer: a, note: a === "change" ? note.value : "" }); paint(r); };
      note.addEventListener("change", () => send("change"));
      box.append(h("div", { class: "stmt" + (x.answer ? " " + x.answer : "") }, h("p", { class: "st" }, x.text),
        h("details", {}, h("summary", {}, t4("ev") + ` (${x.evidence.length})`), h("div", { class: "evs" }, x.evidence.map(evView))),
        h("div", { class: "tfc" }, [["true", t4("t")], ["false", t4("f")], ["change", t4("c")]].map(([k, lab]) =>
          h("button", { class: k + (x.answer === k ? " on" : ""), onclick: () => { if (k === "change") note.hidden = false; send(k); } }, lab))), note));
    });
    m.conflicts.forEach(c => {
      const nt = h("input", { type: "text", placeholder: t4("note") });
      const keep = async k => paint(await api("/api/taste/settle", { pair: c.pair, keep: k, note: nt.value }));
      box.append(h("div", { class: "sum conflict" }, h("p", { class: "lead" }, t4("conflict")),
        h("div", { class: "opts" }, h("button", { class: "chip", onclick: () => keep(c.pair[0]) }, c.texts[0]), h("button", { class: "chip", onclick: () => keep(c.pair[1]) }, c.texts[1]),
          h("button", { class: "chip", onclick: () => keep("both") }, t4("both"))), nt));
    });
    foot.innerHTML = ""; foot.append(h("p", { class: "help" }, t4("answered")(m.answered, m.total)));
    setNext(m.answered === m.total && !m.conflicts.length);
  };
  poll(async () => { const m = await (await fetch("/api/taste/mirror")).json(); if (!box.querySelector("textarea:focus")) paint(m); return !m.ready; }, 4000);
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
    const r = await api("/api/taste/pick", { id: p.id, pick: choice, seconds: (performance.now() - shown) / 1000 });
    if (r.error) return; after = { id: p.id, ...r }; E = await (await fetch("/api/taste/eye")).json(); paint();
  };
  const paint = () => {
    box.innerHTML = "";
    if (!E || !E.ready) { box.append(h("p", { class: "sum" }, t4("waiting"))); return; }
    if (after && after.ask_why) {
      const ta = h("textarea", { rows: 2 });
      box.append(h("div", { class: "sum" }, h("p", { class: "lead" }, t4("whyQ")), ta, h("div", { style: "margin-top:10px" },
        h("button", { class: "big primary", onclick: async () => { await api("/api/taste/why", { id: after.id, text: ta.value }); after = null; paint(); } }, t4("send")),
        h("button", { class: "big", onclick: () => { after = null; paint(); } }, t4("skipWhy"))))); return;
    }
    if (E.done) { box.append(h("div", { class: "score" }, h("p", { class: "big" }, E.score.text[lang] || E.score.text.ro), h("p", { class: "help" }, t4("doneEye")))); setNext(true); return; }
    const p = E.pairs.find(x => x.id === E.current); if (!p) return;
    if (shownId !== p.id) { shownId = p.id; shown = performance.now(); }
    const n = E.picked.length + E.skipped.length + 1;
    box.append(h("p", { class: "kicker" }, t4("pairOf")(n, E.pairs.length) + (after ? " · " + (after.hit ? t4("hit") : t4("miss")) : "")));
    if (p.question) box.append(h("p", { class: "q" }, p.question));
    if (p.kind === "word") {
      box.append(h("p", { class: "help" }, t4("tap")), h("div", { class: "words" }, p.words.map(w => h("button", { class: "chip", onclick: () => send(p, w) }, w))));
    } else {
      const ab = h("div", { class: "ab" });
      ["a", "b"].forEach(k => ab.append(h("div", { class: "card side" }, videoOf((p.preview || {})[k]), h("div", { class: "m" }, h("b", {}, p[k].label)),
        h("button", { class: "big primary", onclick: () => send(p, k) }, k.toUpperCase()))));
      box.append(ab);
    }
    if (E.settled.length) box.append(h("p", { class: "help" }, t4("settled") + " " + E.settled.join(", ")));
  };
  let seen = "";
  poll(async () => { if (after && after.ask_why) return true; E = await (await fetch("/api/taste/eye")).json();
    const p = E.ready && !E.done ? E.pairs.find(x => x.id === E.current) : null;
    const sig = JSON.stringify([E.ready, E.done, E.current, p && p.preview]); if (sig !== seen) { seen = sig; paint(); }
    return !E.ready || (p && p.kind !== "word" && ["a", "b"].some(k => !((p.preview || {})[k]) || !["done", "error"].includes(p.preview[k].state))); }, 3000);
}
// ---- their audience profile: written by the assistant from the business facts, corrected and confirmed here, before anything is designed
async function rAudience(s, root) {
  const said = L(s.tell).replace("{profile}", S.profile || "profiles/<name>");
  const box = h("div"); root.append(box); setNext(false);
  const paint = D => {
    box.innerHTML = "";
    if (!D.ready) {
      const cp = h("button", { class: "chip", onclick: async () => { try { await navigator.clipboard.writeText(said); cp.textContent = t4("copied"); } catch (e) {} } }, t4("copyTell"));
      box.append(h("div", { class: "tell" }, h("small", {}, t4("tell")), h("blockquote", {}, said), cp), h("div", { class: "sum" }, h("p", { class: "lead" }, t4("audWait")))); return;
    }
    const els = {};
    const g = h("div", { class: "facts" });
    D.fields.forEach(f => { const ta = h("textarea", { rows: f.many ? Math.max(2, f.value.split("\n").length + 1) : 2 }); ta.value = f.value; els[f.id] = ta;
      ta.addEventListener("input", () => { setNext(false); btn.textContent = t4("audYes"); }); g.append(h("label", { class: "f" }, h("span", {}, f.label), ta)); });
    const done = (ans("V15") || {}).confirmed;
    const btn = h("button", { class: "big primary", onclick: async () => {
      const r = await api("/api/taste/audience", { fields: Object.fromEntries(Object.entries(els).map(([k, el]) => [k, el.value])) });
      if (r.ok) { S.answers.V15 = { confirmed: true }; btn.textContent = t4("audDone"); setNext(true); } } }, done ? t4("audDone") : t4("audYes"));
    box.append(g, h("div", { style: "margin-top:18px" }, btn)); setNext(!!done);
  };
  poll(async () => { const D = await (await fetch("/api/taste/audience")).json(); paint(D); return !D.ready; }, 4000);
}
// ---- their storyboard: four scenes on their own clip; the options of every category, and each graphics look as a picture with a demo
async function rBoard(s, root) {
  const frames = h("div", { class: "frames" }), movie = h("div", { class: "mixv" }), cats = h("div"), foot = h("div", { style: "margin-top:20px" });
  setNext(false);
  let D = await (await fetch("/api/taste/board")).json();
  if (!D.ready) { const old = await (await fetch("/api/taste/directions")).json(); if (old.ready) return rDirections(s, root); }   // a profile from before the storyboard
  const wait = h("p", { class: "sum" }, t4("waiting")); root.append(wait, frames, foot, cats, movie);
  let pick = null, cur = null, last = [], looks = {}, tick = 0;
  const demo = h("div", { class: "demo" });
  const stillsOf = id => { const j = (looks[id] || {}).stills; return j && j.state === "done" ? j.stills : null; };
  const lookCard = (c, o) => {
    const st = stillsOf(o.id), j = (looks[o.id] || {}).stills, on = pick[c.id] === o.id;
    const choose = () => { if (pick[c.id] === o.id) return; pick = { ...pick, [c.id]: o.id }; paintCats(); paintFoot(); render(); };
    return h("div", { class: "lookc" + (on ? " on" : "") },
      h("button", { class: "pic", "aria-pressed": String(on), "aria-label": o.label, onclick: choose },
        st ? h("img", { src: st[tick % st.length], "data-look": o.id, alt: "" }) : h("div", { class: "ph" }, j && j.state === "error" ? t4("err") : t4("lookWait"))),
      h("div", { class: "t" }, h("b", {}, o.label), h("small", {}, o.note), D.recommend[c.id] === o.id ? h("em", {}, t4("rec")) : null),
      looks[o.id] ? h("button", { class: "chip", onclick: () => playDemo(o) }, t4("demo")) : null);
  };
  const playDemo = async o => {
    const job = await api("/api/taste/board/demo", { pick: { ...pick, graphics: o.id } }); T.demo = job;
    const show = j => { demo.innerHTML = ""; demo.append(h("b", {}, o.label), videoOf(j)); }; show(job); watch(job, () => (T.demo || {}).key, show); demo.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };
  const pollLooks = () => poll(async () => {
    if (!cats.isConnected) return false;
    const was = JSON.stringify(Object.values(looks).map(x => x.stills.state)); looks = await (await fetch("/api/taste/board/looks")).json();
    if (JSON.stringify(Object.values(looks).map(x => x.stills.state)) !== was) paintCats();
    return Object.values(looks).some(x => !["done", "error"].includes(x.stills.state));
  }, 2500);
  const turn = setInterval(() => {                                     // the pictures go through the four scenes
    if (!root.isConnected) return clearInterval(turn);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    tick++; cats.querySelectorAll("img[data-look]").forEach(i => { const st = stillsOf(i.dataset.look); if (st) i.src = st[tick % st.length]; });
  }, 1800);
  const same = (a, b) => a && b && Object.keys(a).every(k => a[k] === b[k]);
  const paintFrames = () => {
    frames.innerHTML = ""; const busy = !cur || cur.state !== "done";
    if (cur && cur.state === "done") last = cur.stills;
    D.scenes.forEach((sc, i) => frames.append(h("figure", { class: "frame" + (busy ? " busy" : "") },
      last[i] ? h("img", { src: last[i] }) : h("div", { class: "ph" }, cur && cur.state === "error" ? t4("err") : cur ? t4("boardWait") : t4("noClip")),
      h("figcaption", {}, h("b", {}, t4("scene")[sc.role]), " ", sc.title))));
    if (cur && cur.state === "error") frames.append(h("p", { class: "warn" }, cur.error || t4("err")));
  };
  const paintFoot = () => {
    foot.innerHTML = "";
    foot.append(h("button", { class: "big", onclick: play }, t4("play")),
      h("button", { class: "big primary", onclick: async () => { const r = await api("/api/taste/board/choose", { pick }); if (r.ok) { D.choice = { ...pick }; paintFoot(); } } },
        same(pick, D.choice) ? t4("boardDone") : t4("boardYes")));
    setNext(!!D.choice);
  };
  const paintCats = () => {
    cats.innerHTML = "";
    D.categories.forEach(c => cats.append(h("div", { class: "cat" }, h("div", { class: "cat-h" }, h("b", {}, c.label), c.why ? h("small", {}, c.why) : null),
      c.id === "graphics" ? h("div", { class: "looks" }, c.options.map(o => lookCard(c, o))) : null, c.id === "graphics" ? demo : null,
      c.id === "graphics" ? null : h("div", { class: "opts" }, c.options.map(o => h("button", { class: "chip look" + (pick[c.id] === o.id ? " on" : ""), onclick: () => { if (pick[c.id] === o.id) return; pick = { ...pick, [c.id]: o.id }; paintCats(); paintFoot(); render(); } },
        o.swatch ? h("i", { class: "sw", style: `background:${o.swatch}` }) : null, h("span", {}, h("b", {}, o.label), o.note ? h("small", {}, o.note) : null, D.recommend[c.id] === o.id ? h("em", {}, t4("rec")) : null)))))));
  };
  const watch = (job, mine, show) => {
    poll(async () => {
      if (mine() !== job.key) return false;
      const r = await (await fetch("/api/full?key=" + job.key)).json(); if (mine() !== job.key) return false;
      if (r.state !== job.state || r.state === "done") { Object.assign(job, r); show(job); }
      return !["done", "error"].includes(r.state);
    }, 1500);
  };
  const render = async () => {
    const want = JSON.stringify(pick); const job = await api("/api/taste/board/preview", { pick });
    if (want !== JSON.stringify(pick)) return;                       // clicked again meanwhile
    cur = job; movie.innerHTML = ""; T.mix = null; paintFrames(); watch(job, () => cur.key, paintFrames);
  };
  const play = async () => {
    T.mix = await api("/api/taste/board/play", { pick }); const job = T.mix;
    const show = j => { movie.innerHTML = ""; movie.append(videoOf(j)); }; show(job); watch(job, () => (T.mix || {}).key, show); movie.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };
  const start = () => { wait.remove(); pick = { ...(D.choice || D.recommend) }; cur = D.preview || null; paintFrames(); paintFoot(); paintCats(); pollLooks(); if (cur) watch(cur, () => cur.key, paintFrames); };
  if (D.ready) return start();
  poll(async () => { D = await (await fetch("/api/taste/board")).json(); if (D.ready) start(); return !D.ready; }, 4000);
}
function md(text) {      // the little markdown the constitution uses: headings, lists, bold, italics
  const esc = x => x.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const inline = x => esc(x).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/(?<![\p{L}\p{N}])_(.+?)_(?![\p{L}\p{N}])/gu, "<i>$1</i>").replace(/`(.+?)`/g, "<code>$1</code>");
  let out = "", inList = false;
  text.split("\n").forEach(l => {
    if (/^- /.test(l)) { if (!inList) { out += "<ul>"; inList = true; } out += `<li>${inline(l.slice(2))}</li>`; return; }
    if (inList) { out += "</ul>"; inList = false; }
    const m = l.match(/^(#{1,4}) (.*)/); if (m) { out += `<h${m[1].length + 1}>${inline(m[2])}</h${m[1].length + 1}>`; return; }
    if (l.trim()) out += `<p>${inline(l)}</p>`;
  });
  return out + (inList ? "</ul>" : "");
}
async function rElements(s, root) {      // the graphics designed from their screenshots: keep, change (with a note) or drop
  const grid = h("div", { class: "cards" }), foot = h("div"); root.append(grid, foot); setNext(false); let seen = "";
  const said = L(s.tell).replace("{profile}", S.profile || "profiles/<name>");
  const load = async () => {
    const pr = await (await fetch("/api/proposal")).json(), its = pr.skip ? [] : (pr.items || []).map((it, i) => ({ ...it, i })).filter(x => !x.step);
    const st = (await (await fetch("/api/taste/state")).json()).stage.id;
    const change = its.filter(x => x.decision === "change").length, left = its.filter(x => !x.decision).length;
    const sig = JSON.stringify(its.map(x => [x.i, x.rev, x.decision])) + st; if (sig === seen) return change > 0 || !past(st, "handoff3"); seen = sig;
    grid.innerHTML = ""; foot.innerHTML = "";
    if (!past(st, "handoff3")) { foot.append(h("p", { class: "sum" }, t4("waiting"))); return true; }
    its.forEach(it => {
      const note = h("textarea", { rows: 2, placeholder: tr("propNote"), hidden: it.decision !== "change" }); note.value = it.note || "";
      const send = async d => { await api("/api/proposal", { i: it.i, decision: d, note: d === "change" ? note.value : "" }); poll(load, 5000); };
      note.addEventListener("change", () => api("/api/proposal", { i: it.i, decision: "change", note: note.value }));
      const b = (d, cls, txt) => h("button", { class: cls + (it.decision === d ? " on" : ""), onclick: () => send(d) }, txt);
      grid.append(h("div", { class: "card vote" + (it.decision === "ok" ? " on" : "") },
        it.preview ? h("div", { class: "media" }, h("video", { src: "/proposal/" + encodeURIComponent(it.preview) + "?v=" + (it.rev || ""), muted: true, loop: true, playsinline: true, autoplay: true, controls: true })) : null,
        h("div", { class: "m" }, h("b", {}, it.label), it.why ? h("small", {}, it.why) : null),
        h("div", { class: "vote3" }, b("ok", "da", tr("propOk")), b("change", "poate", tr("propChange")), b("drop", "nu", t4("drop"))), note));
    });
    if (!its.length) foot.append(h("p", { class: "sum" }, t4("elNone")));
    else if (left) foot.append(h("p", { class: "help" }, t4("elLeft")(left)));
    if (change && !left) foot.append(h("div", { class: "tell" }, h("small", {}, t4("elRedo")), h("blockquote", {}, said)));
    setNext(!change && !left); return change > 0;
  };
  poll(load, 5000);
}
async function rConstitution(s, root) {
  const box = h("div", { class: "sum cons" }), act = h("div", { style: "margin-top:18px" }), out = h("pre", { class: "out", hidden: true }); root.append(box, act, out);
  poll(async () => {
    const r = await (await fetch("/api/taste/rules")).json(); box.innerHTML = "";
    if (!r.ready) { box.append(h("p", {}, t4("consWait"))); return true; }
    box.innerHTML = md(r.markdown); act.innerHTML = "";
    const fin = h("button", { class: "big primary", onclick: async () => {
      fin.disabled = true; fin.textContent = t4("finishing");
      const x = await api("/api/finish", { v: 4 });
      if (!x.ok) { fin.disabled = false; fin.textContent = t4("finish"); out.hidden = false; out.textContent = JSON.stringify(x, null, 1); return; }
      T.done = true; T.doc = x.document; T.file = x.file; T.warn = x.warnings; go(steps().findIndex(q => q.type === "pilot"));
    } }, t4("finish"));
    act.append(fin); return false;
  }, 5000);
}
function rPilot(s, root) {
  const box = h("div", { class: "sum" }); root.append(box);
  if (T.done) box.append(h("p", { class: "lead" }, t4("pilotDone")));
  if (T.file) box.append(h("p", {}, h("b", {}, t4("written") + " "), h("code", {}, T.file)));
  if (T.doc) { const url = URL.createObjectURL(new Blob([T.doc], { type: "text/markdown" }));
    box.append(h("a", { class: "big primary", href: url, download: T.file ? T.file.split(/[\\/]/).pop() : "identity.md" }, t4("dl"))); }
  if ((T.warn || []).length) box.append(h("pre", { class: "out" }, "⚠ " + T.warn.join("\n⚠ ")));
}

async function go(i) {
  idx = Math.max(0, Math.min(steps().length - 1, i)); S.current = steps()[idx].id; api("/api/current", { id: S.current, v: MODE });
  if (steps()[idx].phase === "C" || steps()[idx].type === "summary") await refreshRec(); render();
}

async function boot() {
  DATA = await (await fetch("/api/steps?v=" + MODE)).json(); S = Object.assign(S, await (await fetch("/api/state")).json());
  if (MODE === 4) { await api("/api/taste/start", {}); S.current = S.current4 || "A1"; T.done = !!S.done; }
  lang = ans("A1") || "ro"; document.documentElement.lang = lang;
  idx = Math.max(0, steps().findIndex(s => s.id === S.current)); await refreshRec();
  $("#next").onclick = () => go(idx + 1); $("#back").onclick = () => go(idx - 1);
  await refreshPv(); $("#top").style.display = ""; render();
  setInterval(async () => { const was = PVS.clips.map(c => c.state).join(); await refreshPv(); if (was !== PVS.clips.map(c => c.state).join() && PVS.steps.includes(steps()[idx].id)) render(); }, 3000);
}
boot();
