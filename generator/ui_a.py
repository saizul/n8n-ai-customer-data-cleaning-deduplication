"""Custom web UIs for the fork-A projects (served by the workflow itself via a GET webhook).
Light Apple-like glass, Inter + Hind Siliguri, responsive, no emoji/icons on buttons.
"""
NOTE_EN = "This public demo runs on free AI models, so accuracy is limited. With paid, better models the output is much better."
NOTE_BN = "নোট: এই ডেমোতে ফ্রি AI মডেল ব্যবহার করা হয়েছে, তাই নির্ভুলতা সীমিত। পেইড ও উন্নত মডেল ব্যবহার করলে আউটপুট অনেক ভালো হবে।"

CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Hind+Siliguri:wght@400;500;600;700&display=swap');
*{box-sizing:border-box}
:root{--ink:#0f1b2d;--ink2:#2b3a52;--mute:#5b6b80;--line:#e3e8f1;--blue:#0071e3;--violet:#5e5ce6;--green:#1f9d55;--amber:#c27c0e;--red:#d93a3f;--card:rgba(255,255,255,.82)}
html,body{margin:0;background:radial-gradient(900px 560px at 8% -10%,rgba(0,113,227,.16),transparent 60%),radial-gradient(820px 540px at 100% 0%,rgba(191,90,242,.14),transparent 60%),radial-gradient(760px 520px at 50% 115%,rgba(48,209,88,.10),transparent 60%),#f3f6fb;color:var(--ink2);font:15px/1.55 'Inter','Hind Siliguri',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;-webkit-font-smoothing:antialiased;min-height:100vh}
a{color:var(--blue)}
.wrap{max-width:1120px;margin:0 auto;padding:34px 20px 60px}
.top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:22px}
.brand{font-weight:700;color:var(--ink);letter-spacing:-.01em;text-decoration:none}
.brand span{color:var(--mute);font-weight:500}
.pill{display:inline-flex;align-items:center;gap:8px;padding:7px 13px;border-radius:999px;background:rgba(0,113,227,.08);color:var(--blue);font:600 11.5px/1 'Inter',sans-serif;letter-spacing:.09em;text-transform:uppercase}
.pill i{width:7px;height:7px;border-radius:50%;background:#30d158;box-shadow:0 0 0 4px rgba(48,209,88,.18)}
h1{margin:6px 0 10px;font-size:clamp(28px,4.2vw,44px);line-height:1.08;letter-spacing:-.035em;color:var(--ink);font-weight:800}
.lead{max-width:760px;color:var(--mute);font-size:16.5px;margin:0}
.bn{margin-top:8px;color:#4a5a70;font-size:14.5px}
.glass{background:var(--card);backdrop-filter:blur(22px) saturate(1.4);-webkit-backdrop-filter:blur(22px) saturate(1.4);border:1px solid rgba(255,255,255,.75);box-shadow:0 1px 0 rgba(255,255,255,.9) inset,0 30px 80px -34px rgba(16,40,90,.30),0 8px 24px -14px rgba(16,40,90,.12);border-radius:26px}
.grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;margin-top:26px}
.grid.one{grid-template-columns:1fr}
.panel{padding:24px}
.panel h2{margin:0 0 4px;font-size:18px;color:var(--ink);letter-spacing:-.015em}
.panel .sub{margin:0 0 14px;color:var(--mute);font-size:13.5px}
label{display:block;font-weight:600;color:#1d2b40;font-size:13.5px;margin:12px 0 6px}
input[type=text],input[type=url],textarea,select{width:100%;border:1px solid #d5ddea;border-radius:14px;background:#fff;color:var(--ink);font:inherit;padding:12px 14px;transition:border-color .2s,box-shadow .2s}
textarea{min-height:150px;resize:vertical;line-height:1.5;font-size:14px}
input:focus,textarea:focus,select:focus{outline:none;border-color:var(--blue);box-shadow:0 0 0 4px rgba(0,113,227,.15)}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.row>*{flex:1}
.btn{appearance:none;border:0;cursor:pointer;border-radius:14px;padding:13px 20px;font:650 15px/1 'Inter',sans-serif;letter-spacing:-.01em;transition:transform .15s,box-shadow .2s,opacity .2s}
.btn.primary{color:#fff;background:linear-gradient(135deg,#0a84ff,#5e5ce6);box-shadow:0 14px 30px -12px rgba(10,132,255,.6),inset 0 1px 0 rgba(255,255,255,.35)}
.btn.primary:hover{transform:translateY(-1px)}
.btn.ghost{background:#fff;color:var(--ink);border:1px solid #d5ddea}
.btn.small{padding:8px 12px;font-size:12.5px;border-radius:10px}
.btn[disabled]{opacity:.55;cursor:wait;transform:none}
.actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}
.cands{display:grid;gap:12px}
.cand{border:1px solid var(--line);border-radius:18px;background:#fff;padding:12px 14px}
.cand .h{display:flex;justify-content:space-between;align-items:center;gap:8px;font-weight:650;color:var(--ink);font-size:14px}
.cand textarea{min-height:110px;margin-top:8px}
.file{font-size:12.5px;color:var(--mute)}
.steps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:18px}
.step{padding:12px 13px;border-radius:16px;background:#fff;border:1px solid var(--line);font-size:12.5px;color:var(--mute);position:relative;overflow:hidden}
.step b{display:block;color:var(--ink);font-size:13px;margin-bottom:2px}
.step.on{border-color:rgba(0,113,227,.45);box-shadow:0 0 0 4px rgba(0,113,227,.10)}
.step.on::after{content:'';position:absolute;left:0;bottom:0;height:3px;width:40%;background:linear-gradient(90deg,#0a84ff,#5e5ce6);animation:bar 1.2s ease-in-out infinite}
.step.done{border-color:rgba(31,157,85,.4)}
.step.done b{color:var(--green)}
@keyframes bar{0%{left:-40%}100%{left:100%}}
.out{margin-top:22px}
.card{background:#fff;border:1px solid var(--line);border-radius:20px;padding:18px 20px;margin:14px 0;box-shadow:0 14px 34px -24px rgba(16,40,90,.3)}
.card h3{margin:0 0 10px;font-size:16.5px;color:var(--ink);letter-spacing:-.01em;display:flex;justify-content:space-between;align-items:center;gap:10px}
.card h4{margin:14px 0 6px;font-size:14px;color:var(--ink)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:18px;padding:14px 16px}
.kpi small{display:block;color:var(--mute);font-size:12px;text-transform:uppercase;letter-spacing:.06em}
.kpi b{font-size:24px;color:var(--ink);letter-spacing:-.02em}
.ringbox{display:flex;align-items:center;gap:16px}
.ring{flex:0 0 auto}
.tag{display:inline-block;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:650;margin:2px 4px 2px 0;background:#eef3fb;color:#24426b}
.tag.g{background:rgba(31,157,85,.12);color:#16733f}.tag.a{background:rgba(194,124,14,.13);color:#8a5600}.tag.r{background:rgba(217,58,63,.12);color:#a3262b}.tag.b{background:rgba(0,113,227,.10);color:#0058b0}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th{text-align:left;font-size:11.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--mute);font-weight:650;padding:9px 10px;background:#f4f7fb}
td{padding:9px 10px;border-top:1px solid #eef2f7;vertical-align:top;color:var(--ink)}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:14px}
.bar{height:8px;border-radius:99px;background:#eef2f7;overflow:hidden;min-width:80px}
.bar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#0a84ff,#5e5ce6)}
.pre{white-space:pre-wrap;background:#f7f9fc;border:1px solid var(--line);border-radius:14px;padding:12px 14px;font-size:13.5px;color:var(--ink)}
ul.clean{margin:6px 0 6px 18px;padding:0}ul.clean li{margin:3px 0}
.err{padding:14px 16px;border-radius:16px;background:#fff3f3;border:1px solid #f3c2c4;color:#8c1d22}
.note{margin-top:22px;padding:14px 16px;border-radius:16px;background:linear-gradient(180deg,#fffaf0,#fff6e0);border:1px solid #f3d995;font-size:13px;color:#6b4e00}
.note b{display:block;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:#b26a00;margin-bottom:4px}
.foot{margin-top:18px;display:flex;gap:10px;flex-wrap:wrap;justify-content:center}
.foot a{padding:10px 16px;border-radius:999px;text-decoration:none;font-weight:600;font-size:14px}
.foot a.p{background:linear-gradient(135deg,#0a84ff,#5e5ce6);color:#fff}.foot a.s{background:#fff;border:1px solid #d5ddea;color:var(--ink)}
.small{font-size:12px;color:#8a97aa;text-align:center;margin-top:14px}
.muted{color:var(--mute)}
@media (max-width:860px){.grid{grid-template-columns:1fr}.steps{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""

COMMON_JS = r"""
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const arr = x => Array.isArray(x) ? x : (x ? [x] : []);
function ring(v, size, label){
  v = Math.max(0, Math.min(100, Math.round(Number(v) || 0))); size = size || 96;
  const r = size / 2 - 8, c = 2 * Math.PI * r, col = v >= 75 ? '#1f9d55' : v >= 55 ? '#0071e3' : v >= 40 ? '#c27c0e' : '#d93a3f';
  return '<svg class="ring" width="' + size + '" height="' + size + '" viewBox="0 0 ' + size + ' ' + size + '"><circle cx="' + size/2 + '" cy="' + size/2 + '" r="' + r + '" fill="none" stroke="#eef2f7" stroke-width="8"/>' +
    '<circle cx="' + size/2 + '" cy="' + size/2 + '" r="' + r + '" fill="none" stroke="' + col + '" stroke-width="8" stroke-linecap="round" stroke-dasharray="' + (c * v / 100) + ' ' + c + '" transform="rotate(-90 ' + size/2 + ' ' + size/2 + ')"/>' +
    '<text x="50%" y="' + (label ? '47%' : '54%') + '" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="' + Math.round(size * .27) + '" fill="#0f1b2d">' + v + '</text>' +
    (label ? '<text x="50%" y="67%" text-anchor="middle" font-family="Inter,sans-serif" font-weight="600" font-size="' + Math.round(size * .11) + '" fill="#5b6b80">' + esc(label) + '</text>' : '') + '</svg>';
}
function bar(v){ v = Math.max(0, Math.min(100, Number(v) || 0)); return '<div class="bar"><i style="width:' + v + '%"></i></div>'; }
function copyText(t, btn){
  const done = () => { const o = btn.textContent; btn.textContent = 'Copied'; setTimeout(() => btn.textContent = o, 1400); };
  if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t).then(done, () => fallback()); } else fallback();
  function fallback(){ const ta = document.createElement('textarea'); ta.value = t; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); done(); } catch (e) {} ta.remove(); }
}
const COPY = {}; let copyN = 0;
function copyBtn(t){ const k = 'c' + (++copyN); COPY[k] = t; return '<button class="btn ghost small" data-copy="' + k + '">Copy</button>'; }
document.addEventListener('click', e => { const b = e.target.closest('[data-copy]'); if (b) copyText(COPY[b.dataset.copy], b); });
let stepTimer = null;
function startSteps(ms){
  const els = [...document.querySelectorAll('.step')]; els.forEach(s => s.className = 'step'); let i = 0; els[0].classList.add('on');
  clearInterval(stepTimer);
  stepTimer = setInterval(() => { if (i < els.length - 1) { els[i].className = 'step done'; i++; els[i].classList.add('on'); } }, ms);
}
function endSteps(ok){ clearInterval(stepTimer); document.querySelectorAll('.step').forEach(s => s.className = ok ? 'step done' : 'step'); }
async function callApi(url, payload){
  const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), 240000);
  try {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal: ctl.signal });
    const txt = await r.text(); let j; try { j = JSON.parse(txt); } catch (e) { throw new Error('The server answered with status ' + r.status + '. Please try again in a minute.'); }
    if (!j.ok) throw new Error(j.error || 'The pipeline failed. Please try again.');
    return j;
  } catch (e) { if (e.name === 'AbortError') throw new Error('This took too long (free AI models can be slow). Please try again.'); throw e; }
  finally { clearTimeout(t); }
}
"""


def page(title, desc, kicker, h1, lead, bn, body, js, canonical):
    return ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>" + title + "</title><meta name=\"description\" content=\"" + desc + "\"><link rel=\"canonical\" href=\"" + canonical + "\">"
            "<meta name=\"robots\" content=\"noindex,follow\"><style>" + CSS + "</style></head><body><div class=\"wrap\">"
            "<div class=\"top\"><a class=\"brand\" href=\"https://saizul.com/ai-automation-projects/\" target=\"_blank\">Saizul Amin <span>· AI automation demos</span></a>"
            "<span class=\"pill\"><i></i>" + kicker + "</span></div>"
            "<h1>" + h1 + "</h1><p class=\"lead\">" + lead + "</p><p class=\"bn\">" + bn + "</p>" + body +
            "<div class=\"note\"><b>Free-model demo</b>" + NOTE_EN + "<br>" + NOTE_BN + "</div>"
            "<div class=\"foot\"><a class=\"p\" href=\"https://saizul.com/ai-automation-projects/\" target=\"_blank\">More live demos</a>"
            "<a class=\"s\" href=\"https://saizul.com/contact/\" target=\"_blank\">Build this for my business</a></div>"
            "<p class=\"small\">Built with self-hosted n8n and free AI models (Groq gpt-oss, OpenRouter :free) by Saizul Amin. Use sample or fake data only. "
            "Every run goes through four connected n8n workflows.</p></div><script>" + COMMON_JS + js + "</script></body></html>")


# ------------------------------------------------------------------ HR
HR_SAMPLE = {
    "job": """Job title: Junior Laravel Developer (full-time, Dhaka office, hybrid)
Company: Demo Software Ltd (fictional)

What you will do:
- Build and maintain Laravel 10/11 web apps and REST APIs for e-commerce clients
- Write MySQL queries and migrations, optimise slow queries
- Integrate payment gateways (bKash, SSLCommerz) and courier APIs
- Work with Vue.js on the front end, use Git and code reviews

Must have:
- 1-3 years of PHP and Laravel experience
- MySQL, REST APIs, Git
- Good written English

Nice to have:
- Vue.js or React, Docker, automated tests (PHPUnit/Pest)
- Experience with payment gateway integration

Salary: competitive. Joining: within 30 days.""",
    "cands": [
        """Tanvir Hasan (fake candidate)
Dhaka | tanvir@example.com | +8801700000001
Summary: PHP developer with 2.5 years building Laravel apps for online shops.
Experience:
- Laravel Developer, ShopNest BD (fictional), Mar 2023 - present: built order and inventory modules in Laravel 10, REST APIs for a Flutter app, integrated bKash tokenized checkout and Pathao courier API, reduced a slow report query from 9s to 0.8s with indexes.
- Junior PHP Developer, WebCraft Agency (fictional), Jun 2022 - Feb 2023: WordPress and plain PHP sites, MySQL.
Skills: PHP 8, Laravel, MySQL, REST API, Vue.js, Git, Docker (basic), PHPUnit (basic)
Education: BSc in CSE, Daffodil International University, 2022
Languages: Bangla (native), English (professional)""",
        """Nusrat Jahan (fake candidate)
Chattogram | nusrat@example.com
Summary: Front-end developer moving to full-stack.
Experience:
- Front-end Developer, PixelHive (fictional), Jan 2024 - present: React and Tailwind dashboards, consumed REST APIs.
- Intern, CodeCamp BD (fictional), Jul 2023 - Dec 2023: HTML, CSS, JavaScript.
Skills: React, JavaScript, TypeScript, Tailwind, Git, basic PHP, basic MySQL
Projects: personal Laravel blog (tutorial project)
Education: BSc in CSE, Chittagong University of Engineering & Technology, 2023""",
        """Rashed Karim (fake candidate)
Dhaka | rashed@example.com
Summary: Senior PHP engineer, 9 years.
Experience:
- Tech Lead, FinEdge (fictional), 2021 - 2022
- Senior Developer, Alpha Soft (fictional), 2019 - 2020
- PHP Developer, Beta IT (fictional), 2018 - 2018
- PHP Developer, Gamma Web (fictional), 2015 - 2017
Skills: PHP, CodeIgniter, Laravel, MySQL, AWS, team leadership
Education: BSc, National University, 2014
Expected salary: very high, available after 90 days notice"""]}

HR_BODY = r"""
<div class="grid">
 <div class="glass panel">
  <h2>1. Job description</h2><p class="sub">Paste the job post. The AI scores every CV against it.</p>
  <label for="job">Job description</label><textarea id="job" style="min-height:330px" placeholder="Job title, responsibilities, must-have and nice-to-have skills"></textarea>
  <div class="row"><div><label for="lang">Email language</label><select id="lang"><option>English</option><option>Bangla</option></select></div>
  <div><label for="mode">Interview mode</label><select id="mode"><option>Google Meet video call</option><option>In-person at the office</option><option>Phone screen</option></select></div></div>
 </div>
 <div class="glass panel">
  <h2>2. Candidate CVs (up to 3)</h2><p class="sub">Paste CV text or load a PDF (text is extracted in your browser). Emails and phone numbers are masked before the AI sees them.</p>
  <div class="cands" id="cands"></div>
  <div class="actions"><button class="btn ghost" id="sample">Load sample data</button><button class="btn ghost" id="clear">Clear</button><button class="btn primary" id="run">Screen candidates</button></div>
 </div>
</div>
<div class="glass panel" style="margin-top:18px">
 <div class="steps">
  <div class="step"><b>Main workflow</b>Validate, mask contact data, rate limit</div>
  <div class="step"><b>SW1 · Parse CV</b>AI turns each CV into a structured profile</div>
  <div class="step"><b>SW2 · Score vs JD</b>AI rubric + rules: gaps, job hopping</div>
  <div class="step"><b>SW3 · Interview plan</b>Questions, slots, invite and decline emails</div>
 </div>
 <div class="out" id="out"><p class="muted" style="margin:6px 0 0">Load the sample data and press <b>Screen candidates</b>. A run takes about 30 to 90 seconds.</p></div>
</div>
"""

HR_JS = r"""
const API = 'https://n8n.saizul.com/webhook/hr-screening-api';
const SAMPLE = __SAMPLE__;
function candBox(i, v){ return '<div class="cand"><div class="h"><span>Candidate ' + 'ABC'[i] + '</span><label class="file" style="margin:0;font-weight:500">Load PDF <input type="file" accept="application/pdf,.txt" data-i="' + i + '" style="width:150px"></label></div><textarea id="cv' + i + '" placeholder="Paste the CV text here">' + esc(v || '') + '</textarea></div>'; }
function draw(vals){ $('#cands').innerHTML = [0, 1, 2].map(i => candBox(i, (vals || [])[i])).join(''); }
draw();
$('#sample').onclick = () => { $('#job').value = SAMPLE.job; draw(SAMPLE.cands); };
$('#clear').onclick = () => { $('#job').value = ''; draw(); $('#out').innerHTML = ''; };
let pdfjs = null;
async function pdfText(file){
  if (file.type !== 'application/pdf') return await file.text();
  if (!pdfjs) { await new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.min.js'; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); pdfjs = window.pdfjsLib; pdfjs.GlobalWorkerOptions.workerSrc = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@3.11.174/build/pdf.worker.min.js'; }
  const doc = await pdfjs.getDocument({ data: await file.arrayBuffer() }).promise; let out = '';
  for (let p = 1; p <= Math.min(doc.numPages, 6); p++) { const pg = await doc.getPage(p); const tc = await pg.getTextContent(); out += tc.items.map(x => x.str).join(' ') + '\n'; }
  return out.trim();
}
document.addEventListener('change', async e => {
  const f = e.target.files && e.target.files[0]; if (!f) return; const ta = $('#cv' + e.target.dataset.i);
  ta.value = 'Reading ' + f.name + ' ...';
  try { ta.value = (await pdfText(f)).slice(0, 12000) || 'No text found in this PDF (scanned image?). Please paste the text.'; } catch (err) { ta.value = 'Could not read this file in the browser. Please paste the CV text.'; }
});
const recCls = r => /strong/i.test(r) ? 'g' : /^yes/i.test(r) ? 'b' : /maybe/i.test(r) ? 'a' : 'r';
function render(j){
  const d = j.result; let h = '';
  h += '<div class="kpis"><div class="kpi"><small>Role</small><b style="font-size:17px">' + esc(d.job_title) + '</b></div><div class="kpi"><small>Candidates screened</small><b>' + d.candidates.length + '</b></div><div class="kpi"><small>Shortlisted</small><b>' + d.shortlist.length + '</b></div><div class="kpi"><small>Pipeline time</small><b>' + esc(d.seconds) + ' s</b></div></div>';
  h += '<div class="card"><h3>Ranked shortlist</h3><div class="tw"><table><tr><th>#</th><th>Candidate</th><th>Score</th><th>Recommendation</th><th>Experience</th><th>Status</th></tr>' +
    d.candidates.map((c, i) => '<tr><td>' + (i + 1) + '</td><td><b>' + esc(c.name) + '</b><br><span class="muted">' + esc(c.headline) + '</span></td><td style="min-width:120px"><b>' + c.score + '</b>/100' + bar(c.score) + '</td><td><span class="tag ' + recCls(c.recommendation) + '">' + esc(c.recommendation) + '</span></td><td>' + esc(c.years) + ' yrs</td><td>' + esc(c.status) + '</td></tr>').join('') + '</table></div>' +
    (arr(d.failed).length ? '<p class="err" style="margin-top:10px">Not processed: ' + d.failed.map(f => esc(f.label + ' (' + f.error + ')')).join('; ') + '</p>' : '') + '</div>';
  for (const c of d.candidates) {
    h += '<div class="card"><div class="ringbox">' + ring(c.score, 104, 'score') + '<div><h3 style="margin:0 0 4px">' + esc(c.name) + ' <span class="tag ' + recCls(c.recommendation) + '">' + esc(c.recommendation) + '</span></h3><div class="muted">' + esc(c.summary) + '</div></div></div>' +
      '<h4>Explainable score (rubric)</h4><div class="tw"><table><tr><th>Criterion</th><th>Points</th><th>Evidence from the CV</th></tr>' + arr(c.rubric).map(r => '<tr><td>' + esc(r.criterion) + '</td><td style="min-width:110px"><b>' + esc(r.points) + '</b> / ' + esc(r.max) + bar(100 * r.points / (r.max || 1)) + '</td><td>' + esc(r.evidence) + '</td></tr>').join('') + '</table></div>' +
      '<h4>Skills</h4>' + arr(c.matched).map(s => '<span class="tag g">' + esc(s) + '</span>').join('') + arr(c.missing).map(s => '<span class="tag r">missing: ' + esc(s) + '</span>').join('') +
      (arr(c.strengths).length ? '<h4>Strengths</h4><ul class="clean">' + c.strengths.map(s => '<li>' + esc(s) + '</li>').join('') + '</ul>' : '') +
      ((arr(c.red_flags).length || arr(c.rule_flags).length) ? '<h4>Red flags</h4>' + arr(c.rule_flags).map(s => '<span class="tag a">rule: ' + esc(s) + '</span>').join('') + '<ul class="clean">' + arr(c.red_flags).map(s => '<li>' + esc(s) + '</li>').join('') + '</ul>' : '') + '</div>';
  }
  const p = d.plan || {};
  for (const iv of arr(p.interviews)) {
    h += '<div class="card"><h3>Interview plan · ' + esc(iv.name) + '</h3><h4>Proposed slots (' + esc(d.mode) + ')</h4>' + arr(iv.slots).map(s => '<span class="tag b">' + esc(s) + '</span>').join('') +
      '<h4>Questions</h4><div class="tw"><table><tr><th>Type</th><th>Question</th><th>What a good answer shows</th></tr>' + arr(iv.questions).map(q => '<tr><td>' + esc(q.type) + '</td><td>' + esc(q.question) + '</td><td>' + esc(q.look_for) + '</td></tr>').join('') + '</table></div>' +
      '<h4 style="display:flex;justify-content:space-between;align-items:center">Invitation email ' + copyBtn('Subject: ' + iv.email_subject + '\n\n' + iv.email_body) + '</h4><div class="pre"><b>Subject:</b> ' + esc(iv.email_subject) + '\n\n' + esc(iv.email_body) + '</div></div>';
  }
  for (const rj of arr(p.declines)) {
    h += '<div class="card"><h3>Polite decline · ' + esc(rj.name) + ' ' + copyBtn('Subject: ' + rj.email_subject + '\n\n' + rj.email_body) + '</h3><div class="pre"><b>Subject:</b> ' + esc(rj.email_subject) + '\n\n' + esc(rj.email_body) + '</div></div>';
  }
  if (p.panel_brief) h += '<div class="card"><h3>Brief for the interview panel ' + copyBtn(p.panel_brief) + '</h3><div class="pre">' + esc(p.panel_brief) + '</div></div>';
  h += '<p class="small">Fairness: the AI is told to ignore name, gender, age, religion, photo and address. A human makes the final decision.</p>';
  $('#out').innerHTML = h;
}
$('#run').onclick = async () => {
  const cvs = [0, 1, 2].map(i => $('#cv' + i).value.trim()).filter(x => x.length > 0);
  if ($('#job').value.trim().length < 80) { $('#out').innerHTML = '<p class="err">Please paste a job description (a few lines at least), or press Load sample data.</p>'; return; }
  if (!cvs.length) { $('#out').innerHTML = '<p class="err">Please paste at least one CV.</p>'; return; }
  const b = $('#run'); b.disabled = true; b.textContent = 'Screening ...'; $('#out').innerHTML = '<p class="muted">Four n8n workflows are working on it. Free AI models can take up to a minute or two.</p>';
  startSteps(9000 * Math.max(1, cvs.length) / 2);
  try { const j = await callApi(API, { job: $('#job').value, cvs, language: $('#lang').value, mode: $('#mode').value }); endSteps(true); render(j); }
  catch (e) { endSteps(false); $('#out').innerHTML = '<p class="err">' + esc(e.message) + '</p>'; }
  finally { b.disabled = false; b.textContent = 'Screen candidates'; }
};
"""


def hr_page():
    import json
    return page("AI Resume Screening & Interview Scheduling · Live n8n Demo",
                "Live n8n demo: AI parses CVs, scores them against the job description with an explainable rubric, flags gaps and plans interviews with ready emails.",
                "Live n8n demo", "AI Resume Screening &amp; Interview Scheduling",
                "Paste a job description and up to three CVs. Four connected n8n workflows parse every CV, score it against the job with an explainable rubric, flag gaps and job hopping, rank the shortlist and write the interview plan, invites and polite declines.",
                "বাংলা: জব ডেসক্রিপশন আর সর্বোচ্চ ৩টি সিভি দিন। AI প্রতিটি সিভি যাচাই করে স্কোর দেবে, শর্টলিস্ট বানাবে এবং ইন্টারভিউয়ের প্রশ্ন ও ইমেইল লিখে দেবে।",
                HR_BODY, HR_JS.replace("__SAMPLE__", json.dumps(HR_SAMPLE)), "https://n8n.saizul.com/webhook/hr-screening")


# ------------------------------------------------------------------ SEO
SEO_BODY = r"""
<div class="glass panel" style="margin-top:26px">
 <div class="row" style="align-items:flex-end">
  <div style="flex:2 1 320px"><label for="url">Page URL to audit</label><input type="url" id="url" placeholder="https://example.com/your-page/"></div>
  <div style="flex:1.4 1 220px"><label for="kw">Target keyword</label><input type="text" id="kw" placeholder="e.g. courier api integration"></div>
  <div style="flex:.8 1 150px"><label for="country">Market</label><select id="country"><option>Bangladesh</option><option>United States</option><option>United Kingdom</option><option>India</option><option>Global</option></select></div>
 </div>
 <div class="actions"><button class="btn ghost" id="sample">Load sample</button><button class="btn primary" id="run">Run SEO audit</button></div>
 <div class="steps">
  <div class="step"><b>Main workflow</b>Validate URL, block private hosts, rate limit</div>
  <div class="step"><b>SW1 · Crawl + on-page</b>Fetch page and robots.txt, 20 rule checks</div>
  <div class="step"><b>SW2 · SERP + intent</b>AI with web search: intent, questions, gaps</div>
  <div class="step"><b>SW3 · Content brief</b>Outline, FAQs, links, prioritised fixes</div>
 </div>
 <div class="out" id="out"><p class="muted" style="margin:6px 0 0">Enter a public page and its main keyword, then press <b>Run SEO audit</b>. A run takes about 30 to 90 seconds.</p></div>
</div>
"""

SEO_JS = r"""
const API = 'https://n8n.saizul.com/webhook/seo-audit-api';
$('#sample').onclick = () => { $('#url').value = 'https://saizul.com/courier-api-integration-bangladesh/'; $('#kw').value = 'courier api integration'; $('#country').value = 'Bangladesh'; };
const st = s => s === 'pass' ? '<span class="tag g">pass</span>' : s === 'warn' ? '<span class="tag a">warn</span>' : '<span class="tag r">fail</span>';
const pc = p => p === 'P1' ? 'r' : p === 'P2' ? 'a' : 'b';
function render(j){
  const d = j.result, o = d.onpage, s = d.serp, b = d.brief; let h = '';
  h += '<div class="card"><div class="ringbox" style="flex-wrap:wrap;gap:22px">' + ring(d.overall, 118, 'overall') + ring(o.score, 96, 'on-page') + ring(s.alignment_score, 96, 'intent fit') +
    '<div style="flex:1 1 260px"><h3 style="margin:0 0 6px">' + esc(o.title || o.final_url) + '</h3><div class="muted" style="word-break:break-all">' + esc(o.url) + '</div><div style="margin-top:8px">' +
    '<span class="tag b">HTTP ' + esc(o.status) + '</span><span class="tag b">' + esc(o.word_count) + ' words</span><span class="tag b">' + esc(o.ms) + ' ms</span><span class="tag b">intent: ' + esc(s.search_intent) + '</span></div><p class="muted" style="margin:8px 0 0">' + esc(b.summary) + '</p></div></div></div>';
  h += '<div class="card"><h3>Prioritised fix list</h3><div class="tw"><table><tr><th>Priority</th><th>Issue</th><th>Fix</th><th>Effort</th></tr>' + arr(b.fix_list).map(f => '<tr><td><span class="tag ' + pc(f.priority) + '">' + esc(f.priority) + '</span></td><td>' + esc(f.issue) + '</td><td>' + esc(f.fix) + '</td><td>' + esc(f.effort) + '</td></tr>').join('') + '</table></div></div>';
  h += '<div class="card"><h3>On-page checks (' + o.checks.filter(c => c.status === 'pass').length + ' of ' + o.checks.length + ' pass)</h3><div class="tw"><table><tr><th>Check</th><th>Result</th><th>Found</th></tr>' + o.checks.map(c => '<tr><td>' + esc(c.name) + '</td><td>' + st(c.status) + '</td><td>' + esc(c.detail) + '</td></tr>').join('') + '</table></div>' +
    '<h4>Headings found</h4><div class="pre">' + arr(o.headings).slice(0, 30).map(x => esc(x)).join('\n') + '</div></div>';
  h += '<div class="card"><h3>Search intent and SERP</h3><p>' + esc(s.intent_explanation) + '</p><h4>Likely SERP features</h4>' + arr(s.serp_features).map(x => '<span class="tag b">' + esc(x) + '</span>').join('') +
    '<h4>How top results win</h4><ul class="clean">' + arr(s.competitor_angles).map(x => '<li><b>' + esc(x.angle) + '</b> ' + esc(x.why) + '</li>').join('') + '</ul>' +
    '<h4>Related keywords</h4>' + arr(s.related_keywords).map(x => '<span class="tag">' + esc(x) + '</span>').join('') + '<h4>Long-tail keywords</h4>' + arr(s.long_tail).map(x => '<span class="tag">' + esc(x) + '</span>').join('') +
    '<h4>Content gaps on this page</h4><ul class="clean">' + arr(s.content_gaps).map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>' +
    (arr(s.sources).length ? '<h4>Sources seen by the search agent</h4><ul class="clean">' + s.sources.map(x => '<li><a href="' + esc(x.uri) + '" target="_blank" rel="noopener">' + esc(x.title) + '</a></li>').join('') + '</ul>' : '<p class="small" style="text-align:left">Web search was not available on this run; intent is the model\'s own analysis.</p>') + '</div>';
  const outline = arr(b.outline).map(x => 'H2: ' + x.h2 + arr(x.h3).map(y => '\n   H3: ' + y).join('') + (x.notes ? '\n   Note: ' + x.notes : '')).join('\n');
  h += '<div class="card"><h3>Content brief ' + copyBtn('Title: ' + b.title + '\nMeta: ' + b.meta + '\nH1: ' + b.h1 + '\nTarget length: ' + b.word_count + ' words\n\n' + outline + '\n\nFAQ\n' + arr(b.faqs).map(f => 'Q: ' + f.q + '\nA: ' + f.a).join('\n')) + '</h3>' +
    '<div class="tw"><table><tr><td style="width:150px" class="muted">SEO title</td><td><b>' + esc(b.title) + '</b> <span class="muted">(' + String(b.title || '').length + ' chars)</span></td></tr><tr><td class="muted">Meta description</td><td>' + esc(b.meta) + ' <span class="muted">(' + String(b.meta || '').length + ' chars)</span></td></tr><tr><td class="muted">H1</td><td>' + esc(b.h1) + '</td></tr><tr><td class="muted">Target length</td><td>' + esc(b.word_count) + ' words · ' + esc(s.recommended_format) + '</td></tr><tr><td class="muted">Schema</td><td>' + esc(b.schema) + '</td></tr></table></div>' +
    '<h4>Outline</h4><div class="pre">' + esc(outline) + '</div><h4>FAQs to answer</h4><div class="tw"><table>' + arr(b.faqs).map(f => '<tr><td style="width:40%"><b>' + esc(f.q) + '</b></td><td>' + esc(f.a) + '</td></tr>').join('') + '</table></div>' +
    '<h4>Internal link ideas</h4><div class="tw"><table><tr><th>Anchor text</th><th>Link to</th><th>Why</th></tr>' + arr(b.internal_links).map(l => '<tr><td>' + esc(l.anchor) + '</td><td style="word-break:break-all">' + esc(l.target) + '</td><td>' + esc(l.why) + '</td></tr>').join('') + '</table></div></div>';
  h += '<p class="small">Pipeline time ' + esc(d.seconds) + ' s. The crawler reads the raw HTML (no JavaScript rendering), like a first-pass search engine fetch.</p>';
  $('#out').innerHTML = h;
}
$('#run').onclick = async () => {
  const url = $('#url').value.trim(), kw = $('#kw').value.trim();
  if (!/^https?:\/\/[^\s]+\.[^\s]+/i.test(url)) { $('#out').innerHTML = '<p class="err">Please enter a full public URL, for example https://example.com/page/</p>'; return; }
  if (kw.length < 2) { $('#out').innerHTML = '<p class="err">Please enter the target keyword.</p>'; return; }
  const b = $('#run'); b.disabled = true; b.textContent = 'Auditing ...'; $('#out').innerHTML = '<p class="muted">Crawling the page and asking the AI agents. Free models can take up to a minute or two.</p>';
  startSteps(14000);
  try { const j = await callApi(API, { url, keyword: kw, country: $('#country').value }); endSteps(true); render(j); }
  catch (e) { endSteps(false); $('#out').innerHTML = '<p class="err">' + esc(e.message) + '</p>'; }
  finally { b.disabled = false; b.textContent = 'Run SEO audit'; }
};
"""


def seo_page():
    return page("AI SEO Audit & Content Brief Pipeline · Live n8n Demo",
                "Live n8n demo: crawl any page, run 20 on-page SEO checks, analyse search intent with an AI search agent and get a content brief with prioritised fixes.",
                "Live n8n demo", "AI SEO Audit &amp; Content Brief Pipeline",
                "Enter a page and the keyword it should rank for. Four connected n8n workflows crawl the page, run 20 on-page checks, study search intent with a web-search AI agent and write a content brief with an outline, FAQs, internal link ideas and a prioritised fix list.",
                "বাংলা: যেকোনো পেজের লিংক আর কিওয়ার্ড দিন। AI পেজটি ক্রল করে SEO সমস্যা খুঁজে বের করবে, সার্চ ইনটেন্ট বিশ্লেষণ করবে এবং কনটেন্ট ব্রিফ ও ফিক্স লিস্ট দেবে।",
                SEO_BODY, SEO_JS, "https://n8n.saizul.com/webhook/seo-audit")
