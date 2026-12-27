import { api, el, lang, t } from "/static/text.js";

const $ = id => document.getElementById(id);
const me = await api("session");
let docs = [];
let scope = null;
let polling = 0;

$("role").value = me.role;
$("role").setAttribute("aria-label", t.role);
$("question").placeholder = t.ph;
$("question").setAttribute("aria-label", t.ph);
if (matchMedia("(min-width:761px)").matches) $("docbox").open = true;

$("role").addEventListener("change", async event => {
  try {
    await api("session", { json: { role: event.target.value } });
    location.reload();
  } catch (error) { complain(error); }
});

function complain(error) {
  document.querySelector(".toast")?.remove();
  const note = el("div", { className: "toast", role: "alert" }, error.message);
  document.body.append(note);
  setTimeout(() => note.remove(), 7000);
}

// ---------- documents ----------

async function loadDocs() {
  clearTimeout(polling);
  try { docs = await api("documents"); } catch (error) { complain(error); return; }
  if (scope && !docs.some(d => d.id === scope.id)) setScope(null);
  $("doclist").replaceChildren(...docs.map(docRow));
  if (docs.some(d => !["ready", "failed"].includes(d.status))) polling = setTimeout(loadDocs, 1500);
}

function docRow(d) {
  const busy = !["ready", "failed"].includes(d.status);
  let note = t.pages(d.pages) + (d.ocr_pages ? `, ${t.scanned(d.ocr_pages)}` : "");
  if (d.status === "queued") note = t.queued;
  if (d.status === "reading") note = t.reading(d.done, d.total);
  if (d.status === "indexing") note = t.indexing(d.done, d.total);
  if (d.status === "failed") note = t.err[d.error] || t.err.internal;
  return el("li", {},
    el("button", { type: "button", className: "doc", disabled: d.status === "failed",
      onclick: () => { openPage(d, 1); if (d.status === "ready") setScope(d); } },
      el("strong", {}, d.title), el("small", { className: d.status === "failed" ? "err" : "" }, note)),
    d.sample ? null : el("button", { type: "button", className: "x", "aria-label": `${t.remove} ${d.title}`, onclick: async () => {
      try { await api(`documents/${d.id}`, { method: "DELETE" }); await loadDocs(); } catch (error) { complain(error); }
    } }, "×"),
    busy ? el("div", { className: "bar" }, el("i", { style: `width:${d.total ? 100 * d.done / d.total : 0}%` })) : null);
}

function setScope(d) {
  scope = d;
  $("scope").hidden = !d;
  if (d) $("scope").firstElementChild.textContent = `${t.only}: ${d.title}`;
}
$("scope").lastElementChild.addEventListener("click", () => setScope(null));

async function upload(file) {
  if (!file) return;
  if (file.size > 10 * 1024 * 1024) return complain(new Error(t.err.too_big));
  const form = new FormData();
  form.append("file", file);
  try { await api(`documents?private=${$("private").checked}`, { method: "POST", body: form }); await loadDocs(); } catch (error) { complain(error); }
}
$("file").addEventListener("change", event => { upload(event.target.files[0]); event.target.value = ""; });
for (const kind of ["dragover", "dragleave", "drop"]) $("drop").addEventListener(kind, event => {
  event.preventDefault();
  $("drop").classList.toggle("over", kind === "dragover");
  if (kind === "drop") upload(event.dataTransfer.files[0]);
});

// ---------- page viewer ----------

function openPage(d, number, boxes = []) {
  const box = $("viewer");
  const go = n => openPage(d, n);
  const page = el("div", { className: "page" },
    el("img", { src: `/api/documents/${d.id}/pages/${number}.webp`, alt: `${d.title}, ${t.page} ${number}` }),
    boxes.map(([l, top, r, b]) => el("i", { style: `left:${100 * l - .6}%;top:${100 * top - .3}%;width:${100 * (r - l) + 1.2}%;height:${100 * (b - top) + .6}%` })));
  box.replaceChildren(el("header", {},
    el("strong", {}, `${d.title}, ${t.page} ${number} ${t.of} ${d.pages}`),
    el("button", { type: "button", "aria-label": t.prev, disabled: number <= 1, onclick: () => go(number - 1) }, "‹"),
    el("button", { type: "button", "aria-label": t.next, disabled: number >= d.pages, onclick: () => go(number + 1) }, "›"),
    el("button", { type: "button", className: "close", "aria-label": t.close, onclick: () => box.classList.remove("open") }, "×")), page);
  box.classList.add("open");
  if (boxes.length) page.querySelector("img").addEventListener("load", () => {
    box.scrollTo({ top: Math.max(0, Math.min(...boxes.map(b => b[1])) * page.offsetHeight - box.clientHeight / 3) });
  });
}
$("viewer").append(el("p", { className: "empty" }, t.viewEmpty));

