"""Custom web UI for the fork-H project (AI Travel Itinerary & Quote Builder).
Served by the n8n main workflow through Respond to Webhook. Apple-like light glass, responsive, no emoji/icons on buttons."""
import json as _json
from ui_b import page

N8N = "https://n8n.saizul.com"
API = N8N + "/webhook/travel-itinerary-api"
REPO = "https://github.com/saizul/n8n-ai-travel-itinerary-quote-builder"

SAMPLES = [
    {"label": "Cox's Bazar (Banglish)", "text": "Amra 4 jon, Cox's Bazar 3 din jabo, budget 40 hazar. Shomudro ar seafood pochondo, sunset dekhte chai. 15 January theke jete chai."},
    {"label": "Sylhet family (Bangla)", "text": "আমরা পরিবারের ৫ জন, সাথে ২ জন শিশু। ২২ জানুয়ারি থেকে ৩ দিন সিলেট ঘুরতে চাই। এসি বাস হলে ভালো। বাজেট মোট ৭০ হাজার টাকা। চা-বাগান আর নৌকা ভ্রমণ রাখবেন।"},
    {"label": "Sajek friends (English)", "text": "Hi, we are 8 friends planning Sajek for 3 days and 2 nights from 28 January. Budget is Tk 9,000 per person. We like hills, trekking and photography. AC bus please."},
    {"label": "Tight budget, no date", "text": "Bandarban jete chai 2 jon, 3 din. Budget 12 hazar, kom khoroch e ki possible? Pahar ar megh dekhte chai."},
]

EXTRA_CSS = r"""
#out{min-width:0}.card,.tbl{min-width:0;max-width:100%}
textarea{min-height:150px;font-size:14px}
.samples{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}
.fict{margin:0 0 12px;padding:10px 14px;border-radius:14px;background:#fff8e6;border:1px solid #f3d995;color:#6b4e00;font-size:13px;line-height:1.5}
.fb{margin:0 0 12px;padding:10px 14px;border-radius:14px;background:#f1efff;border:1px solid #d9d4fb;color:#3d379b;font-size:13px}
.day{position:relative;padding:0 0 6px 26px;margin:0 0 14px;border-left:2px solid #dbe6fa}
.day:last-child{border-left-color:transparent}
.day::before{content:'';position:absolute;left:-8px;top:3px;width:14px;height:14px;border-radius:50%;background:linear-gradient(135deg,#0a84ff,#5e5ce6);box-shadow:0 0 0 4px #eaf2ff}
.day h4{margin:0;font-size:16.5px;color:var(--ink);letter-spacing:-.01em;line-height:1.3}
.day .dl{font-size:12px;font-weight:650;color:var(--blue);letter-spacing:.03em;margin-bottom:2px}
.day p{margin:5px 0 8px;font-size:14px;line-height:1.6;color:var(--ink2)}
.it{display:grid;grid-template-columns:158px minmax(0,1fr);gap:10px;font-size:13.5px;padding:6px 0;border-top:1px solid #eef2f7;color:var(--ink)}
.it span:first-child{color:var(--mute);font-variant-numeric:tabular-nums}
.it.soft span:last-child{color:var(--mute)}
@media(max-width:560px){.it{grid-template-columns:1fr;gap:1px}}
td.n,th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
tr.sum td{font-weight:700}tr.tot td{font-size:15.5px;font-weight:800;background:#f3f8ff}
.bar{height:12px;border-radius:8px;background:#eef1f6;overflow:hidden;margin:8px 0 6px}.bar i{display:block;height:100%;border-radius:8px}
.post{background:#f6f9ff;border:1px solid #dfe8fb;border-radius:14px;padding:12px 14px;white-space:pre-wrap;font-size:13.5px;line-height:1.6;color:var(--ink2);margin-top:6px;overflow-wrap:anywhere}
.hd{display:flex;justify-content:space-between;align-items:center;gap:8px}.hd h3{margin:0}
#print{display:none}
.kpi .v{font-size:21px;white-space:nowrap}.samples{margin-bottom:16px}
.hd .sm{flex:none}
@media print{
 body *{visibility:hidden}.wrap{display:none}
 html,body{background:#fff!important}
 #print,#print *{visibility:visible}#print{display:block;color:#111;font-size:12.5px;line-height:1.5}
 #print h1{font-size:24px;margin:0 0 4px}#print h2{font-size:15px;margin:16px 0 4px;color:#111}#print h3{font-size:13.5px;margin:10px 0 2px;color:#111}
 #print .r{display:flex;gap:12px}#print .r span:first-child{width:150px;color:#555;flex:none}#print .day2{break-inside:avoid}
 #print .t{font-size:18px;font-weight:800;border-top:2px solid #111;padding-top:8px;margin-top:12px}
}
"""

