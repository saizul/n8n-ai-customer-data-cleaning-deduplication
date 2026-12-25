"""Custom web UI for project P (AI Customer List Cleaner).
Served by the n8n main workflow through Respond to Webhook. Apple-like light glass, responsive, no emoji/icons on buttons."""
import json as _json
from ui_b import page

N8N = "https://n8n.saizul.com"
API = N8N + "/webhook/customer-list-cleaner-api"
REPO = "https://github.com/saizul/n8n-ai-customer-data-cleaning-deduplication"

# used by the workflow (server) and by the page (browser), so both write the same safe CSV
CSV_JS = r"""
const risky = v => v.length > 1 && /^[=+\-@\t\r＝＋－＠]/.test(v) && !/^\+\d{8,15}(?: ext\. \d{1,6})?$/.test(v) && !/^-?\d+(?:\.\d+)?$/.test(v);
const toCsv = (heads, rows) => [heads, ...rows].map(r => r.map(v => { v = String(v ?? ''); return '"' + (risky(v) ? "'" + v : v).replace(/"/g, '""') + '"'; }).join(',')).join('\r\n') + '\r\n';
"""

# the decisions of the person: accepted values and merged pairs. Runs in the browser, tested in tests/engine.test.mjs
MERGE_JS = r"""
function applyDecisions(r, acc, dec) {
  const heads = r.columns.map(c => c.name), rows = r.rows.map(x => ({ row: x.row, cells: x.cells.map((v, i) => acc[x.row + '|' + i] !== undefined ? acc[x.row + '|' + i] : v) })), by = Object.fromEntries(rows.map(x => [x.row, x]));
  const up = {}; rows.forEach(x => { up[x.row] = x.row; }); const root = x => { while (up[x] !== x) x = up[x]; return x; };
  for (const p of r.duplicates) if (dec[p.a + '-' + p.b] === 'merge') { const a = root(p.a), b = root(p.b); if (a !== b) up[Math.max(a, b)] = Math.min(a, b); }
  // two rows that the person keeps apart must not end up in one contact through a third row
  const blocked = {}; for (const p of r.duplicates) if (dec[p.a + '-' + p.b] === 'keep' && root(p.a) === root(p.b)) blocked[root(p.a)] = [p.a, p.b];
  const groups = {}; rows.forEach(x => { (groups[root(x.row)] = groups[root(x.row)] || []).push(x); });
  const open = {}; for (const s of [...r.suggestions, ...r.checks]) if (s.c === undefined || acc[s.row + '|' + s.c] === undefined) open[s.row] = 1;
  const out = [], filled = x => x.cells.filter(Boolean).length; let merged = 0;
  for (const x of rows) { const k = root(x.row), g = groups[k]; if (g.length > 1 && !blocked[k]) { if (x !== g[0]) continue; const main = g.slice().sort((a, b) => filled(b) - filled(a) || a.row - b.row)[0], cells = main.cells.slice(), other = [];
      for (const y of g) if (y !== main) y.cells.forEach((v, i) => { if (!v) return; if (!cells[i]) cells[i] = v; else if (cells[i].toLowerCase() !== v.toLowerCase()) other.push('row ' + y.row + ' ' + heads[i] + ': ' + v); });
      merged += g.length - 1; out.push({ rows: g.map(y => y.row), cells, other: other.join(' | '), open: g.some(y => open[y.row]) }); }
    else out.push({ rows: [x.row], cells: x.cells, other: '', open: !!open[x.row] }); }
  const H = [...heads, 'source_row', 'needs_check', ...(merged ? ['other_values_from_merged_rows'] : [])];
  return { heads: H, out, merged, blocked: Object.values(blocked), table: out.map(o => [...o.cells, o.rows.join(' + '), o.open ? 'yes' : 'no', ...(merged ? [o.other] : [])]) };
}
"""

