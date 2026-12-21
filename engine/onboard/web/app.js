// The onboarding page: draws the steps from /api/steps, saves each answer to /api/answer at once.
const UI = {
  ro: { back: "Înapoi", next: "Continuă", finish: "Finalizează", saved: "salvat ✓", saving: "se salvează…", skip: "Sari peste", more: "vezi mai multe", less: "mai puține",
        da: "da", poate: "poate", nu: "niciodată", rec: "recomandat pentru tine", soon: "exemplu în pregătire", drop: "Trage fișierele aici sau",
        choose: "alege fișiere", own: "Încarcă fontul tău (.ttf / .otf)", catalog: "Vezi mai multe efecte (catalogul HyperFrames, 400+)", copy: "Copiază răspunsurile",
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
let PVS = { steps: [], clips: [] }, PV = {}, REC = { rec: {}, brand: [], sentence: {} }, DATA, S = { answers: {}, current: "A1", files: {} }, idx = 0, lang = "ro", timer;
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
function save(id, value) {
  S.answers[id] = value; $("#saved").textContent = tr("saving");
  clearTimeout(timer); timer = setTimeout(async () => { await api("/api/answer", { id, value, current: DATA.steps[idx].id }); $("#saved").textContent = tr("saved"); }, 250);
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
function rail() {
  const r = $("#rail"); r.innerHTML = ""; r.append(h("h1", {}, tr("title")));
  for (const ph of DATA.phases) {
    const box = h("div", { class: "ph" }, h("h2", {}, `${ph.id} · ${L(ph.title)}`));
    steps().forEach((s, i) => { if (s.phase === ph.id) box.append(h("a", { class: (i === idx ? "on " : "") + (answered(s) ? "done" : ""), onclick: () => go(i) }, `${s.id}  ${L(s.title)}`)); });
    r.append(box);
  }
}
const answered = s => ans(s.id) !== undefined && ans(s.id) !== null && ans(s.id) !== "";

// ---------------------------------------------------------------- step renderers
function render() {
  const s = steps()[idx]; const root = $("#step"); root.innerHTML = "";
  const ph = DATA.phases.find(p => p.id === s.phase);
  root.append(h("p", { class: "kicker" }, `${ph.id} · ${L(ph.title)}`), h("h2", { class: "t" }, L(s.title)));
  if (s.help) root.append(h("p", { class: "help" }, L(s.help)));
  if (s.question) root.append(h("div", { class: "q" }, L(s.question)));
  ({ language: rChoice, choice: rChoice, multi: rMulti, text: rText, textarea: rText, fields: rFields, sliders: rSliders, groups: rGroups,
     upload: rUpload, cards: rCards, viral: rViral, stylepath: rStylePath, proposal: rProposal, summary: rSummary, info: () => {}, final: rFinal }[s.type] || (() => {}))(s, root);
  $("#back").style.visibility = idx ? "visible" : "hidden";
  $("#next").textContent = idx === steps().length - 1 ? "" : tr("next"); $("#next").style.display = idx === steps().length - 1 ? "none" : "";
  $("#back").textContent = tr("back"); $("#barfill").style.width = `${(idx / (steps().length - 1)) * 100}%`;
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
  const path = `/ex/${s.id}/${fmt && fmt !== "all" ? fmt.replace(":", "x") + "_" : ""}${o.id}.mp4`;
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
async function go(i) { idx = Math.max(0, Math.min(steps().length - 1, i)); S.current = steps()[idx].id; api("/api/current", { id: S.current }); if (steps()[idx].phase === "C" || steps()[idx].type === "summary") await refreshRec(); render(); }

async function boot() {
  DATA = await (await fetch("/api/steps")).json(); S = Object.assign(S, await (await fetch("/api/state")).json());
  lang = ans("A1") || "ro"; document.documentElement.lang = lang;
  idx = Math.max(0, steps().findIndex(s => s.id === S.current)); await refreshRec();
  $("#next").onclick = () => go(idx + 1); $("#back").onclick = () => go(idx - 1);
  await refreshPv(); $("#top").style.display = ""; render();
  setInterval(async () => { const was = PVS.clips.map(c => c.state).join(); await refreshPv(); if (was !== PVS.clips.map(c => c.state).join() && PVS.steps.includes(steps()[idx].id)) render(); }, 3000);
}
boot();