BODY = r"""<div class="wrap">
<div class="top"><span class="kick">LIVE n8n DEMO · 4 CONNECTED WORKFLOWS</span><span class="brand">by <a href="https://saizul.com/" target="_blank" rel="noopener">Saizul Amin</a></span></div>
<h1>AI Travel Itinerary &amp; Quote Builder</h1>
<p class="lead">Paste a customer's travel enquiry in English, Bangla or Banglish. Four n8n workflows read the brief, build a day plan that fits the clock and the budget, price every line in code and draft the WhatsApp and email reply in the customer's language.</p>
<p class="bn">গ্রাহকের ভ্রমণের মেসেজ দিন: দিনভিত্তিক পরিকল্পনা, খরচের হিসাব আর উত্তর তৈরি পাবেন। সব দাম ও সরবরাহকারী কাল্পনিক।</p>
<div class="flow"><span>Enquiry</span><i>→</i><span class="ai">SW1 · Trip brief (AI + code re-parse)</span><i>→</i><span class="ai">SW2 · Day plan (code) + text (AI)</span><i>→</i><span class="ai">SW3 · Quote (code) + reply (AI)</span><i>→</i><span>Timeline and quote</span></div>
<div class="grid">
<div class="glass panel">
<label for="enq">Customer enquiry</label><textarea id="enq" maxlength="1500" placeholder="4 jon, Cox's Bazar 3 din, budget 40 hazar"></textarea>
<div class="hint">Sample catalogue: Cox's Bazar, Sylhet, Sajek, Sreemangal and Bandarban, 1 to 5 days, up to 20 travellers. Phone numbers, emails and links are masked before the AI reads the text.</div>
<div class="samples" id="samples"></div>
<div class="row2"><div><label for="agency">Agency (fictional)</label><input id="agency" value="Meghdut Travels (fictional)" maxlength="60"></div>
<div><label for="margin">Agency margin %</label><input id="margin" type="number" min="0" max="40" value="12"></div></div>
<div class="btns"><button id="go" class="primary">Build itinerary and quote</button><button id="clear">Clear</button></div>
<div class="hint" style="margin-top:12px">The margin is internal: it never goes to the AI and is not shown in the reply or the printable quote.</div>
</div>
<div id="out"><div class="glass empty"><b>The day plan and quote appear here</b>Pick a sample or paste your own enquiry, then press Build itinerary and quote.</div></div>
</div>
__FOOT__
</div>
<div id="print"></div>"""