// ---------- questions ----------

function hello() {
  $("thread").replaceChildren(el("div", { className: "hello" },
    el("h1", {}, t.hello), el("p", {}, t.helloNote[me.role]),
    el("div", { className: "tries" }, t.tries[me.role].map(q => el("button", { type: "button", onclick: () => askIt(q) }, q)))));
}

$("form").addEventListener("submit", event => {
  event.preventDefault();
  const question = $("question").value.trim();
  if (question.length >= 3) { $("question").value = ""; askIt(question); }
});

let asking = false;
async function askIt(question) {
  if (asking) return;
  asking = true;
  document.querySelector(".hello")?.remove();
  const turn = el("article", { className: "turn" }, el("h2", { className: "q" }, question), el("p", { className: "wait" }, t.wait));
  $("thread").append(turn);
  turn.scrollIntoView({ block: "start" });
  try {
    const reply = await api("ask", { json: { question, document: scope?.id || null } });
    turn.lastElementChild.replaceWith(...answerView(reply));
    const first = reply.body.sources[0];
    if (first && matchMedia("(min-width:1081px)").matches) showSource(first, turn.querySelector(".src"));
  } catch (error) {
    turn.lastElementChild.replaceWith(el("p", { className: "a none" }, error.message));
  }
  asking = false;
  turn.scrollIntoView({ block: "start" });
}

function showSource(s, button) {
  const d = docs.find(x => x.id === s.document);
  if (!d) return;
  for (const other of document.querySelectorAll(".src")) other.setAttribute("aria-pressed", other === button);
  openPage(d, s.page, s.boxes);
}

function answerView({ id, body, trace }) {
  const out = [];
  const buttons = body.sources.map(s => {
    const button = el("button", { type: "button", className: "src", "aria-pressed": "false", title: s.quotes.join("\n") }, `${s.n}. ${s.title}, ${t.page} ${s.page}`);
    button.addEventListener("click", () => showSource(s, button));
    return button;
  });
  if (!body.found) {
    out.push(el("div", { className: "a none" }, el("p", {}, t.none), el("p", { className: "note" }, t.noneNote)));
  } else {
    if (body.mode === "excerpt") out.push(el("p", { className: "note" }, t.excerpt));
    out.push(el("div", { className: "a" }, body.parts.flatMap(part => [part.text,
      ...part.sources.map(n => el("button", { type: "button", className: "cite", title: body.sources[n - 1].quotes.join("\n"), "aria-label": `${body.sources[n - 1].title}, ${t.page} ${body.sources[n - 1].page}`, onclick: () => buttons[n - 1].click() }, String(n)))])));
    out.push(el("div", { className: "srcs" }, buttons));
  }
  const votes = [[1, t.good], [-1, t.bad]].map(([value, label]) => el("button", { type: "button", className: "quiet", "aria-pressed": "false", onclick: async event => {
    const button = event.currentTarget;
    try {
      await api(`answers/${id}/feedback`, { json: { value } });
      for (const vote of votes) vote.setAttribute("aria-pressed", vote === button);
    } catch (error) { complain(error); }
  } }, label));
  out.push(el("div", { className: "after" }, votes), behind(trace));
  return out;
}

function behind(trace) {
  const u = trace.usage;
  return el("details", {}, el("summary", {}, t.behind),
    el("ol", { className: "steps" },
      el("li", {}, t.tSearch(trace.searched, trace.ms.search)),
      el("li", {}, t.tWords(trace.terms.join(", "))),
      el("li", {}, u ? t.tAi(u.model, u.input, u.output, u.usd, (trace.ms.write / 1000).toFixed(1)) : t.tNoAi)),
    el("div", { className: "scroll" }, table("found", t.tCols, trace.passages.map(p => [
      el("td", { title: p.text }, `${p.title}, ${t.page} ${p.page}. ${p.section}`),
      el("td", { className: "n" }, p.by_meaning ? `${p.by_meaning}º` : "–"), el("td", { className: "n" }, p.by_words ? `${p.by_words}º` : "–")]))));
}