SAMPLES = [
    {"label": "Messy CRM export", "country": "BD", "order": "ASK", "csv": """Customer,Mob.,E-mail,Org,Since,Town,Remarks
RAHIM UDDIN,01700-000101,rahim.uddin@example.com,Shapla Traders,12/08/2025,Dhaka,Prefers a call after 5 pm
Rahim Uddin,+880 1700 000101,Rahim.Uddin@Example.com,Shapla Traders,2025-08-12,dhaka,
farhana  akter,1700000102,farhana.akter@gmial.com,Padma Foods,25/03/2025,Sylhet,Asked for a price list
Farhana Akhter,,farhana.akter@gmail.com,Padma Foods,,Sylhet,
Md. Karim Hossain,(+88) 01700 000103,karim@example.org,Meghna Tools,3/4/2025,Khulna,
Karim Hosen,+8801700000199,,Meghna Tools,,Khulna,New number
Nusrat Jahan,০১৭০০০০০১০৪,nusrat.jahan@example,Tista Fashion,14 Feb 2025,Rajshahi,
Tanvir Ahmed,01700000105,tanvir@example.net,Jamuna IT,31/02/2025,Dhaka,=HYPERLINK("https://example.com";"open")
Sharmin Sultana,01700000105,sharmin@example.net,,07.09.2025,Dhaka,Wife of Tanvir
"Chowdhury, Imran",0170000,imran.chowdhury@example.com,Surma Travels,2025/11/30,Sylhet,
Oliver Grant,447700900123,oliver.grant@example.co.uk,Northgate Ltd,Nov 5 2025,London,
Maya Lewis,+1 212-555-0147,maya.lewis@example.com,Hudson Crafts,11/27/2025,New York,-
Rina Das,1.7E+09,"rina.das@example.com; rina@example.org",Surma Travels,45931,Sylhet,
N/A,01700-000110,info@example.com,Karnaphuli Agro,5 Jan 25,Chattogram,Main office line"""},
    {"label": "Bangla and English names", "country": "BD", "order": "DMY", "csv": """নাম\tমোবাইল\tইমেইল\tঠিকানা\tযোগদানের তারিখ
রহিম উদ্দিন\t০১৭০০-০০০২০১\trahim201@example.com\tমিরপুর ১০, ঢাকা\t০৫/০৩/২০২৫
Rahim Uddin\t+8801700000201\t\tMirpur 10, Dhaka\t
ফাতেমা বেগম\t০১৭০০০০০২০২\t\tজিন্দাবাজার, সিলেট\t১২ ফেব্রুয়ারি ২০২৫
Fatema Begum\t\tfatema@example.com\tZindabazar, Sylhet\t১২/০২/২০২৫
মোঃ মিজানুর রহমান\t০১৭০০০০০২০৩\tmizan@example.com\tখালিশপুর, খুলনা\t২৫/১২/২০২৪
Mizanur Rahman\t01700000203\tmizan@example.com\tKhalishpur, Khulna\t2024-12-25
জান্নাতুল ফেরদৌস\t০১৭০০০০\t\tনেই\t৩১/০৪/২০২৫
সুমাইয়া ইসলাম\t০১৭০০০০০২০৫\tsumaiya@example,com\tবোয়ালিয়া, রাজশাহী\t০১/০১/২৫
করিম উদ্দিন\t০১৭০০০০০২০৬\tkarim206@example.com\tমিরপুর ১০, ঢাকা\t০৭/০৭/২০২৫"""},
    {"label": "Event sign-ups with unclear dates", "country": "GB", "order": "ASK", "csv": """Given;Family;Reach at;Mailbox;Signed;Tag
Amelia;Stone;07700 900201;amelia.stone@example.com;03/04/2026;newsletter
Amelia;Stone;+44 7700 900201;a.stone@example.org;04/03/2026;vip
JACK;O'NEIL;07700 900202;jack.oneil@gmail.con;25/12/2025;vip
Jack;Oneil;;jack.oneil@gmail.com;12/25/2025;
priya;sharma;+91 98765 43210;priya.sharma@example.in;1st Dec 2025;speaker
Leo;Park;0044 7700 900204;leo.park@example.com;05/05/2026;newsletter
Leona;Park;07700 900205;leona.park@example.com;06/05/26;newsletter
Tom;Baker;07700 900206;tom (at) example.com;13/02/2026;@speaker
T;Baker;07700 900206;tom@example.com;;speaker
Zoe;Hill;07700 9002;zoe.hill@example.com;2026-02-30;"""},
]