JS = r"""
const API = '__API__';
const SAMPLES = __SAMPLES__;
$('#samples').innerHTML = SAMPLES.map((s, i) => '<button class="sm" data-i="' + i + '">Sample: ' + esc(s.label) + '</button>').join('');
document.querySelectorAll('#samples button').forEach(b => b.onclick = () => { $('#enq').value = SAMPLES[+b.dataset.i].text; });
$('#clear').onclick = () => { $('#enq').value = ''; };
const tk = v => 'Tk ' + Math.round(v).toLocaleString('en-IN');
$('#go').onclick = async () => {
  const btn = $('#go'); if (!$('#enq').value.trim()) $('#enq').value = SAMPLES[0].text;
  btn.disabled = true; btn.textContent = 'Working…';
  const timer = runSteps(['Masking contact details', 'SW1 · Reading the trip brief', 'SW1 · Checking people, dates and budget in code', 'SW2 · Pricing packages and planning days', 'SW2 · Writing day descriptions', 'SW3 · Building the quote', 'SW3 · Drafting the reply']);
  try { const j = await callApi(API, { enquiry: $('#enq').value, agency: $('#agency').value, margin: $('#margin').value }); clearInterval(timer); render(j.result || j); }
  catch (e) { clearInterval(timer); $('#out').innerHTML = '<div class="err">' + esc(e.message) + '</div>'; }
  btn.disabled = false; btn.textContent = 'Build itinerary and quote';
};
function render(r){
  const b = r.brief, q = r.quote, col = q.gap === null ? '#5b6b80' : q.gap >= 0 ? '#1f9d55' : '#d93a3f';
  let h = '<div class="fict"><b>Fictional sample data.</b> Every supplier and price below is invented for the demo. Do not use it to plan a real trip.</div>';
  if (arr(r.fallbacks).length) h += '<div class="fb"><b>Rule-based fallback used.</b> ' + esc(r.fallbacks.join(' · ')) + '</div>';
  h += '<div class="kpis"><div class="kpi"><div class="v">' + tk(q.total) + '</div><div class="l">Total</div></div><div class="kpi"><div class="v">' + tk(q.per_person) + '</div><div class="l">Per person</div></div>' +
    '<div class="kpi"><div class="v">' + b.days + 'D ' + b.nights + 'N</div><div class="l">' + esc(b.destination) + '</div></div><div class="kpi"><div class="v" style="color:' + col + ';font-size:18px;padding:4px 0">' + esc(q.status) + '</div><div class="l">' + (q.gap === null ? 'Budget' : tk(Math.abs(q.gap)) + (q.gap >= 0 ? ' left' : ' over')) + '</div></div></div>';
  if (arr(r.notes).length) h += '<p class="small muted">' + esc(r.notes.join(' · ')) + '</p>';
  const chips = [b.people + ' travellers' + (b.children ? ' (' + b.children + ' children)' : ''), b.start ? 'From ' + (r.days[0].label || b.start) : 'No date yet', b.budget_total ? 'Budget ' + tk(b.budget_total) + (b.budget_basis === 'per person' ? ' (' + tk(b.budget_said) + ' x ' + b.people + ')' : '') : 'No budget', 'Pace: ' + b.pace, 'Reply language: ' + r.language].concat(b.interests);
  const how = Object.entries(b.parsed_by || {}).map(e => e[0].replace('_', ' ') + ': ' + e[1]);
  h += '<div class="card"><h3>Trip brief <small>AI reads, code re-checks the numbers</small></h3>' + chips.map(c => '<span class="chip neu">' + esc(c) + '</span>').join('') +
    '<p class="small muted" style="margin:8px 0 0">Parsed by: ' + esc(how.join(' · ')) + '</p>' + (b.assumed.length ? '<p class="small" style="margin:8px 0 0"><b>Assumed for this draft:</b> ' + esc(b.assumed.join(', ')) + '</p>' : '') +
    (arr(b.special).length ? '<p class="small" style="margin:8px 0 0"><b>Requests noted:</b> ' + esc(b.special.join(', ')) + '</p>' : '') + (b.questions.length ? '<p class="small" style="margin:10px 0 0"><b>Still to ask the customer</b></p><ul class="clean small">' + b.questions.map(x => '<li>' + esc(x) + '</li>').join('') + '</ul>' : '') + '</div>';
  h += '<div class="card" id="plan"><h3>Day plan <small>scheduled by code, described by AI</small></h3>' + r.days.map(d => '<div class="day"><div class="dl">DAY ' + d.day + (d.label ? ' · ' + esc(d.label) : '') + '</div><h4>' + esc(d.title) + '</h4><p>' + esc(d.text) + '</p>' +
    d.items.map(i => '<div class="it' + (i.kind === 'act' ? '' : ' soft') + '"><span>' + esc(i.time) + '</span><span>' + esc(i.n) + '</span></div>').join('') + '</div>').join('') +
    '<p class="small muted" style="margin:0">' + esc(r.pick.why) + '.' + (r.guard_removed ? ' The guard removed ' + r.guard_removed + ' AI sentence' + (r.guard_removed > 1 ? 's' : '') + ' with a number or an unplanned place.' : '') + '</p></div>';
  h += '<div class="card" id="quote"><div class="hd"><h3>Quote <small>agency view, every line in code</small></h3><button class="sm" id="pr">Print customer quote</button></div><div class="tbl" style="margin-top:10px"><table><tr><th>Item</th><th>Quantity</th><th class="n">Amount</th></tr>' +
    q.lines.map(l => '<tr><td>' + esc(l.label) + '</td><td>' + esc(l.qty) + '</td><td class="n">' + tk(l.amount) + '</td></tr>').join('') +
    '<tr class="sum"><td>Subtotal</td><td></td><td class="n">' + tk(q.subtotal) + '</td></tr><tr><td>Agency margin (internal)</td><td>' + q.margin_pct + '%</td><td class="n">' + tk(q.margin) + '</td></tr><tr class="tot"><td>Total</td><td>' + b.people + ' travellers</td><td class="n">' + tk(q.total) + '</td></tr></table></div>';
  if (q.budget) { const p = Math.min(100, Math.round(q.total / q.budget * 100)); h += '<div class="bar"><i style="width:' + p + '%;background:' + col + '"></i></div><p class="small" style="margin:0">' + Math.round(q.total / q.budget * 100) + '% of the ' + tk(q.budget) + ' budget: <b style="color:' + col + '">' + tk(Math.abs(q.gap)) + (q.gap >= 0 ? ' left' : ' over') + '</b></p>'; }
  if (q.alt) h += '<p style="margin:12px 0 0;font-size:14px"><b>Lower-cost option: ' + tk(q.alt.total) + '</b> (' + tk(q.alt.per_person) + ' per person), saves ' + tk(q.alt.saves) + '. Change: ' + esc(q.alt.change.join(' + ')) + '.' + (q.budget ? ' <span class="chip ' + (q.alt.fits ? 'pos">Inside budget' : 'mix">Still over budget') + '</span>' : '') + '</p>';
  h += '<p class="small muted" style="margin:10px 0 0">Not included: ' + esc(q.excluded.join(', ')) + '.</p></div>';
  h += '<div class="two" id="replies"><div class="card"><div class="hd"><h3>WhatsApp reply</h3><button class="sm" id="cw">Copy</button></div><div class="post">' + esc(r.whatsapp) + '</div></div><div class="card"><div class="hd"><h3>Email</h3><button class="sm" id="ce">Copy</button></div><p class="small" style="margin:8px 0 0"><b>' + esc(r.email.subject) + '</b></p><div class="post">' + esc(r.email.body) + '</div></div></div>';
  h += '<p class="small muted">Engine: ' + esc(arr(r.models).join(', ') || 'rules only') + ' · processed in ' + esc(r.seconds) + ' s.</p>';
  $('#out').innerHTML = h;
  $('#cw').onclick = e => copyText(r.whatsapp, e.target); $('#ce').onclick = e => copyText(r.email.subject + '\n\n' + r.email.body, e.target);
  $('#print').innerHTML = '<h1>' + esc(b.destination) + ', ' + b.days + ' days ' + b.nights + ' nights</h1><div>' + esc(r.agency) + ' · ' + b.people + ' travellers' + (r.days[0].label ? ' · starts ' + esc(r.days[0].label) : '') + '</div>' +
    r.days.map(d => '<div class="day2"><h2>Day ' + d.day + (d.label ? ' · ' + esc(d.label) : '') + ' · ' + esc(d.title) + '</h2><div>' + esc(d.text) + '</div>' + d.items.map(i => '<div class="r"><span>' + esc(i.time) + '</span><span>' + esc(i.n) + '</span></div>').join('') + '</div>').join('') +
    '<h2>Included</h2><div>' + esc(q.included.join(' · ')) + '</div><h2>Not included</h2><div>' + esc(q.excluded.join(' · ')) + '</div><div class="t">Total ' + tk(q.total) + ' · ' + tk(q.per_person) + ' per person</div><p>Sample demo quote: all suppliers and prices are fictional.</p>';
  $('#pr').onclick = () => window.print();
}
"""


def page_html(api=API, repo=REPO):
    return page("AI Travel Itinerary & Quote Builder · live n8n demo · Saizul Amin",
                "Live n8n demo: turn a travel enquiry in English, Bangla or Banglish into a day-by-day itinerary, a priced quote and a WhatsApp and email reply. Fictional sample prices.",
                EXTRA_CSS, BODY, JS.replace("__API__", api).replace("__SAMPLES__", _json.dumps(SAMPLES, ensure_ascii=False)), repo)