function table(name, head, rows) {
  return el("table", { className: name }, el("thead", {}, el("tr", {}, head.map(h => el("th", {}, h)))),
    el("tbody", {}, rows.map(cells => el("tr", {}, cells))));
}

// ---------- acceptance test ----------

async function showTest() {
  const cases = await api("eval");
  const cells = cases.map(() => el("td", {}, "–"));
  const score = el("p", { className: "score", hidden: true });
  const run = el("button", { type: "button", className: "btn", disabled: !me.ai }, t.runAll);
  run.addEventListener("click", async () => {
    run.disabled = true;
    let good = 0;
    for (const cell of cells) cell.replaceChildren("–");
    for (let i = 0; i < cases.length; i++) {
      run.textContent = t.running(i + 1);
      try {
        const r = await api(`eval/${i}`, { method: "POST" });
        good += r.passed;
        cells[i].replaceChildren(el("span", { className: r.passed ? "pass" : "fail" }, r.passed ? t.pass : t.fail),
          el("div", { className: "note" }, r.body.found ? r.body.parts.map(p => p.text).join("") : t.none));
      } catch (error) { complain(error); break; }
      score.hidden = false;
      score.textContent = `${good} / ${i + 1}`;
    }
    run.disabled = false;
    run.textContent = t.runAll;
  });
  $("view-test").replaceChildren(el("div", { className: "wide" }, el("h1", {}, t.testH), el("p", { className: "lead" }, t.testP),
    el("div", { className: "run" }, run, me.ai ? score : el("p", { className: "note" }, t.needAi)),
    table("cases", t.cols, cases.map((c, i) => [
      el("td", {}, c.question, el("div", { className: "note" }, `${t.asRole} ${t[c.role]}`)),
      el("td", {}, c.expect === "refuse" ? t.refuse : `${c.document}, ${t.page} ${c.pages.join(" / ")}`), cells[i]]))));
}

// ---------- log ----------

async function showLog() {
  const items = await api("answers");
  $("view-log").replaceChildren(el("div", { className: "wide" }, el("h1", {}, t.logH), el("p", { className: "lead" }, t.logP),
    items.length ? table("cases", t.lCols, items.map(a => [
      el("td", {}, a.question, behind(a.trace)),
      el("td", {}, a.mode === "excerpt" ? t.passage : a.found ? t.answered : t.notThere, a.feedback ? el("div", { className: "note" }, a.feedback > 0 ? t.good : t.bad) : null),
      el("td", {}, `${((a.trace.ms.search + a.trace.ms.write) / 1000).toFixed(1)} s`),
      el("td", {}, a.trace.usage ? `USD ${a.trace.usage.usd}` : "–")])) : el("p", {}, t.logEmpty)));
}

// ---------- explanation ----------

function showHow() {
  $("view-how").replaceChildren(el("div", { className: "wide" }, el("h1", {}, t.howH), el("p", { className: "lead" }, t.howP),
    el("ol", { className: "flow" }, t.flow.map(([head, text]) => el("li", {}, el("h3", {}, head), el("p", {}, text)))),
    el("section", {}, el("h2", {}, t.cmpH), el("p", { className: "lead" }, t.cmpP),
      table("cases", t.cmpCols, t.cmp.map(([part, ...rest]) => [el("td", {}, el("strong", {}, part)), ...rest.map(c => el("td", {}, c))]))),
    el("p", { style: "margin-top:28px" }, el("a", { className: "btn light", href: "/api/docs" }, t.api))));
}

const views = { ask: null, test: showTest, log: showLog, how: showHow };
async function route() {
  const name = location.hash.slice(1) in views ? location.hash.slice(1) : "ask";
  for (const key of Object.keys(views)) $(`view-${key}`).hidden = key !== name;
  for (const link of document.querySelectorAll(".top nav a")) link.toggleAttribute("aria-current", link.hash === `#${name}`);
  $("viewer").classList.remove("open");
  window.scrollTo(0, 0);
  // Leaving a running test and coming back keeps it on screen.
  if (name === "test" && $("view-test").childElementCount) return;
  try { await views[name]?.(); } catch (error) { complain(error); }
}
addEventListener("hashchange", route);
hello();
await loadDocs();
route();