EXTRA_CSS = r"""
#out{min-width:0}.card,.tbl{min-width:0;max-width:100%}
#csv{min-height:250px;font:12.5px/1.55 ui-monospace,SFMono-Regular,Menlo,'Hind Siliguri',monospace;white-space:pre;overflow:auto}
.samples{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px}
.fict{margin:0 0 14px;padding:12px 16px;border-radius:14px;background:#fff8e6;border:1px solid #f3d995;color:#6b4e00;font-size:13px;line-height:1.55}
.fb{margin:0 0 12px;padding:10px 14px;border-radius:14px;background:#f1efff;border:1px solid #d9d4fb;color:#3d379b;font-size:13px}
.hd{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}.hd h3{margin:0}
.kpi .v small{font-size:14px;color:var(--mute);font-weight:600}
.qb{display:grid;grid-template-columns:minmax(80px,150px) 1fr 118px;gap:8px 12px;align-items:center;font-size:13px}.qb .t{height:14px;border-radius:7px;background:#eef1f6;overflow:hidden;position:relative}.qb .t i{position:absolute;left:0;top:0;height:100%;background:#a9d3ff}.qb .t i+i{background:linear-gradient(90deg,#0a84ff,#5e5ce6)}.qb b{font-variant-numeric:tabular-nums;font-size:12.5px;color:var(--ink)}
@media(max-width:480px){.qb{grid-template-columns:84px 1fr 96px}}
.cols{display:flex;flex-wrap:wrap;gap:8px}.cols>div{flex:1 1 150px;max-width:220px;padding:9px 11px;border:1px solid var(--line);border-radius:13px}.cols b{display:block;font-size:13px;color:var(--ink);overflow-wrap:anywhere}.cols select{padding:6px 8px;font-size:12.5px;border-radius:9px;margin:5px 0 4px}.cols small{font-size:11.5px;color:var(--mute)}
.pair{border-top:1px solid #eef2f7;padding:13px 0}.pair:first-of-type{border:0;padding-top:4px}.pair .tbl{margin:9px 0 8px}.pair table{font-size:13px}.pair td{white-space:nowrap;max-width:240px;overflow:hidden;text-overflow:ellipsis}.pair td,.pair th{padding:6px 9px}.pair td.eq{background:#eef8f1}.pair .ai{font-size:13px;margin:6px 0;padding:8px 11px;border-radius:11px;background:#f4f2ff;color:#3d379b}
.sc{display:inline-block;min-width:42px;text-align:center;padding:4px 9px;border-radius:9px;font-weight:800;color:#fff;background:#5e5ce6;font-size:13px;margin-right:8px}.sc.b{background:#b8730a}
.dec{display:flex;gap:6px;flex-wrap:wrap;align-items:center}button.on{background:#0f1b2d;color:#fff;border-color:#0f1b2d}
.ln{display:grid;grid-template-columns:62px 1fr auto;gap:10px;padding:10px 0;border-top:1px solid #eef2f7;font-size:13.5px;line-height:1.5;align-items:center}.ln:first-of-type{border:0}.ln code{background:#f3f6fb;border-radius:6px;padding:1px 6px;overflow-wrap:anywhere;color:var(--ink)}@media(max-width:620px){.ln{grid-template-columns:52px 1fr}.ln .dec{grid-column:1/-1}}
#grid td{font-size:12.5px;white-space:nowrap;max-width:230px;overflow:hidden;text-overflow:ellipsis;padding:8px 9px}#grid th{white-space:nowrap}td.ch{background:#eaf4ff}td.su{background:#fff4dc}td.ck{background:#fdecec}td.ac{background:#e6f6ec}
.lg{font-size:12px;color:var(--mute);margin-top:10px}.lg span{margin-right:12px;white-space:nowrap}.lg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.save{padding:18px 20px;border-radius:22px;color:#fff;background:linear-gradient(135deg,#0a84ff,#5e5ce6);box-shadow:0 24px 50px -28px rgba(10,80,200,.8);margin:14px 0}.save b{display:block;font-size:19px;letter-spacing:-.01em}.save p{margin:5px 0 0;font-size:13.5px;opacity:.95;line-height:1.5}.save button{border:0}
.scroll{max-height:360px;overflow:auto}
"""

BODY = r"""<div class="wrap">
<div class="top"><span class="kick">LIVE n8n DEMO · 4 CONNECTED WORKFLOWS</span><span class="brand">by <a href="https://saizul.com/" target="_blank" rel="noopener">Saizul Amin</a></span></div>
<h1>AI Customer List Cleaner</h1>
<p class="lead">Paste a messy contact list. Code cleans names, emails, phone numbers and dates and writes every change to a log. AI helps with unclear column names and borderline duplicates. You decide what is merged.</p>
<p class="bn">এলোমেলো কাস্টমার তালিকা দিন। পরিষ্কার CSV, প্রতিটি পরিবর্তনের হিসাব আর সম্ভাব্য ডুপ্লিকেটের তালিকা পাবেন। কোনো কন্টাক্ট নিজে থেকে মুছবে না।</p>
<div class="fict"><b>Please use made-up contacts only.</b> All sample people, companies and numbers are fictional. The AI gets column headers, shapes such as "Aaa 999" and, for borderline duplicates, the two names, company and city with a masked email and phone. This is a public demo, so do not paste a real customer list.</div>
<div class="flow"><span>CSV list</span><i>→</i><span class="ai">SW1 · Read the file (code) + name the columns (AI)</span><i>→</i><span>SW2 · Clean, log, score duplicates (code)</span><i>→</i><span class="ai">SW3 · Opinion on borderline pairs (AI)</span><i>→</i><span>You accept or reject</span></div>
<div class="grid">
<div class="glass panel">
<label>Samples</label><div class="samples" id="samples"></div>
<label for="csv">Contact list (CSV, first row = headers)</label><textarea id="csv" maxlength="15000" spellcheck="false" wrap="off"></textarea>
<label for="file">Or open a CSV file from your computer</label><input id="file" type="file" accept=".csv,.txt,.tsv,text/csv,text/plain">
<label for="country">Country of phone numbers without a code</label><select id="country"><option value="BD">Bangladesh</option><option value="IN">India</option><option value="GB">United Kingdom</option><option value="US">United States</option><option value="CA">Canada</option><option value="AE">UAE</option><option value="SA">Saudi Arabia</option><option value="SG">Singapore</option><option value="MY">Malaysia</option><option value="AU">Australia</option><option value="PK">Pakistan</option></select>
<label for="order">A date such as 03/04/2026 means</label><select id="order"><option value="ASK">Not sure, ask me each time</option><option value="DMY">Day first (3 April)</option><option value="MDY">Month first (4 March)</option></select>
<div class="hint">Up to 100 contacts, 15 columns and 15,000 characters. Comma, semicolon, tab or | as separator.</div>
<div class="btns"><button id="go" class="primary">Clean the list</button><button id="clear">Clear</button></div>
</div>
<div id="out"><div class="glass empty"><b>Your clean list appears here</b>Pick a sample or paste a list, then press Clean the list.</div></div>
</div>
__FOOT__
</div>"""

JS = CSV_JS + MERGE_JS + r"""
const API = '__API__';
const SAMPLES = __SAMPLES__;
const TY = { full_name: 'Full name', first_name: 'First name', last_name: 'Last name', email: 'Email', phone: 'Phone', company: 'Company', date: 'Date', city: 'City', country: 'Country', address: 'Address', id: 'ID', notes: 'Notes', other: 'Other, keep as is' };
let R = null, acc = {}, dec = {}, skip = {};
$('#samples').innerHTML = SAMPLES.map((s, i) => '<button class="sm" data-i="' + i + '">' + esc(s.label) + '</button>').join('');
const load = i => { const s = SAMPLES[i]; $('#csv').value = s.csv; $('#country').value = s.country; $('#order').value = s.order; $('#file').value = ''; };
document.querySelectorAll('#samples button').forEach(b => b.onclick = () => load(+b.dataset.i)); load(0);
$('#clear').onclick = () => { $('#csv').value = ''; $('#file').value = ''; };
$('#file').onchange = async e => { const f = e.target.files[0]; if (!f) return; if (f.size > 60000) { alert('This file is too large for the demo.'); e.target.value = ''; return; } const t = await f.text(); if (t.includes('\u0000') || /^PK/.test(t)) { alert('This is not a CSV file. In Excel use Save as, CSV UTF-8.'); e.target.value = ''; return; } $('#csv').value = t.replace(/^\uFEFF/, ''); };
async function run(map) {
  const btn = $('#go'); btn.disabled = true; btn.textContent = 'Working…';
  const timer = runSteps(['SW1 · Reading the file', 'SW1 · Naming the columns', 'SW2 · Cleaning every cell', 'SW2 · Comparing all rows', 'SW3 · Looking at borderline pairs']);
  try { const body = { csv: $('#csv').value, country: $('#country').value, date_order: $('#order').value }; if (map) body.map = map; const j = await callApi(API, body); clearInterval(timer); acc = {}; dec = {}; skip = {}; render(j.result); }
  catch (e) { clearInterval(timer); $('#out').innerHTML = '<div class="err">' + esc(e.message) + '</div>'; }
  btn.disabled = false; btn.textContent = 'Clean the list';
}
$('#go').onclick = () => run();
function save(name, text, btn) { const a = document.createElement('a'), u = URL.createObjectURL(new Blob(['\uFEFF' + text], { type: 'text/csv;charset=utf-8' })); a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000); const o = btn.textContent; btn.textContent = 'Saved'; setTimeout(() => { btn.textContent = o; }, 1400); }
const logCsv = () => { const L = R.changes.map(x => [x.row, x.col, x.before, x.after, x.rule, 'changed by code']); for (const s of R.suggestions) { const k = s.row + '|' + s.c; L.push([s.row, s.col, s.before, acc[k] !== undefined ? acc[k] : '', s.rule, acc[k] !== undefined ? 'accepted by you' : skip[k] ? 'kept as it was' : 'open suggestion']); } for (const c of R.checks) L.push([c.row, c.col, c.before, '', c.rule, 'to check']); for (const p of R.duplicates) L.push([p.a + ' and ' + p.b, 'whole row', '', '', 'Duplicate score ' + p.score + ': ' + p.evidence.map(e => e.text).join('. '), { merge: 'merged by you', keep: 'kept apart by you' }[dec[p.a + '-' + p.b]] || 'open']); return toCsv(['row', 'column', 'before', 'after', 'reason', 'status'], L); };
const nl = (n, w) => n + ' ' + w + (n === 1 ? '' : 's');
function pairHtml(p) {
  const A = R.rows.find(x => x.row === p.a), B = R.rows.find(x => x.row === p.b), k = p.a + '-' + p.b;
  return '<div class="pair" data-k="' + k + '"><span class="sc' + (p.band === 'likely' ? '' : ' b') + '">' + p.score + '</span><b>Rows ' + p.a + ' and ' + p.b + '</b> <span class="chip ' + (p.band === 'likely' ? 'pos">Likely the same' : 'mix">Borderline') + '</span><div class="tbl"><table><tr><th>Row</th>' + R.columns.map(c => '<th>' + esc(c.name) + '</th>').join('') + '</tr>' + [A, B].map((r, n) => '<tr><td>' + r.row + '</td>' + r.cells.map((v, i) => '<td class="' + (v && v.toLowerCase() === (n ? A : B).cells[i].toLowerCase() ? 'eq' : '') + '">' + esc(v) + '</td>').join('') + '</tr>').join('') + '</table></div>' +
    '<div>' + p.evidence.map(e => '<span class="chip ' + (e.pts > 0 ? 'pos' : 'neg') + '">' + esc(e.text) + ' ' + (e.pts > 0 ? '+' : '') + e.pts + '</span>').join('') + '</div>' + (p.ai ? '<div class="ai"><b>AI opinion: ' + esc({ same: 'probably the same person', different: 'probably two people', unsure: 'not sure' }[p.ai.verdict]) + '.</b> ' + esc(p.ai.reason) + '</div>' : '') +
    '<div class="dec" style="margin-top:8px"><button class="sm" data-d="merge">Merge</button><button class="sm" data-d="keep">Keep both</button></div></div>';
}
function render(r) {
  R = r; const S = r.summary; let h = '';
  if (arr(r.fallbacks).length) h += '<div class="fb"><b>Rule-based fallback used.</b> ' + esc(r.fallbacks.join(' · ')) + '</div>';
  h += '<div class="kpis" id="kpis"><div class="kpi"><div class="v">' + S.rows_in + '</div><div class="l">Contacts read</div></div><div class="kpi"><div class="v">' + S.cells_changed + ' <small>of ' + S.cells + '</small></div><div class="l">Cells cleaned</div></div><div class="kpi"><div class="v">' + (S.suggestions + S.checks) + '</div><div class="l">Points for you</div></div><div class="kpi"><div class="v">' + r.duplicates.length + '</div><div class="l">Possible duplicates</div></div></div>';
  h += '<div class="save" id="save"><b id="sv"></b><p id="sv2"></p><div class="btns"><button class="sm" id="dl">Download clean CSV</button><button class="sm" id="cp">Copy clean CSV</button><button class="sm" id="dg">Download change log</button></div></div>';
  if (r.quality.length) h += '<div class="card" id="quality"><h3>Usable values <small>before and after, without your decisions</small></h3><div class="qb">' + r.quality.map(q => '<span>' + esc(q.col) + '</span><span class="t"><i style="width:' + 100 * q.after / q.filled + '%"></i><i style="width:' + 100 * q.before / q.filled + '%"></i></span><b>' + q.before + ' → ' + q.after + ' of ' + q.filled + '</b>').join('') + '</div><div class="lg"><span><i style="background:#0a84ff"></i>already fine</span><span><i style="background:#a9d3ff"></i>fixed by code</span><span><i style="background:#eef1f6"></i>needs you</span></div></div>';
  h += '<div class="card" id="cols"><div class="hd"><h3>Columns <small>change one if it is wrong</small></h3><button class="sm" id="re">Clean again with these columns</button></div><div class="cols">' + r.columns.map(c => '<div><b>' + esc(c.name) + '</b><select aria-label="Type of ' + esc(c.name) + '">' + Object.entries(TY).map(([k, l]) => '<option value="' + k + '"' + (k === c.type ? ' selected' : '') + '>' + l + '</option>').join('') + '</select><small>' + (c.by === 'AI' ? 'named by AI, checked by code' : c.by === 'you' ? 'set by you' : c.by === 'not recognised' ? 'not recognised' : c.by === 'empty column' ? 'empty column' : 'known from the ' + esc(c.by)) + '</small></div>').join('') + '</div></div>';
  h += '<div class="card" id="dups"><div class="hd"><h3>Possible duplicates <small>nothing is merged until you say so</small></h3>' + (S.likely_duplicates ? '<button class="sm" id="ml">Merge all likely pairs</button>' : '') + '</div>' + (r.duplicates.map(pairHtml).join('') || '<p class="small muted">No similar contacts found.</p>') + (r.duplicates_hidden ? '<p class="small muted">' + r.duplicates_hidden + ' more pairs with a lower score are not shown.</p>' : '') + '<div class="err" id="blk" style="display:none"></div>' + (r.shared.length ? '<h3 style="margin-top:14px">Shared contact details <small>probably different people</small></h3>' + r.shared.map(s => '<div class="ln" style="grid-template-columns:62px 1fr"><b>' + s.a + ', ' + s.b + '</b><span>' + esc([s.a, s.b].map(n => R.rows.find(x => x.row === n).name || 'no name').join(' and ')) + ': ' + esc(s.text) + '</span></div>').join('') : '') + '</div>';
  h += '<div class="card" id="sug"><div class="hd"><h3>Suggestions and checks <small>not applied yet</small></h3>' + (r.suggestions.some(s => s.options.length === 1) ? '<button class="sm" id="aa">Accept all with one option</button>' : '') + '</div>' + r.suggestions.map((s, n) => '<div class="ln" data-s="' + n + '"><b>Row ' + s.row + '</b><span>' + esc(s.col) + ': <code>' + esc(s.before) + '</code><br><span class="small muted">' + esc(s.rule) + '</span></span><span class="dec">' + s.options.map((o, i) => '<button class="sm" data-o="' + i + '">' + esc(o.value) + '<br><span style="font-weight:500;opacity:.75;font-size:11px">' + esc(o.label) + '</span></button>').join('') + '<button class="sm" data-o="x">Leave it</button></span></div>').join('') +
    r.checks.map(c => '<div class="ln" style="grid-template-columns:62px 1fr"><b>Row ' + c.row + '</b><span>' + esc(c.col) + ': <code>' + esc(c.before) + '</code><br><span class="small muted">' + esc(c.rule) + '</span></span></div>').join('') + (S.suggestions + S.checks ? '' : '<p class="small muted">Nothing to decide.</p>') + '</div>';
  h += '<div class="card" id="grid"><h3>Clean list <small>point at a coloured cell to see the old value</small></h3><div class="tbl scroll" id="gt"></div><div class="lg"><span><i style="background:#cfe6ff"></i>cleaned</span><span><i style="background:#ffe3a6"></i>suggestion open</span><span><i style="background:#f9c9cb"></i>check</span><span><i style="background:#bfe8cd"></i>accepted or filled by you</span></div></div>';
  h += '<div class="card" id="log"><h3>Change log <small>' + nl(r.changes.length, 'cell') + '</small></h3>' + (r.changes.length ? '<div class="tbl scroll"><table><tr><th>Row</th><th>Column</th><th>Before</th><th>After</th><th>Rule</th></tr>' + r.changes.map(c => '<tr><td>' + c.row + '</td><td>' + esc(c.col) + '</td><td style="white-space:pre-wrap">' + esc(c.before) + '</td><td>' + (esc(c.after) || '<i class="muted">empty</i>') + '</td><td>' + esc(c.rule) + '</td></tr>').join('') + '</table></div>' : '<p class="small muted">Nothing had to be changed.</p>') + (r.protected.length ? '<p class="small muted">' + nl(r.protected.length, 'cell') + ' could start a formula in a spreadsheet (row ' + esc(r.protected.map(p => p.row).join(', ')) + '). The CSV gets a leading apostrophe there.</p>' : '') + '</div>';
  h += '<p class="small muted">' + esc(r.file.separator[0].toUpperCase() + r.file.separator.slice(1)) + ' separated · engine: ' + esc(arr(r.models).join(', ') || 'code only, no AI needed') + ' · processed in ' + esc(r.seconds) + ' s' + (r.guard.refused_columns ? ' · ' + nl(r.guard.refused_columns, 'AI column name') + ' refused because the content does not fit' : '') + (r.guard.removed_reasons ? ' · ' + nl(r.guard.removed_reasons, 'AI reason') + ' removed by the check' : '') + '.</p>';
  $('#out').innerHTML = h;
  $('#re').onclick = () => run([...document.querySelectorAll('#cols select')].map(s => s.value));
  document.querySelectorAll('#dups .pair button').forEach(b => b.onclick = () => { const k = b.closest('.pair').dataset.k; dec[k] = dec[k] === b.dataset.d ? '' : b.dataset.d; paint(); });
  if ($('#ml')) $('#ml').onclick = () => { r.duplicates.forEach(p => { const k = p.a + '-' + p.b; if (p.band === 'likely' && !dec[k]) dec[k] = 'merge'; }); paint(); };
  document.querySelectorAll('#sug [data-s] button').forEach(b => b.onclick = () => { const s = r.suggestions[+b.closest('[data-s]').dataset.s], k = s.row + '|' + s.c; if (b.dataset.o === 'x') { delete acc[k]; skip[k] = !skip[k]; } else { const v = s.options[+b.dataset.o].value; skip[k] = false; if (acc[k] === v) delete acc[k]; else acc[k] = v; } paint(); });
  if ($('#aa')) $('#aa').onclick = () => { r.suggestions.forEach(s => { const k = s.row + '|' + s.c; if (s.options.length === 1 && !skip[k]) acc[k] = s.options[0].value; }); paint(); };
  $('#dl').onclick = e => { const a = applyDecisions(R, acc, dec); save('clean-contacts.csv', toCsv(a.heads, a.table), e.target); }; $('#cp').onclick = e => { const a = applyDecisions(R, acc, dec); copyText(toCsv(a.heads, a.table), e.target); }; $('#dg').onclick = e => save('change-log.csv', logCsv(), e.target);
  paint();
}
function paint() {
  const a = applyDecisions(R, acc, dec), cell = {}; for (const c of R.changes) cell[c.row + '|' + c.c] = ['ch', 'Before: ' + (c.before || 'empty') + ' · ' + c.rule]; for (const c of R.checks) if (c.c !== undefined) cell[c.row + '|' + c.c] = ['ck', c.rule]; for (const s of R.suggestions) { const k = s.row + '|' + s.c; cell[k] = acc[k] !== undefined ? ['ac', 'Before: ' + s.before + ' · accepted by you'] : ['su', s.rule]; }
  document.querySelectorAll('#dups .pair').forEach(p => p.querySelectorAll('button').forEach(b => { b.className = 'sm' + (dec[p.dataset.k] === b.dataset.d ? ' on' : ''); }));
  document.querySelectorAll('#sug [data-s]').forEach(d => { const s = R.suggestions[+d.dataset.s], k = s.row + '|' + s.c; d.querySelectorAll('button').forEach(b => { b.className = 'sm' + ((b.dataset.o === 'x' ? skip[k] : acc[k] === s.options[+b.dataset.o].value) ? ' on' : ''); }); });
  $('#blk').style.display = a.blocked.length ? '' : 'none'; $('#blk').textContent = a.blocked.map(b => 'Rows ' + b[0] + ' and ' + b[1] + ' should stay apart, but your other merges connect them through another row. This group is not merged until you change one decision.').join(' ');
  const by = Object.fromEntries(R.rows.map(x => [x.row, x]));
  $('#gt').innerHTML = '<table><tr><th>Row</th>' + a.heads.filter(h => h !== 'source_row' && h !== 'needs_check').map(h => '<th>' + esc(h) + '</th>').join('') + '</tr>' + a.out.map(o => '<tr><td>' + o.rows.join(' + ') + '</td>' + o.cells.map((v, i) => { const m = o.rows.length === 1 ? cell[o.rows[0] + '|' + i] : ['ac', 'Merged from rows ' + o.rows.join(', ')]; return '<td' + (m && (o.rows.length === 1 || v !== by[o.rows[0]].cells[i]) ? ' class="' + m[0] + '" title="' + esc(m[1]) + '"' : ' title="' + esc(v) + '"') + '>' + esc(v) + '</td>'; }).join('') + (a.merged ? '<td title="' + esc(o.other) + '">' + esc(o.other) + '</td>' : '') + '</tr>').join('') + '</table>';
  const n = Object.keys(acc).length; $('#sv').textContent = nl(a.out.length, 'contact') + ' ready' + (a.merged ? ', ' + nl(a.merged, 'duplicate row') + ' merged by you' : ', no row removed');
  $('#sv2').textContent = (n ? nl(n, 'suggestion') + ' accepted. ' : '') + (a.merged ? 'Different values of merged rows stay in the last column. ' : 'Open suggestions keep their old value. ') + 'The column needs_check marks rows that still have an open point.';
}
"""


def page_html(api=API, repo=REPO):
    return page("AI Customer List Cleaner · live n8n demo · Saizul Amin",
                "Live n8n demo: clean a messy contact list. Code fixes names, emails, phone numbers and dates with a log, AI helps with columns and borderline duplicates.",
                EXTRA_CSS, BODY, JS.replace("__API__", api).replace("__SAMPLES__", _json.dumps(SAMPLES, ensure_ascii=False)), repo)
