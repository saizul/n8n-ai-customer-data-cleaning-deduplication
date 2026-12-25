#!/usr/bin/env python3
"""8 multi-workflow automation case studies for saizul.com (FREE models only, sample data only).
Each project = 1 public main workflow (n8n Form) + 3 sub-workflows called with Execute Workflow.
Usage: SZ_OUT=outdir python3 projects.py [project-key ...]
"""
import sys
from szlib import *

# --------------------------------------------------------------------------------------------
# helpers: every sub-workflow receives {ctx} and returns {ctx}
# --------------------------------------------------------------------------------------------

def ai_sub(wid, name, note, brief_js, parse_js, search=False, vision=False):
    """Sub-workflow: trigger -> Brief (JS must define gbody) -> free LLM -> Parse (JS gets ctx + r, must set ctx fields)."""
    wf = WF(name, wid)
    wf.note(note, [-460, -300], 440, 220)
    wf.sub_trigger([0, 0])
    wf.code("Brief", "const ctx = $input.first().json.ctx || {};\n" + brief_js + "\nreturn [{ json: { ctx, gbody } }];", [220, 0])
    wf.llm("Free LLM (Groq gpt-oss → OpenRouter :free)" if not vision else "Free vision LLM (Nemotron VL → Gemma :free)", [440, 0], vision=vision)
    wf.code("Parse", "const ctx = $('Brief').first().json.ctx; const r = $input.first().json;\n" + parse_js + "\nreturn [{ json: { ctx } }];", [660, 0])
    wf.chain("Called by parent workflow", "Brief", wf.nodes[-2]["name"] if False else ("Free LLM (Groq gpt-oss → OpenRouter :free)" if not vision else "Free vision LLM (Nemotron VL → Gemma :free)"), "Parse")
    return wf.dump()


def code_sub(wid, name, note, js):
    """Deterministic sub-workflow: trigger -> one Code node (JS gets ctx, must return)."""
    wf = WF(name, wid)
    wf.note(note, [-460, -300], 440, 220)
    wf.sub_trigger([0, 0])
    wf.code("Rules engine", "const ctx = $input.first().json.ctx || {};\n" + js + "\nreturn [{ json: { ctx } }];", [220, 0])
    wf.chain("Called by parent workflow", "Rules engine")
    return wf.dump()


def main_chain(wf, start_js, calls, render_js, pos0=220, title="Result", rate=(20, 80)):
    """Demo form -> Start (rate limit + validation) -> sub-workflows -> Render -> completion."""
    wf.code("Start + validate", RATE(*rate) + "const f = $input.first().json;\n" + start_js + "\nreturn [{ json: { ctx } }];", [pos0, 0])
    names = ["Demo form", "Start + validate"]
    x = pos0
    for label, wid in calls:
        x += 220
        names.append(wf.call(label, wid, [x, 0]))
    x += 220
    names.append(wf.code("Render result", "const ctx = $input.first().json.ctx;\n" + render_js + "\nreturn [{ json: { html } }];", [x, 0]))
    names.append(completion(wf, "Show result", "={{ $json.html }}", [x + 220, 0], title))
    wf.chain(*names)


def arch_note(wf, text, h=300):
    wf.note(text, [-480, -380], 470, h)


# ============================================================================================
# CASE STUDY 1 · AI Lead-to-CRM Pipeline (enrich → qualify → route → follow-up)
# ============================================================================================
def lead_pipeline():
    ai_sub("szCsLeadEnrich01", "CS1 · Lead pipeline · 1 Enrich + qualify (BANT)",
           "## Sub-workflow 1 · Enrich + qualify\nAI reads the raw lead, infers industry/size, scores BANT (budget, authority, need, timeline) and gives a 0-100 score.",
           r"""const L = ctx.lead;
""" + gbody("`You are a B2B lead-qualification agent for a digital agency (services: websites, AI chatbots, n8n automation, SEO, ads). Analyse this inbound lead. Lead (sample data): ${JSON.stringify(L)}\nScore with BANT: budget fit 30, authority 20, need clarity 30, timeline 20. Fields: industry, company_size (Solo, Small 2-20, Mid 21-200, Large 200+), persona (job role guess), bant {budget, authority, need, timeline} each a short phrase, score (0-100), tier (Hot, Warm or Cold), summary (one sentence), recommended_offer, risks (1-3 short bullets).`",
                   schema=S({"industry": STR, "company_size": STR, "persona": STR, "bant": S({"budget": STR, "authority": STR, "need": STR, "timeline": STR}), "score": NUM, "tier": STR, "summary": STR, "recommended_offer": STR, "risks": ARR}), temp=0.3, fast=True),
           r"""ctx.q = gjson(r); ctx.q.score = Math.max(0, Math.min(100, Number(ctx.q.score) || 0));
if (!/^(Hot|Warm|Cold)$/.test(ctx.q.tier)) ctx.q.tier = ctx.q.score >= 70 ? 'Hot' : ctx.q.score >= 40 ? 'Warm' : 'Cold';""")
    code_sub("szCsLeadRoute002", "CS1 · Lead pipeline · 2 Route + SLA (rules)",
             "## Sub-workflow 2 · Routing rules\nDeterministic: pipeline stage, owner by territory/round-robin, SLA timer by tier, next best action. No AI here: rules you can audit.",
             r"""const q = ctx.q, L = ctx.lead;
const reps = [{ name: 'Rafi (Dhaka SMB)', team: 'SMB' }, { name: 'Nusrat (Enterprise)', team: 'Enterprise' }, { name: 'Tanvir (International)', team: 'International' }];
let owner = reps[0];
if (/Large|Mid/.test(q.company_size || '')) owner = reps[1];
if (L.country && !/bangladesh|^bd$/i.test(L.country)) owner = reps[2];
const slaMin = { Hot: 5, Warm: 60, Cold: 1440 }[q.tier] || 60;
const due = new Date(Date.now() + 6 * 3600e3 + slaMin * 60e3);
ctx.route = { owner: owner.name, team: owner.team, stage: q.tier === 'Cold' ? 'Nurture' : 'New - contact', sla_minutes: slaMin,
  sla_due: due.toISOString().slice(0, 16).replace('T', ' ') + ' (Dhaka)',
  next_action: q.tier === 'Hot' ? 'Call within 5 minutes + WhatsApp intro' : q.tier === 'Warm' ? 'Email + WhatsApp today, call tomorrow' : 'Add to monthly newsletter nurture' };""")
    ai_sub("szCsLeadFollow03", "CS1 · Lead pipeline · 3 Personalised follow-up sequence",
           "## Sub-workflow 3 · Follow-up writer\nAI writes the first email, WhatsApp opener, a call script and a 4-step sequence (day 0/2/5/10) that stops when the lead replies.",
           r"""const L = ctx.lead, q = ctx.q;
""" + gbody("`You are the follow-up agent. Write in ${LANG(L.language)}. Lead: ${JSON.stringify(L)}. Qualification: ${JSON.stringify(q)}. Owner: ${ctx.route.owner}.\nFields: email_subject, email_body (max 110 words, personal, one clear call to action), whatsapp_opener (max 45 words), call_script (4 short bullet lines), sequence (exactly 4 items, each {day, channel, message} for day 0, 2, 5 and 10; messages max 40 words).`",
                   schema=S({"email_subject": STR, "email_body": STR, "whatsapp_opener": STR, "call_script": ARR, "sequence": LIST({"day": NUM, "channel": STR, "message": STR})}), temp=0.6),
           "ctx.f = gjson(r);")
    wf = WF("CASE 1 · AI Lead-to-CRM Pipeline (public demo · main)", "szCsLeadMain0001")
    arch_note(wf, "## AI Lead-to-CRM Pipeline\nForm (in production: Facebook Lead Ads, website, WhatsApp) → **SW1** enrich + BANT score (AI) → **SW2** routing + SLA rules → CRM upsert with duplicate check → **SW3** personalised follow-up sequence (AI).\n\nPublic demo `/form/demo-lead-crm` · sample data only · free models (Groq gpt-oss, OpenRouter :free).")
    form_trigger(wf, "AI Lead-to-CRM Pipeline · live demo",
                 "Submit a sample lead. Four connected workflows enrich and score it, route it to the right sales rep with an SLA, store it in a demo CRM (with duplicate detection) and write a personalised follow-up sequence. Use fake details only.",
                 "demo-lead-crm", [
                     field("Lead name", "name", required=True, placeholder="e.g. Karim Ahmed (fake)"),
                     field("Company", "company", placeholder="e.g. Sample Fashion House"),
                     field("Email", "email", "email", placeholder="karim@example.com"),
                     field("Phone / WhatsApp", "phone", placeholder="+8801700000000"),
                     field("Country", "country", extra={"defaultValue": "Bangladesh"}),
                     field("Lead source", "source", "dropdown", options=["Facebook Lead Ad", "Website form", "WhatsApp", "LinkedIn", "Referral"]),
                     field("Message from the lead", "message", "textarea", required=True, placeholder="e.g. We need an e-commerce site with bKash payment and a chatbot, budget around 1 lakh, launch before Eid"),
                     field("Follow-up language", "language", "dropdown", options=["English", "Bangla"]),
                 ], [0, 0], "Send lead into the pipeline")
    main_chain(wf, r"""
const lead = { name: clip(pick(f, 'name', 'Lead name'), 80), company: clip(pick(f, 'company', 'Company'), 100), email: clip(pick(f, 'email', 'Email'), 120).toLowerCase(),
  phone: clip(pick(f, 'phone', 'Phone / WhatsApp'), 30), country: clip(pick(f, 'country', 'Country') || 'Bangladesh', 60), source: pick(f, 'source', 'Lead source') || 'Website form',
  message: clip(pick(f, 'message', 'Message from the lead'), 1200), language: pick(f, 'language', 'Follow-up language') || 'English', at: new Date().toISOString() };
if (lead.message.length < 10) throw new Error('Please describe what the lead needs (at least a sentence).');
const ctx = { lead };""", [("SW1 · Enrich + qualify (AI)", "szCsLeadEnrich01"), ("SW2 · Route + SLA (rules)", "szCsLeadRoute002"), ("SW3 · Follow-up sequence (AI)", "szCsLeadFollow03")],
               r"""
const L = ctx.lead, q = ctx.q, ro = ctx.route, fu = ctx.f;
// demo CRM with duplicate detection (kept in this workflow's static data, last 200 leads, no real data)
const sd = $getWorkflowStaticData('global'); sd.crm = sd.crm || [];
const key = (L.email || '') + '|' + String(L.phone || '').replace(/\D/g, '').slice(-10);
const dup = sd.crm.find(x => x.key === key && key !== '|');
const id = dup ? dup.id : 'CRM-' + String(5001 + (sd.seq = (sd.seq || 0) + 1));
if (!dup) sd.crm.push({ id, key, initials: L.name.split(/\s+/).map(w => w[0]).join('').slice(0, 3).toUpperCase(), tier: q.tier, score: q.score, stage: ro.stage, src: L.source, at: L.at });
if (sd.crm.length > 200) sd.crm = sd.crm.slice(-200);
const color = { Hot: '#c0392b', Warm: '#d68910', Cold: '#5d6d7e' }[q.tier] || '#5d6d7e';
const board = ['New - contact', 'Nurture'].map(st => '<td style="vertical-align:top;padding:6px"><b>' + st + '</b>' + sd.crm.filter(x => x.stage === st).slice(-6).reverse().map(x => '<div style="margin:4px 0;padding:4px 6px;background:#fff;border:1px solid #e3e6ef;border-radius:6px;font-size:12px">' + esc(x.id) + ' · ' + esc(x.initials) + ' · ' + esc(x.tier) + ' ' + esc(x.score) + '</div>').join('') + '</td>').join('');
const html = '<div style="text-align:center">' + BADGE(q.tier + ' lead · ' + q.score + '/100', color) + ' ' + BADGE(dup ? 'Duplicate → merged into ' + id : 'New CRM record ' + id, dup ? '#8e44ad' : '#2e86c1') + '</div>' +
  '<div ' + CARD + '><b>① Enrich + qualify (AI)</b>' + P(esc(q.summary)) + TABLE([['Industry', q.industry], ['Company size', q.company_size], ['Persona', q.persona], ['Budget', (q.bant || {}).budget], ['Authority', (q.bant || {}).authority], ['Need', (q.bant || {}).need], ['Timeline', (q.bant || {}).timeline], ['Offer', q.recommended_offer]]) + (arr(q.risks).length ? '<b>Risks:</b>' + UL(q.risks) : '') + '</div>' +
  '<div ' + CARD + '><b>② Routing + SLA (rules)</b>' + TABLE([['Owner', ro.owner], ['Team', ro.team], ['Stage', ro.stage], ['SLA', ro.sla_minutes + ' min · due ' + ro.sla_due], ['Next action', ro.next_action]]) + '</div>' +
  '<div ' + CARD + '><b>③ Follow-up sequence (AI)</b>' + P('<b>Email:</b> ' + esc(fu.email_subject)) + P(nl2br(fu.email_body)) + P('<b>WhatsApp opener:</b> ' + nl2br(fu.whatsapp_opener)) + '<b>Call script:</b>' + UL(fu.call_script) +
  GRID(['Day', 'Channel', 'Message'], arr(fu.sequence).map(s => [esc(s.day), esc(s.channel), esc(s.message)])) + P('<small>The sequence stops automatically when the lead replies or books a call.</small>') + '</div>' +
  '<div ' + CARD + '><b>Demo CRM pipeline (anonymised, last leads)</b><table style="width:100%"><tr>' + board + '</tr></table></div>' + FOOT;""", title="Lead processed")
    return wf.dump()


# ============================================================================================
# CASE STUDY 2 · E-commerce COD order verification → courier → review loop
# ============================================================================================
PRODUCTS = {"Cotton Panjabi (M)": (1450, 0.6), "Smartwatch S9": (3200, 0.4), "Skincare combo pack": (1890, 0.8), "Leather wallet": (950, 0.3), "Bluetooth headphones": (2600, 0.5)}


def ecom_cod():
    ai_sub("szCsOrderRisk001", "CS2 · COD order · 1 Risk score + verification message",
           "## Sub-workflow 1 · COD risk + verification\nRules (phone format, address completeness, order value, past returns) + AI address normalisation and the Bangla verification message.",
           r"""const o = ctx.order;
const phoneOk = /^(?:\+?88)?01[3-9]\d{8}$/.test(o.phone.replace(/[\s-]/g, ''));
let h = 0; for (const ch of o.phone) h = (h * 31 + ch.charCodeAt(0)) % 9973;
const pastReturns = h % 5 === 0 ? 2 : h % 3 === 0 ? 1 : 0;   // simulated customer history
let risk = 0; const reasons = [];
if (!phoneOk) { risk += 35; reasons.push('Phone number is not a valid Bangladeshi mobile number'); }
if (o.address.length < 15) { risk += 20; reasons.push('Address is too short / incomplete'); }
if (o.total > 5000 && o.payment === 'Cash on Delivery') { risk += 20; reasons.push('High-value COD order'); }
if (pastReturns) { risk += 15 * pastReturns; reasons.push(pastReturns + ' returned order(s) in this customer\'s history (simulated)'); }
if (/test|fake|asdf/i.test(o.name + o.address)) { risk += 15; reasons.push('Suspicious text in name/address'); }
ctx.risk = { score: Math.min(100, risk), reasons, phoneOk, pastReturns, level: risk >= 50 ? 'High' : risk >= 25 ? 'Medium' : 'Low' };
""" + gbody("`You help a Bangladeshi online shop verify a COD order. Order (sample): ${JSON.stringify(o)}. Risk: ${JSON.stringify(ctx.risk)}.\nFields: normalized_address (clean address, area, thana, district), area_inside_dhaka (true/false), verification_message (SMS/WhatsApp in Bengali script asking the customer to confirm the order, items, total and address; max 60 words), call_script_bn (3 short lines in Bengali script for the confirmation call), advance_payment_advice (one line in English. Rule: ask for the delivery charge in advance by bKash ONLY if the risk level is Medium or High or the address is outside Dhaka; otherwise say advance is not needed).`",
                   schema=S({"normalized_address": STR, "area_inside_dhaka": BOOL, "verification_message": STR, "call_script_bn": ARR, "advance_payment_advice": STR}), temp=0.3, fast=True),
           r"""ctx.v = gjson(r); ctx.v.area_inside_dhaka = String(ctx.v.area_inside_dhaka) === 'true' || /dhaka|ঢাকা/i.test(ctx.order.district);""")
    code_sub("szCsOrderShip002", "CS2 · COD order · 2 Courier selection + booking (simulated)",
             "## Sub-workflow 2 · Courier engine\nCompares demo rate cards (Pathao, Steadfast, RedX), weight + zone + COD charge, picks the cheapest reliable option and books a simulated consignment. Production: each courier's merchant API.",
             r"""const o = ctx.order; const inside = !!(ctx.v && ctx.v.area_inside_dhaka);
const kg = Math.max(0.5, Math.ceil(o.weight * 2) / 2);
const cards = [ // demo rate cards (illustrative, not official prices)
  { courier: 'Pathao', base: inside ? 70 : 120, perKg: inside ? 15 : 20, cod: 0.01, days: inside ? '1-2' : '2-4', success: 0.93 },
  { courier: 'Steadfast', base: inside ? 60 : 110, perKg: inside ? 10 : 20, cod: 0.01, days: inside ? '1-2' : '2-3', success: 0.94 },
  { courier: 'RedX', base: inside ? 65 : 105, perKg: inside ? 15 : 25, cod: 0.005, days: inside ? '1-2' : '3-5', success: 0.91 } ];
const quotes = cards.map(c => ({ ...c, charge: Math.round(c.base + Math.max(0, kg - 1) * c.perKg + (o.payment === 'Cash on Delivery' ? o.total * c.cod : 0)) }));
quotes.forEach(q => q.rank = q.charge / q.success);
quotes.sort((a, b) => a.rank - b.rank);
const best = quotes[0];
const cn = best.courier.slice(0, 2).toUpperCase() + '-DEMO-' + String(Date.now()).slice(-7);
ctx.ship = { kg, zone: inside ? 'Inside Dhaka' : 'Outside Dhaka', quotes: quotes.map(q => ({ courier: q.courier, charge: q.charge, days: q.days, success: q.success })), chosen: best.courier, consignment: cn, eta_days: best.days,
  collect: o.payment === 'Cash on Delivery' ? o.total + o.delivery_fee : 0 };""")
    ai_sub("szCsOrderRevw003", "CS2 · COD order · 3 Delivery updates + review loop",
           "## Sub-workflow 3 · Review loop\nWrites dispatch + delivery updates, then reads the customer's review, detects sentiment and drafts the public reply. Unhappy customers are routed to a human with a recovery offer.",
           r"""const o = ctx.order, rv = ctx.review || {};
""" + gbody("`You are the customer-experience agent of a Bangladeshi online shop (fictional ShopNest BD). Order: ${JSON.stringify({items: o.items, total: o.total, courier: ctx.ship.chosen, consignment: ctx.ship.consignment, eta: ctx.ship.eta_days})}. Customer review (rating ${rv.rating}/5): \"${rv.text}\".\nFields: dispatch_sms_bn (Bengali script, max 40 words, include courier + consignment), delivered_sms_bn (Bengali script, thanks + review link placeholder), sentiment (Positive, Neutral or Negative), topics (1-3 short tags), public_reply (reply to the review in the review's language, max 50 words), escalate (true if the customer is unhappy), recovery_offer (if escalate: a concrete fix, else empty).`",
                   schema=S({"dispatch_sms_bn": STR, "delivered_sms_bn": STR, "sentiment": STR, "topics": ARR, "public_reply": STR, "escalate": BOOL, "recovery_offer": STR}), temp=0.4, fast=True),
           r"""ctx.cx = gjson(r); ctx.cx.escalate = String(ctx.cx.escalate) === 'true' || Number((ctx.review || {}).rating) <= 2;""")

    wf = WF("CASE 2 · E-commerce COD Order Automation (public demo · main)", "szCsOrderMain001")
    arch_note(wf, "## E-commerce COD order automation\nOrder in → **SW1** COD risk score + Bangla verification message → customer confirms (form page = simulated WhatsApp reply) → **SW2** courier rate comparison + simulated booking → customer review → **SW3** delivery SMS + review sentiment + reply / escalation.\n\nPublic demo `/form/demo-cod-order` · fake data · free models.", 320)
    form_trigger(wf, "COD Order Verification + Courier + Review · live demo",
                 "Play the shop and the customer. Place a sample Cash-on-Delivery order: the system scores fraud/return risk, writes the Bangla verification message, books the cheapest reliable courier (simulated), then handles the customer's review. Use fake details only.",
                 "demo-cod-order", [
                     field("Customer name", "name", required=True, placeholder="e.g. Sumaiya (fake)"),
                     field("Mobile number", "phone", required=True, placeholder="01712345678"),
                     field("District", "district", "dropdown", required=True, options=["Dhaka", "Chattogram", "Sylhet", "Rajshahi", "Khulna", "Barishal", "Rangpur", "Mymensingh", "Cumilla", "Gazipur", "Narayanganj"]),
                     field("Delivery address", "address", "textarea", required=True, placeholder="House 10, Road 3, Mirpur 10, Dhaka"),
                     field("Products", "items", "checkbox", required=True, options=list(PRODUCTS)),
                     field("Payment", "payment", "dropdown", options=["Cash on Delivery", "bKash (paid)", "Nagad (paid)"]),
                 ], [0, 0], "Place order")
    wf.code("Start + validate", RATE(25, 100) + "const f = $input.first().json;\nconst PRODUCTS = " + json.dumps(PRODUCTS) + r""";
let items = pick(f, 'items', 'Products'); items = arr(items).filter(x => PRODUCTS[x]).slice(0, 5);
if (!items.length) throw new Error('Please choose at least one product.');
const district = pick(f, 'district', 'District') || 'Dhaka';
const order = { id: 'ORD-' + String(Date.now()).slice(-6), name: clip(pick(f, 'name', 'Customer name'), 60), phone: clip(pick(f, 'phone', 'Mobile number'), 20), district,
  address: clip(pick(f, 'address', 'Delivery address'), 300), items, payment: pick(f, 'payment', 'Payment') || 'Cash on Delivery',
  total: items.reduce((a, x) => a + PRODUCTS[x][0], 0), weight: items.reduce((a, x) => a + PRODUCTS[x][1], 0), delivery_fee: /dhaka/i.test(district) ? 70 : 130 };
return [{ json: { ctx: { order } } }];""", [220, 0])
    wf.call("SW1 · COD risk + verification (rules + AI)", "szCsOrderRisk001", [440, 0])
    wf.code("Verification page", r"""
const ctx = $input.first().json.ctx; const o = ctx.order, rk = ctx.risk, v = ctx.v;
const color = { High: '#c0392b', Medium: '#d68910', Low: '#1e8449' }[rk.level];
const html = '<div style="text-align:center">' + BADGE('Order ' + o.id + ' · COD risk ' + rk.level + ' (' + rk.score + '/100)', color) + '</div>' +
  '<div ' + CARD + '><b>① Risk check</b>' + (rk.reasons.length ? UL(rk.reasons) : P('No risk signals found.')) + TABLE([['Items', o.items.join(', ')], ['Total', o.total + ' BDT + ' + o.delivery_fee + ' delivery'], ['Address (AI-normalised)', v.normalized_address], ['Zone', v.area_inside_dhaka ? 'Inside Dhaka' : 'Outside Dhaka'], ['Advance?', v.advance_payment_advice]]) + '</div>' +
  '<div ' + CARD + '><b>💬 Verification message sent to the customer:</b>' + P(nl2br(v.verification_message)) + '<b>Call script:</b>' + UL(v.call_script_bn) + '</div>';
return [{ json: { ctx, page: html } }];""", [660, 0])
    form_page(wf, "Customer reply (simulated)", [
        html_field("={{ $json.page }}"),
        field("You are now the customer. Reply to the verification:", "answer", "radio", required=True, options=["✅ Confirm the order", "❌ Cancel the order"]),
    ], [880, 0], "Step 2 · Order verification", "The customer receives the message above on WhatsApp/SMS. Answer as the customer.", "Send reply")
    wf.code("Confirmed?", r"""
const ctx = $('Verification page').first().json.ctx; const a = String($input.first().json.answer || $input.first().json['You are now the customer. Reply to the verification:'] || '');
ctx.confirmed = a.includes('Confirm');
return [{ json: { ctx, confirmed: ctx.confirmed } }];""", [1100, 0])
    wf.add("Order confirmed?", "n8n-nodes-base.if", 2.2, {
        "conditions": {"options": {"caseSensitive": True, "typeValidation": "loose", "version": 2},
                       "conditions": [{"id": "c1", "leftValue": "={{ $json.confirmed }}", "rightValue": "", "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                       "combinator": "and"}, "options": {}}, [1320, 0])
    wf.call("SW2 · Courier selection + booking", "szCsOrderShip002", [1540, -120])
    wf.code("Shipment page", r"""
const ctx = $input.first().json.ctx; const s = ctx.ship;
const html = '<div style="text-align:center">' + BADGE('Booked with ' + s.chosen + ' · ' + s.consignment + ' (simulated)', '#1e8449') + '</div>' +
  '<div ' + CARD + '><b>② Courier comparison (' + esc(s.zone) + ', ' + s.kg + ' kg, demo rate cards)</b>' + GRID(['Courier', 'Charge (BDT)', 'Days', 'Success rate'], s.quotes.map(q => [esc(q.courier) + (q.courier === s.chosen ? ' ✅' : ''), esc(q.charge), esc(q.days), Math.round(q.success * 100) + '%'])) +
  P('Cash to collect: <b>' + s.collect + ' BDT</b> · ETA ' + esc(s.eta_days) + ' days') + '</div>';
return [{ json: { ctx, page: html } }];""", [1760, -120])
    form_page(wf, "Customer review (simulated)", [
        html_field("={{ $json.page }}"),
        field("Parcel delivered! As the customer, rate it", "rating", "dropdown", required=True, options=["5", "4", "3", "2", "1"]),
        field("Write a short review (Bangla or English)", "review", "textarea", required=True, placeholder="e.g. প্রোডাক্ট ভালো, কিন্তু ডেলিভারি ২ দিন দেরি হয়েছে"),
    ], [1980, -120], "Step 3 · Delivered → review request", "After delivery the customer gets a review request. Write one as the customer.", "Submit review")
    wf.code("Attach review", r"""
const ctx = $('Shipment page').first().json.ctx; const j = $input.first().json;
ctx.review = { rating: Number(j.rating || j['Parcel delivered! As the customer, rate it']) || 5, text: clip(j.review || j['Write a short review (Bangla or English)'] || '', 600) };
return [{ json: { ctx } }];""", [2200, -120])
    wf.call("SW3 · Delivery updates + review loop (AI)", "szCsOrderRevw003", [2420, -120])
    wf.code("Render result", r"""
const ctx = $input.first().json.ctx; const c = ctx.cx;
const html = '<div style="text-align:center">' + BADGE('Review: ' + c.sentiment + ' (' + ctx.review.rating + '/5)', c.sentiment === 'Negative' ? '#c0392b' : c.sentiment === 'Neutral' ? '#d68910' : '#1e8449') + (c.escalate ? ' ' + BADGE('Escalated to a human', '#8e44ad') : '') + '</div>' +
  '<div ' + CARD + '><b>③ Customer messages sent automatically</b>' + P('<b>Dispatch SMS:</b> ' + nl2br(c.dispatch_sms_bn)) + P('<b>Delivered SMS:</b> ' + nl2br(c.delivered_sms_bn)) + '</div>' +
  '<div ' + CARD + '><b>Review analysis</b>' + TABLE([['Review', ctx.review.text], ['Topics', arr(c.topics).join(', ')], ['Public reply', c.public_reply]]) + (c.escalate ? P('<b>Recovery offer for the human agent:</b> ' + esc(c.recovery_offer)) : '') + '</div>' +
  '<div ' + CARD + '><b>Full order timeline</b>' + UL(['Order ' + ctx.order.id + ' placed (' + ctx.order.payment + ', ' + ctx.order.total + ' BDT)', 'COD risk ' + ctx.risk.level + ' → verification sent', 'Customer confirmed', 'Booked ' + ctx.ship.chosen + ' ' + ctx.ship.consignment, 'Delivered → review ' + ctx.review.rating + '/5 → ' + c.sentiment]) + '</div>' + FOOT;
return [{ json: { html } }];""", [2640, -120])
    completion(wf, "Show result", "={{ $json.html }}", [2860, -120], "Order lifecycle complete")
    wf.code("Cancelled", r"""
const ctx = $input.first().json.ctx;
const html = '<div style="text-align:center">' + BADGE('Order cancelled before dispatch · no courier cost', '#5d6d7e') + '</div>' + P('The order is closed, stock is released and the customer gets a polite cancellation SMS. A COD order cancelled at this stage costs the shop nothing, which is the point of verifying before booking the courier.') + FOOT;
return [{ json: { html } }];""", [1540, 140])
    completion(wf, "Show cancelled", "={{ $json.html }}", [1760, 140], "Order cancelled")
    wf.chain("Demo form", "Start + validate", "SW1 · COD risk + verification (rules + AI)", "Verification page", "Customer reply (simulated)", "Confirmed?", "Order confirmed?")
    wf.link("Order confirmed?", "SW2 · Courier selection + booking", 0)
    wf.link("Order confirmed?", "Cancelled", 1)
    wf.chain("SW2 · Courier selection + booking", "Shipment page", "Customer review (simulated)", "Attach review", "SW3 · Delivery updates + review loop (AI)", "Render result", "Show result")
    wf.chain("Cancelled", "Show cancelled")
    return wf.dump()


# ============================================================================================
# CASE STUDY 3 · AI content repurposing → multi-channel publishing
# ============================================================================================
def repurpose():
    ai_sub("szCsRepubAnaly01", "CS3 · Repurpose · 1 Analyse the source",
           "## Sub-workflow 1 · Content analyst\nExtracts the core message, key points, hooks, audience and keywords from a long article or video transcript.",
           gbody("`You are a content strategist. Analyse this source content for the brand \"${ctx.brand}\".\nSOURCE:\n${ctx.source}\n\nFields: core_message (one sentence), key_points (4-6), hooks (3 scroll-stopping opening lines), audience, keywords (5), tone.`",
                 schema=S({"core_message": STR, "key_points": ARR, "hooks": ARR, "audience": STR, "keywords": ARR, "tone": STR}), temp=0.3, fast=True),
           "ctx.a = gjson(r);")
    ai_sub("szCsRepubWrite02", "CS3 · Repurpose · 2 Write every channel",
           "## Sub-workflow 2 · Channel writer\nOne AI call writes native posts for each selected channel, respecting each platform's length and style.",
           gbody("`You are a social media copywriter for \"${ctx.brand}\". Write in ${LANG(ctx.language)}. Use this analysis: ${JSON.stringify(ctx.a)}. Channels: ${ctx.channels.join(', ')}.\nFields: posts (one item per channel above, each {channel, text}). Rules: Facebook max 90 words + 2 hashtags; LinkedIn max 140 words, professional, line breaks; X/Twitter thread = 4 tweets separated by ' || ' each under 260 chars; Instagram caption max 70 words + 5 hashtags; YouTube Shorts script = 30-second script with [scene] cues; Email newsletter = subject line then a 120-word body. No invented statistics.`",
                 schema=S({"posts": LIST({"channel": STR, "text": STR})}), temp=0.7, max_tokens=4500),
           "const k = c => String(c || '').toLowerCase().split(/[ \\/]/)[0];\nconst sel = ctx.channels.map(k);\nctx.posts = arr(gjson(r).posts).filter(p => p && p.text && sel.includes(k(p.channel)));")
    ai_sub("szCsRepubCheck03", "CS3 · Repurpose · 3 Brand + compliance check, schedule",
           "## Sub-workflow 3 · Brand guard + scheduler\nChecks every post for brand voice, risky claims and platform rules, scores it, and proposes a publishing calendar in Asia/Dhaka time.",
           gbody("`You are a brand-safety editor. Brand: ${ctx.brand}. Banned words: ${ctx.banned || 'none'}. Check these posts: ${JSON.stringify(ctx.posts)}.\nFields: checks (one per post: {channel, score 0-100, issues (list, empty if none), fixed_text (only if issues, else empty)}), overall (one sentence).`",
                 schema=S({"checks": LIST({"channel": STR, "score": NUM, "issues": ARR, "fixed_text": STR}), "overall": STR}), temp=0.2, fast=True),
           r"""ctx.c = gjson(r);
const best = { 'Facebook': [20, 30], 'LinkedIn': [9, 30], 'X/Twitter thread': [13, 0], 'Instagram': [19, 0], 'YouTube Shorts script': [18, 0], 'Email newsletter': [10, 0] };
const base = new Date(Date.now() + 6 * 3600e3); let d = 1;
ctx.schedule = ctx.posts.map((p, i) => { const t = best[p.channel] || [12, 0]; const day = new Date(base.getTime() + (1 + Math.floor(i / 2)) * 86400e3);
  return { channel: p.channel, when: day.toISOString().slice(0, 10) + ' ' + String(t[0]).padStart(2, '0') + ':' + String(t[1]).padStart(2, '0') + ' (Dhaka)' }; });""")
    wf = WF("CASE 3 · AI Content Repurposing & Multi-Channel Publisher (public demo · main)", "szCsRepubMain001")
    arch_note(wf, "## Content repurposing pipeline\nPaste an article/transcript → **SW1** analyst (key points, hooks) → **SW2** channel writer (FB, LinkedIn, X, Instagram, Shorts, email) → **SW3** brand/compliance check + schedule → human approval page → publish queue (simulated).\n\nPublic demo `/form/demo-content-repurpose` · free models.")
    form_trigger(wf, "AI Content Repurposing · live demo",
                 "Paste one long piece of content (blog post, video transcript, newsletter). Three AI workflows turn it into native posts for every channel, check them against your brand rules and build a publishing calendar. Nothing is actually posted.",
                 "demo-content-repurpose", [
                     field("Brand name", "brand", required=True, placeholder="e.g. Sample Organic Foods"),
                     field("Source content (300 to 6000 characters)", "source", "textarea", required=True, placeholder="Paste a blog post or transcript here"),
                     field("Channels", "channels", "checkbox", required=True, options=["Facebook", "LinkedIn", "X/Twitter thread", "Instagram", "YouTube Shorts script", "Email newsletter"]),
                     field("Banned words / claims (optional)", "banned", placeholder="e.g. guaranteed, cure, best in Bangladesh"),
                     field("Language", "language", "dropdown", options=["English", "Bangla"]),
                 ], [0, 0], "Repurpose")
    main_chain(wf, r"""
const source = clip(pick(f, 'source', 'Source content (300 to 6000 characters)'), 6000).trim();
if (source.length < 300) throw new Error('Please paste at least 300 characters of source content.');
const channels = arr(pick(f, 'channels', 'Channels')).slice(0, 6);
if (!channels.length) throw new Error('Pick at least one channel.');
const ctx = { brand: clip(pick(f, 'brand', 'Brand name'), 80), source, channels, banned: clip(pick(f, 'banned', 'Banned words / claims (optional)'), 200), language: pick(f, 'language', 'Language') || 'English' };""",
               [("SW1 · Analyse source (AI)", "szCsRepubAnaly01"), ("SW2 · Write every channel (AI)", "szCsRepubWrite02"), ("SW3 · Brand check + schedule (AI + rules)", "szCsRepubCheck03")],
               r"""
const a = ctx.a, c = ctx.c || {}; const chk = arr(c.checks);
const html = '<div ' + CARD + '><b>① Analysis</b>' + P('<b>Core message:</b> ' + esc(a.core_message)) + '<b>Key points</b>' + UL(a.key_points) + '<b>Hooks</b>' + UL(a.hooks) + P('<b>Keywords:</b> ' + esc(arr(a.keywords).join(', '))) + '</div>' +
  ctx.posts.map(p => { const k = chk.find(x => x.channel === p.channel) || {}; const s = ctx.schedule.find(x => x.channel === p.channel) || {};
    return '<div ' + CARD + '><b>② ' + esc(p.channel) + '</b> ' + BADGE('brand score ' + (k.score ?? '-'), (k.score || 0) >= 80 ? '#1e8449' : '#d68910') + ' <small>scheduled ' + esc(s.when || '') + '</small>' +
      P(nl2br(String(p.text).split(' || ').join('\n\n'))) + (arr(k.issues).length ? '<b style="color:#c0392b">Issues:</b>' + UL(k.issues) + (k.fixed_text ? P('<b>Suggested fix:</b> ' + nl2br(k.fixed_text)) : '') : '') + '</div>'; }).join('') +
  '<div ' + CARD + '><b>③ Brand guard:</b> ' + esc(c.overall) + P('In production each post waits in a one-tap approval queue (Telegram/Slack), then publishes through the Facebook, LinkedIn, X and Mailchimp APIs at the scheduled time.') + '</div>' + FOOT;""", title="Content pack ready", rate=(15, 60))
    return wf.dump()


# ============================================================================================
# CASE STUDY 4 · Customer support triage with SLA escalation
# ============================================================================================
KB = [
    ("KB-01 Delivery", "Inside Dhaka delivery takes 1-2 days and costs 70 BDT. Outside Dhaka takes 3-5 days and costs 130 BDT. Orders above 3,000 BDT get free delivery."),
    ("KB-02 Payment", "Cash on Delivery, bKash, Nagad and cards are accepted. For COD outside Dhaka the delivery charge is paid in advance by bKash."),
    ("KB-03 Returns", "Unused products can be returned within 7 days in original packaging. One free size exchange for clothing."),
    ("KB-04 Refunds", "Refunds go to bKash/Nagad within 3-5 working days after the returned item is checked; cards within 7-10 working days."),
    ("KB-05 Warranty", "Electronics carry a 1-year warranty that excludes physical and water damage."),
    ("KB-06 Damaged item", "If an item arrives damaged, send a photo within 48 hours; we replace it free or refund in full."),
    ("KB-07 Cancellation", "Orders can be cancelled free before dispatch. After dispatch, COD orders can be refused but the delivery charge is non-refundable."),
]


def triage():
    ai_sub("szCsTriageClass1", "CS4 · Triage · 1 Classify (intent, priority, sentiment, language)",
           "## Sub-workflow 1 · Classifier\nAI labels every ticket: language, category, priority P1-P4, sentiment, churn risk, and masks personal data before it is stored.",
           r"""const t = ctx.ticket;
""" + gbody("`You are a support-ticket classifier for an online shop in Bangladesh. Ticket (sample): ${JSON.stringify(t)}.\nFields: language (Bangla, English or Mixed), category (Delivery, Payment, Return/Refund, Damaged item, Warranty, Cancellation, Account, Other), priority (P1 urgent money/safety/legal, P2 order blocked or angry, P3 normal question, P4 feedback), sentiment (Angry, Negative, Neutral, Positive), churn_risk (High, Medium, Low), summary (one English sentence), masked_message (the message with phone numbers, emails and card/bKash numbers replaced by [masked]).`",
                   schema=S({"language": STR, "category": STR, "priority": STR, "sentiment": STR, "churn_risk": STR, "summary": STR, "masked_message": STR}), temp=0.1, fast=True),
           r"""ctx.cl = gjson(r); if (!/^P[1-4]$/.test(ctx.cl.priority)) ctx.cl.priority = 'P3';""")
    kb_js = "const KB = " + json.dumps([{"id": i, "text": t} for i, t in KB], ensure_ascii=False) + ";\n"
    ai_sub("szCsTriageDraft2", "CS4 · Triage · 2 Knowledge base answer draft",
           "## Sub-workflow 2 · Answer drafter (RAG-lite)\nKeyword retrieval over the approved knowledge base, then AI drafts a reply in the customer's language citing only those articles.",
           kb_js + r"""const cat = (ctx.cl.category || '').toLowerCase(), msg = String(ctx.ticket.message).toLowerCase();
const terms = (cat + ' ' + msg).split(/[^a-z0-9ঀ-৿]+/).filter(w => w.length > 3);
const hits = KB.map(d => ({ d, s: terms.reduce((a, w) => a + (d.text.toLowerCase().includes(w) || d.id.toLowerCase().includes(w) ? 1 : 0), 0) })).sort((a, b) => b.s - a.s).filter(x => x.s > 0).slice(0, 3).map(x => x.d);
ctx.kb = hits.map(h => h.id);
""" + gbody("`Draft a support reply in ${LANG(ctx.cl.language)}. Use ONLY these knowledge-base articles: ${JSON.stringify(hits)}. If they do not answer the question, say a specialist will follow up. Ticket: ${JSON.stringify(ctx.ticket)}. Classification: ${JSON.stringify(ctx.cl)}.\nFields: reply (max 90 words, empathetic, cite article ids like [KB-01]), confidence (0-100), needs_human (true/false).`",
                   schema=S({"reply": STR, "confidence": NUM, "needs_human": BOOL}), temp=0.3),
           r"""ctx.d = gjson(r); ctx.d.needs_human = String(ctx.d.needs_human) === 'true' || !ctx.kb.length;""")
    code_sub("szCsTriageEsc003", "CS4 · Triage · 3 SLA + escalation rules",
             "## Sub-workflow 3 · Escalation engine\nDeterministic SLA policy: response/resolve targets by priority, team routing by category, and an escalation ladder (L1 → L2 → manager) with auto-send only for safe, confident answers.",
             r"""const cl = ctx.cl, d = ctx.d;
const sla = { P1: [15, 4 * 60], P2: [60, 24 * 60], P3: [4 * 60, 48 * 60], P4: [24 * 60, 72 * 60] }[cl.priority];
const team = { 'Payment': 'Finance desk', 'Return/Refund': 'Returns team', 'Damaged item': 'Returns team', 'Delivery': 'Logistics desk', 'Warranty': 'Service centre' }[cl.category] || 'L1 support';
const now = Date.now() + 6 * 3600e3; const f = m => new Date(now + m * 60e3).toISOString().slice(0, 16).replace('T', ' ');
let level = 'L1 agent', auto = false, ladder = [];
if (cl.priority === 'P1' || cl.sentiment === 'Angry' || cl.churn_risk === 'High') { level = 'L2 senior + manager notified'; ladder = ['Now: L2 senior agent assigned', 'If no reply in ' + sla[0] + ' min: support manager paged', 'If unresolved in ' + Math.round(sla[1] / 60) + ' h: head of operations']; }
else if (d.needs_human || (Number(d.confidence) || 0) < 70) { level = 'L1 agent reviews the AI draft'; ladder = ['Draft waits for L1 approval', 'If no action in ' + sla[0] + ' min: L2 senior']; }
else { level = 'Auto-reply (confident, low risk)'; auto = true; ladder = ['AI reply sent instantly', 'Ticket auto-closes after 48 h unless the customer replies']; }
ctx.esc = { ticket_id: 'TCK-' + String(Date.now()).slice(-6), team, level, auto, respond_by: f(sla[0]) + ' (Dhaka)', resolve_by: f(sla[1]) + ' (Dhaka)', ladder,
  alert: (cl.priority === 'P1' || cl.priority === 'P2') ? '🚨 ' + cl.priority + ' ' + cl.category + ' · ' + cl.sentiment + ' · ' + cl.summary : '' };""")
    wf = WF("CASE 4 · Customer Support Triage & Escalation (public demo · main)", "szCsTriageMain01")
    arch_note(wf, "## Support triage + escalation\nTicket in (email, WhatsApp, Messenger, web form) → **SW1** classify + mask PII → **SW2** knowledge-base answer draft → **SW3** SLA + escalation rules → auto-reply or human queue with alert.\n\nPublic demo `/form/demo-support-triage` · fictional shop · free models.")
    form_trigger(wf, "Support Ticket Triage & Escalation · live demo",
                 "Send a sample support message as an angry, confused or happy customer of a fictional shop (Bangla or English). Three workflows classify it, draft an answer from the knowledge base and apply SLA and escalation rules.",
                 "demo-support-triage", [
                     field("Customer name", "name", placeholder="e.g. Nafis (fake)"),
                     field("Channel", "channel", "dropdown", options=["WhatsApp", "Facebook Messenger", "Email", "Web chat", "Phone call note"]),
                     field("Order number (optional)", "order", placeholder="SN-12345"),
                     field("Customer message", "message", "textarea", required=True, placeholder="e.g. আমার হেডফোন ভাঙা অবস্থায় এসেছে, ৩ দিন ধরে কেউ উত্তর দিচ্ছে না! টাকা ফেরত চাই"),
                 ], [0, 0], "Submit ticket")
    main_chain(wf, r"""
const message = clip(pick(f, 'message', 'Customer message'), 1500).trim();
if (message.length < 5) throw new Error('Please write the customer message.');
const ctx = { ticket: { name: clip(pick(f, 'name', 'Customer name'), 60) || 'Customer', channel: pick(f, 'channel', 'Channel') || 'WhatsApp', order: clip(pick(f, 'order', 'Order number (optional)'), 20), message } };""",
               [("SW1 · Classify + mask PII (AI)", "szCsTriageClass1"), ("SW2 · KB answer draft (AI)", "szCsTriageDraft2"), ("SW3 · SLA + escalation (rules)", "szCsTriageEsc003")],
               r"""
const cl = ctx.cl, d = ctx.d, e = ctx.esc;
const pc = { P1: '#c0392b', P2: '#d68910', P3: '#2e86c1', P4: '#5d6d7e' }[cl.priority];
const html = '<div style="text-align:center">' + BADGE(e.ticket_id + ' · ' + cl.priority + ' · ' + cl.category, pc) + ' ' + BADGE(e.level, e.auto ? '#1e8449' : '#8e44ad') + '</div>' +
  '<div ' + CARD + '><b>① Classification</b>' + TABLE([['Summary', cl.summary], ['Language', cl.language], ['Sentiment', cl.sentiment], ['Churn risk', cl.churn_risk], ['Stored text (PII masked)', cl.masked_message]]) + '</div>' +
  '<div ' + CARD + '><b>② AI draft reply</b> <small>(confidence ' + esc(d.confidence) + '%, sources ' + esc(ctx.kb.join(', ') || 'none') + ')</small>' + P(nl2br(d.reply)) + '</div>' +
  '<div ' + CARD + '><b>③ SLA + escalation</b>' + TABLE([['Team', e.team], ['Respond by', e.respond_by], ['Resolve by', e.resolve_by], ['Auto-sent?', e.auto ? 'Yes' : 'No, waits for a human']]) + '<b>Escalation ladder</b>' + UL(e.ladder) + (e.alert ? P('<b>Alert posted to the support channel:</b> ' + esc(e.alert)) : '') + '</div>' + FOOT;""", title="Ticket triaged", rate=(30, 120))
    return wf.dump()


# ============================================================================================
# BANGLADESH 1 · bKash / Nagad payment reconciliation
# ============================================================================================
SAMPLE_SMS = """You have received Tk 1,450.00 from 01711000111. Ref ORD-1041. Fee Tk 0.00. Balance Tk 12,300.50. TrxID BKX7A1Q2W3 at 02/12/2026 10:15
Money Received. Amount: Tk 3,200.00 Sender: 01822000222 Ref: ORD-1042 TxnID: 7NG4K2M9 Balance: Tk 8,410.00 02/12/2026 11:02
You have received Tk 900.00 from 01933000333. Ref 1043. Fee Tk 0.00. Balance Tk 13,200.50. TrxID BKX9Z8Y7X6 at 02/12/2026 12:40
You have received Tk 1,890.00 from 01544000444. Ref -. Fee Tk 0.00. Balance Tk 15,090.50. TrxID BKX5T4R3E2 at 02/12/2026 13:05
Money Received. Amount: Tk 2,600.00 Sender: 01655000555 Ref: ORD-1046 TxnID: 7NG1A2B3 Balance: Tk 11,010.00 02/12/2026 15:20
You have received Tk 1,450.00 from 01711000111. Ref ORD-1041. Fee Tk 0.00. Balance Tk 16,540.50. TrxID BKX7A1Q2W3 at 02/12/2026 10:15
আপনি ৳৫০০ পেয়েছেন 01766000777 থেকে, রেফ ORD-1047, TrxID BKX3B3N3M3"""
SAMPLE_ORDERS = """ORD-1041, 01711000111, 1450
ORD-1042, 01822000222, 3200
ORD-1043, 01933000333, 950
ORD-1044, 01544000444, 1890
ORD-1045, 01899000999, 2100
ORD-1046, 01655000555, 2600
ORD-1047, 01766000777, 500"""


def bd_payments():
    code_sub("szBdPayParse0001", "BD1 · Payment reconciliation · 1 Parse bKash/Nagad SMS (rules)",
             "## Sub-workflow 1 · SMS parser\nRegex parsers for bKash-style and Nagad-style payment SMS (English and Bangla, Bangla digits converted). Lines it cannot read are sent to the AI fallback.",
             r"""const bn = s => String(s).replace(/[০-৯]/g, d => '০১২৩৪৫৬৭৮৯'.indexOf(d));
const num = s => Number(String(s).replace(/,/g, '')) || 0;
const parsed = [], unparsed = [];
for (const raw of ctx.smsLines) {
  const l = bn(raw);
  const amt = (l.match(/(?:Tk|৳)\s*([\d,]+(?:\.\d+)?)/i) || [])[1];
  const phone = (l.match(/(01[3-9]\d{8})/) || [])[1];
  const trx = (l.match(/(?:TrxID|TxnID)[:\s]*([A-Z0-9]{6,12})/i) || [])[1];
  let ref = (l.match(/(?:Ref|রেফ)[:\s]*([A-Za-z0-9-]+)/i) || [])[1] || '';
  if (ref === '-') ref = '';
  const wallet = /TxnID|Money Received/i.test(l) ? 'Nagad' : 'bKash';
  if (amt && trx) parsed.push({ wallet, amount: num(amt), phone: phone || '', trx: trx.toUpperCase(), ref: ref.toUpperCase(), raw: clip(raw, 200) });
  else unparsed.push(clip(raw, 200));
}
ctx.payments = parsed; ctx.unparsed = unparsed;""")
    code_sub("szBdPayMatch0002", "BD1 · Payment reconciliation · 2 Match payments to orders (rules)",
             "## Sub-workflow 2 · Matcher\nDuplicate TrxID detection, then match by order reference → sender phone → amount. Flags exact, underpaid, overpaid, unmatched payment and unpaid order.",
             r"""const seen = new Set(); const pays = [];
for (const p of ctx.payments) { if (seen.has(p.trx)) { p.status = 'Duplicate TrxID (same SMS twice)'; } else { seen.add(p.trx); } pays.push(p); }
const orders = ctx.orders.map(o => ({ ...o, paid: 0, trx: [] }));
const norm = r => r.replace(/^ORD-?/, '');
for (const p of pays.filter(p => !p.status)) {
  let o = p.ref && orders.find(o => norm(o.id) === norm(p.ref));
  let how = 'order reference';
  if (!o && p.phone) { o = orders.find(o => o.phone === p.phone && o.paid < o.amount); how = 'sender phone'; }
  if (!o) { o = orders.find(o => o.paid === 0 && o.amount === p.amount); how = 'amount only (needs review)'; }
  if (o) { o.paid += p.amount; o.trx.push(p.trx); p.order = o.id; p.how = how; p.status = 'Matched'; } else { p.status = 'Unmatched payment'; }
}
for (const o of orders) o.status = o.paid === 0 ? 'Unpaid' : o.paid < o.amount ? 'Underpaid by ' + (o.amount - o.paid) : o.paid > o.amount ? 'Overpaid by ' + (o.paid - o.amount) : 'Paid in full';
ctx.result = { orders, payments: pays, totals: { expected: orders.reduce((a, o) => a + o.amount, 0), received: pays.filter(p => p.status === 'Matched').reduce((a, p) => a + p.amount, 0) } };""")
    ai_sub("szBdPayReport003", "BD1 · Payment reconciliation · 3 Summary + customer messages (AI)",
           "## Sub-workflow 3 · Report writer\nAI writes the owner's summary (English + Bangla) and polite Bangla messages for customers who underpaid or have not paid.",
           r"""const issues = ctx.result.orders.filter(o => o.status !== 'Paid in full');
""" + gbody("`You are the accounts assistant of a small Bangladeshi online shop. Reconciliation result (sample data): ${JSON.stringify({totals: ctx.result.totals, orders: ctx.result.orders.map(o => ({id: o.id, amount: o.amount, paid: o.paid, status: o.status})), payment_flags: ctx.result.payments.filter(p => p.status !== 'Matched').map(p => ({trx: p.trx, amount: p.amount, status: p.status})), unparsed: ctx.unparsed})}.\nFields: summary_en (3 sentences for the owner), summary_bn (same in Bengali script), customer_messages (one per order that is Unpaid or Underpaid: {order_id, message_bn} polite SMS in Bengali script, max 40 words, mention amount due and the shop's demo bKash merchant 01XXXXXXXXX), actions (3 short bullets for the owner).`",
                   schema=S({"summary_en": STR, "summary_bn": STR, "customer_messages": LIST({"order_id": STR, "message_bn": STR}), "actions": ARR}), temp=0.3),
           "ctx.rep = gjson(r);")
    wf = WF("BD 1 · bKash & Nagad Payment Reconciliation (public demo · main)", "szBdPayMain00001")
    arch_note(wf, "## bKash / Nagad reconciliation\nPayment SMS (forwarded from the merchant phone, or merchant statement CSV) + order list → **SW1** SMS parser (rules) → **SW2** matcher (TrxID, reference, phone, amount) → **SW3** AI summary + Bangla dunning messages.\n\nPublic demo `/form/demo-bkash-reconcile` · sample SMS only (formats are illustrative) · free models.")
    form_trigger(wf, "bKash & Nagad Payment Reconciliation · live demo",
                 "Bangladeshi shops confirm mobile-money payments by reading SMS one by one. Paste payment SMS and your order list: the workflows parse them, catch duplicates and wrong amounts, match each payment to an order and write the follow-up messages. The fields are pre-filled with fake sample data containing a few problems.",
                 "demo-bkash-reconcile", [
                     field("Payment SMS (one per line)", "sms", "textarea", required=True, extra={"defaultValue": SAMPLE_SMS}),
                     field("Orders (order id, customer phone, amount)", "orders", "textarea", required=True, extra={"defaultValue": SAMPLE_ORDERS}),
                 ], [0, 0], "Reconcile")
    main_chain(wf, r"""
const smsLines = String(pick(f, 'sms', 'Payment SMS (one per line)')).split(/\n/).map(s => s.trim()).filter(Boolean).slice(0, 60);
const orders = String(pick(f, 'orders', 'Orders (order id, customer phone, amount)')).split(/\n/).map(s => s.split(/[,;\t]/).map(x => x.trim())).filter(x => x.length >= 3 && x[0]).slice(0, 80)
  .map(x => ({ id: x[0].toUpperCase().slice(0, 20), phone: x[1].replace(/\D/g, '').replace(/^88/, '').slice(-11), amount: Number(x[2].replace(/[^\d.]/g, '')) || 0 }));
if (!smsLines.length || !orders.length) throw new Error('Please paste at least one payment SMS and one order line.');
const ctx = { smsLines, orders };""",
               [("SW1 · Parse SMS (rules)", "szBdPayParse0001"), ("SW2 · Match to orders (rules)", "szBdPayMatch0002"), ("SW3 · Summary + messages (AI)", "szBdPayReport003")],
               r"""
const R = ctx.result, rep = ctx.rep; const ok = s => /Paid in full|Matched/.test(s);
const tag = s => (ok(s) ? '🟢 ' : /Over|amount only/.test(s) ? '🟡 ' : '🔴 ') + esc(s);
const html = '<div style="text-align:center">' + BADGE('Expected ' + R.totals.expected + ' BDT · matched ' + R.totals.received + ' BDT', R.totals.expected === R.totals.received ? '#1e8449' : '#d68910') + '</div>' +
  '<div ' + CARD + '><b>Summary</b>' + P(esc(rep.summary_en)) + P(esc(rep.summary_bn)) + '<b>Owner actions</b>' + UL(rep.actions) + '</div>' +
  '<div ' + CARD + '><b>① Orders</b>' + GRID(['Order', 'Phone', 'Amount', 'Paid', 'Status', 'TrxID'], R.orders.map(o => [esc(o.id), esc(o.phone), esc(o.amount), esc(o.paid), tag(o.status), esc(o.trx.join(', '))])) + '</div>' +
  '<div ' + CARD + '><b>② Payments parsed from SMS</b>' + GRID(['Wallet', 'TrxID', 'Amount', 'Sender', 'Ref', 'Result'], R.payments.map(p => [esc(p.wallet), esc(p.trx), esc(p.amount), esc(p.phone), esc(p.ref), tag(p.status + (p.order ? ' → ' + p.order + ' (' + p.how + ')' : ''))])) +
  (ctx.unparsed.length ? P('<b>Could not parse:</b>') + UL(ctx.unparsed) : '') + '</div>' +
  '<div ' + CARD + '><b>③ Messages queued for customers</b>' + arr(rep.customer_messages).map(m => P('<b>' + esc(m.order_id) + ':</b> ' + esc(m.message_bn))).join('') + '</div>' + FOOT;""", title="Reconciliation report", rate=(25, 100))
    return wf.dump()


# ============================================================================================
# BANGLADESH 2 · Courier tracking aggregator (Pathao / Steadfast / RedX / Paperfly, simulated)
# ============================================================================================
SAMPLE_TRACK = "PTH-112349\nSF-1012356\nRDX-112349\nPPF-22347\nSF-1012347\nPTH-112347\nRDX-112345\nXYZ-1"


def bd_courier():
    code_sub("szBdCourDetect01", "BD2 · Courier tracking · 1 Detect courier (rules)",
             "## Sub-workflow 1 · Courier detector\nRecognises which courier a tracking ID belongs to from its pattern (demo formats) and rejects anything else.",
             r"""const rules = [['Pathao', /^PTH-\d{6}$/i], ['Steadfast', /^SF-\d{7}$/i], ['RedX', /^RDX-\d{6}$/i], ['Paperfly', /^PPF-\d{5}$/i]];
ctx.parcels = ctx.ids.map(id => { const r = rules.find(x => x[1].test(id)); return { id: id.toUpperCase(), courier: r ? r[0] : null }; });""")
    code_sub("szBdCourTrack002", "BD2 · Courier tracking · 2 Fetch + normalise status (simulated APIs)",
             "## Sub-workflow 2 · Tracking adapter\nOne adapter per courier (simulated responses in each courier's own wording) mapped to ONE status model: Picked → In transit → At hub → Out for delivery → Delivered / Returned / On hold. Production: each courier's merchant API.",
             r"""const native = { Pathao: ['Pickup Successful', 'In Transit', 'Reached Sorting Hub', 'Assigned for Delivery', 'Delivered', 'Return', 'On Hold'],
  Steadfast: ['picked', 'in_review', 'at_hub', 'out_for_delivery', 'delivered', 'cancelled', 'hold'],
  RedX: ['pickup-done', 'in-transit', 'received-at-hub', 'delivery-in-progress', 'delivered', 'returned', 'hold'],
  Paperfly: ['Picked', 'Shipment in transit', 'At delivery point', 'On the way to customer', 'Delivered', 'Returned to merchant', 'Hold by customer'] };
const model = ['Picked', 'In transit', 'At hub', 'Out for delivery', 'Delivered', 'Returned', 'On hold'];
const hubs = ['Tejgaon hub', 'Mirpur hub', 'Chattogram hub', 'Sylhet hub', 'Bogura hub', 'Khulna hub'];
const today = Date.now() + 6 * 3600e3;
for (const p of ctx.parcels) {
  if (!p.courier) { p.status = 'Unknown format'; continue; }
  let h = 0; for (const ch of p.id) h = (h * 33 + ch.charCodeAt(0)) % 100003;
  const stage = h % 7; const age = 1 + (h % 6);
  p.native = native[p.courier][stage]; p.status = model[stage]; p.days = age; p.location = hubs[h % hubs.length];
  p.timeline = model.slice(0, Math.min(stage, 4) + 1).filter(s => s !== 'Returned' && s !== 'On hold').map((s, i) => new Date(today - (age - i) * 86400e3).toISOString().slice(0, 10) + ' · ' + s);
  if (stage >= 5) p.timeline.push(new Date(today).toISOString().slice(0, 10) + ' · ' + model[stage]);
  p.exception = stage === 5 ? 'Returned: collect parcel, ask why customer refused' : stage === 6 ? 'On hold ' + age + ' days: call customer' : (stage < 4 && age >= 5 ? 'Delayed: ' + age + ' days without delivery' : '');
}""")
    ai_sub("szBdCourNotify03", "BD2 · Courier tracking · 3 Customer updates in Bangla (AI)",
           "## Sub-workflow 3 · Notifier\nAI writes one short Bangla SMS/WhatsApp update per parcel and an exceptions brief for the merchant.",
           gbody("`You write delivery updates for a Bangladeshi online shop (fictional ShopNest BD). Parcels (sample): ${JSON.stringify(ctx.parcels.filter(p => p.courier).map(p => ({id: p.id, courier: p.courier, status: p.status, location: p.location, days: p.days, exception: p.exception})))}.\nFields: messages (one per parcel: {id, sms} written TO THE CUSTOMER who is waiting for the parcel (never instructions for the merchant), in ${LANG(ctx.language)}, max 30 words, friendly, include courier, tracking ID and what happens next; for Returned or On hold ask the customer to reply or call the shop), merchant_brief (3-4 bullets in English: what needs action today).`",
                 schema=S({"messages": LIST({"id": STR, "sms": STR}), "merchant_brief": ARR}), temp=0.3, fast=True),
           "ctx.n = gjson(r);")
    wf = WF("BD 2 · Courier Tracking Aggregator (public demo · main)", "szBdCourMain0001")
    arch_note(wf, "## One tracking view for every BD courier\nTracking IDs → **SW1** detect courier → **SW2** per-courier adapters normalise statuses (simulated APIs) → **SW3** Bangla customer updates + merchant exceptions brief.\n\nPublic demo `/form/demo-courier-tracking` · simulated tracking data, not connected to real couriers · free models.")
    form_trigger(wf, "Bangladesh Courier Tracking Aggregator · live demo",
                 "Merchants in Bangladesh use several couriers and check each panel separately. Paste tracking IDs (demo formats: PTH-123456 Pathao, SF-1234567 Steadfast, RDX-123456 RedX, PPF-12345 Paperfly) and get one unified status board, exceptions and customer messages. Tracking data is simulated.",
                 "demo-courier-tracking", [
                     field("Tracking IDs (one per line, max 20)", "ids", "textarea", required=True, extra={"defaultValue": SAMPLE_TRACK}),
                     field("Customer message language", "language", "dropdown", options=["Bangla", "English"]),
                 ], [0, 0], "Track all parcels")
    main_chain(wf, r"""
const ids = [...new Set(String(pick(f, 'ids', 'Tracking IDs (one per line, max 20)')).split(/[\s,]+/).map(s => s.trim().slice(0, 30)).filter(Boolean))].slice(0, 20);
if (!ids.length) throw new Error('Please paste at least one tracking ID.');
const ctx = { ids, language: pick(f, 'language', 'Customer message language') || 'Bangla' };""",
               [("SW1 · Detect courier (rules)", "szBdCourDetect01"), ("SW2 · Track + normalise (adapters)", "szBdCourTrack002"), ("SW3 · Customer updates (AI)", "szBdCourNotify03")],
               r"""
const P2 = ctx.parcels, n = ctx.n || {}; const msg = id => (arr(n.messages).find(m => m.id === id) || {}).sms || '';
const icon = s => ({ 'Delivered': '🟢', 'Out for delivery': '🔵', 'Returned': '🔴', 'On hold': '🟠', 'Unknown format': '⚪' })[s] || '🟡';
const counts = {}; P2.forEach(p => counts[p.status] = (counts[p.status] || 0) + 1);
const html = '<div style="text-align:center">' + Object.entries(counts).map(([k, v]) => BADGE(k + ': ' + v, k === 'Delivered' ? '#1e8449' : /Return|Unknown/.test(k) ? '#c0392b' : '#2e86c1')).join(' ') + '</div>' +
  '<div ' + CARD + '><b>Unified status board</b>' + GRID(['Tracking ID', 'Courier', 'Courier says', 'Normalised', 'Where', 'Customer update'], P2.map(p => [esc(p.id), esc(p.courier || '-'), esc(p.native || '-'), icon(p.status) + ' ' + esc(p.status), esc(p.location || ''), esc(msg(p.id))])) + '</div>' +
  '<div ' + CARD + '><b>Needs action today</b>' + UL(arr(n.merchant_brief).concat(P2.filter(p => p.exception).map(p => p.id + ': ' + p.exception))) + '</div>' +
  P2.filter(p => p.timeline).map(p => '<details style="text-align:left;margin:6px 0"><summary>' + esc(p.id) + ' timeline</summary>' + UL(p.timeline) + '</details>').join('') + FOOT;""", title="All parcels", rate=(30, 120))
    return wf.dump()


# ============================================================================================
# BANGLADESH 3 · Mushak 6.3 (VAT challan) extraction + VAT checks + purchase register
# ============================================================================================
SAMPLE_MUSHAK = """গণপ্রজাতন্ত্রী বাংলাদেশ সরকার, জাতীয় রাজস্ব বোর্ড
কর চালানপত্র [মূসক-৬.৩]
নিবন্ধিত ব্যক্তির নাম: নমুনা ট্রেডার্স লিমিটেড (sample)   বিআইএন: ০০০১২৩৪৫৬-০১০১
ঠিকানা: তেজগাঁও শিল্প এলাকা, ঢাকা
ক্রেতার নাম: ডেমো রিটেইল শপ   ক্রেতার বিআইএন: ০০০৬৫৪৩২১-০১০২
চালানপত্র নম্বর: ২০২৬/১১/০৪৫৬   ইস্যুর তারিখ: ২৫/১১/২০২৬
ক্রমিক | পণ্যের বিবরণ | পরিমাণ | একক মূল্য | মোট মূল্য | মূসক হার | মূসকের পরিমাণ | সর্বমোট
১ | এলইডি বাল্ব ১২ওয়াট | ১০০ | ১২০ | ১২,০০০ | ১৫% | ১,৮০০ | ১৩,৮০০
২ | এক্সটেনশন বোর্ড | ২০ | ৪৫০ | ৯,০০০ | ১৫% | ১,২৫০ | ১০,২৫০
মোট: ২১,০০০ | মূসক: ৩,০৫০ | সর্বমোট: ২৪,০৫০"""


def bd_mushak():
    wf = WF("BD3 · Mushak 6.3 · 1 Extract challan (free vision/text AI)", "szBdVatExtract01")
    wf.note("## Sub-workflow 1 · Extractor\nReads a Mushak-6.3 tax challan (photo or text, Bangla digits). Photo → Nemotron VL :free (Gemma fallback). Text → Groq gpt-oss (OpenRouter fallback).", [-460, -300], 440, 220)
    wf.sub_trigger([0, 0])
    schema = S({"seller_name": STR, "seller_bin": STR, "buyer_name": STR, "buyer_bin": STR, "challan_no": STR, "issue_date": STR,
                "items": LIST({"description": STR, "quantity": NUM, "unit_price": NUM, "value": NUM, "vat_rate": NUM, "vat_amount": NUM, "sd_amount": NUM}),
                "total_value": NUM, "total_vat": NUM, "total_sd": NUM, "grand_total": NUM, "is_mushak_6_3": BOOL, "confidence": NUM})
    wf.code("Brief", "const ctx = $input.first().json.ctx || {};\n" + r"""const instr = 'You read Bangladeshi VAT tax challans (Mushak-6.3, may be in Bangla with Bangla digits). Extract exactly as printed, converting all Bangla digits to English digits, numbers without commas. Fields: seller_name, seller_bin, buyer_name, buyer_bin, challan_no, issue_date (YYYY-MM-DD), items (array of {description, quantity, unit_price, value, vat_rate (percent number), vat_amount, sd_amount (Supplementary Duty only, 0 if the challan has no SD column; never the line total)}),  total_value, total_vat, total_sd (Supplementary Duty total, 0 if none), grand_total, is_mushak_6_3 (true/false), confidence (0-100).';
const parts = [{ type: 'text', text: instr }, { type: 'image_url', image_url: { url: ctx.image || 'data:,' } }];
""" + gbody("''", schema=schema, temp=0.0, parts_js="parts") + "\nconst vbody = gbody;\n" + r"""const tprompt = instr + '\n\nDocument text:\n' + ctx.text;
""" + gbody("tprompt", schema=schema, temp=0.0).replace("const prompt", "const prompt2").replace("prompt + ", "prompt2 + ").replace("const _jp", "const _jp2").replace("content: _jp", "content: _jp2").replace("const gbody", "const tbody").replace("gbody.response_format", "tbody.response_format") + r"""
const hasImage = !!ctx.image; ctx.image = ctx.image ? '[image omitted]' : '';
return [{ json: { ctx, vbody, tbody, hasImage } }];""", [220, 0])
    wf.add("Photo or text?", "n8n-nodes-base.if", 2.2, {
        "conditions": {"options": {"caseSensitive": True, "typeValidation": "loose", "version": 2},
                       "conditions": [{"id": "c1", "leftValue": "={{ $json.hasImage }}", "rightValue": "", "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                       "combinator": "and"}, "options": {}}, [440, 0])
    wf.llm("Free vision LLM (Nemotron VL → Gemma :free)", [660, -160], body_field="vbody", vision=True)
    wf.llm("Free LLM (Groq gpt-oss → OpenRouter :free)", [660, 160], body_field="tbody")
    wf.code("Parse", "const ctx = $('Brief').first().json.ctx; const r = $input.first().json;\nctx.x = gjson(r);\nreturn [{ json: { ctx } }];", [900, 0])
    wf.chain("Called by parent workflow", "Brief", "Photo or text?")
    wf.link("Photo or text?", "Free vision LLM (Nemotron VL → Gemma :free)", 0)
    wf.link("Photo or text?", "Free LLM (Groq gpt-oss → OpenRouter :free)", 1)
    wf.link("Free vision LLM (Nemotron VL → Gemma :free)", "Parse")
    wf.link("Free LLM (Groq gpt-oss → OpenRouter :free)", "Parse")
    wf.dump()
    code_sub("szBdVatCheck0002", "BD3 · Mushak 6.3 · 2 VAT rules engine",
             "## Sub-workflow 2 · VAT checks\nBIN format, mandatory fields, allowed VAT rates (15 / 10 / 7.5 / 5 %), line and total arithmetic, challan date window for input tax credit, and the credit you can claim.",
             r"""const x = ctx.x || {}; const n = v => Number(String(v ?? '').replace(/[০-৯]/g, d => '০১২৩৪৫৬৭৮৯'.indexOf(d)).replace(/[^\d.-]/g, '')) || 0;
const bin = s => String(s || '').replace(/[০-৯]/g, d => '০১২৩৪৫৬৭৮৯'.indexOf(d)).replace(/\s/g, '');
const near = (a, b) => Math.abs(a - b) <= Math.max(1, Math.abs(b) * 0.005);
const checks = []; const add = (name, ok, detail) => checks.push({ name, ok, detail });
// sanity: free models sometimes copy the grand total into total_sd
{ const it = arr(x.items);
  it.forEach(i => { if (n(i.sd_amount) && near(n(i.value) + n(i.vat_amount), n(i.sd_amount))) i.sd_amount = 0; }); // line total copied into SD
  const sdSum = it.reduce((a, i) => a + n(i.sd_amount), 0);
  if (!near(n(x.total_sd), sdSum) && near(n(x.total_value) + n(x.total_vat) + sdSum, n(x.grand_total))) x.total_sd = sdSum; }
const binOk = s => /^\d{9}(-?\d{4})?$/.test(bin(s));
add('Document is Mushak-6.3', String(x.is_mushak_6_3) === 'true', String(x.is_mushak_6_3) === 'true' ? 'tax challan detected' : 'not recognised as Mushak-6.3, input tax credit needs a 6.3 challan');
add('Seller BIN valid format', binOk(x.seller_bin), bin(x.seller_bin) || 'missing');
add('Buyer BIN present + valid', binOk(x.buyer_bin), bin(x.buyer_bin) || 'missing, credit can only be claimed against your own BIN');
add('Challan number + date present', !!(x.challan_no && x.issue_date), (x.challan_no || '?') + ' · ' + (x.issue_date || '?'));
const items = arr(x.items); const rates = [15, 10, 7.5, 5, 0];
const badRate = items.filter(i => !rates.includes(n(i.vat_rate)));
add('VAT rates allowed (15/10/7.5/5/0 %)', badRate.length === 0, badRate.length ? badRate.map(i => i.description + ' ' + i.vat_rate + '%').join(', ') : items.length + ' line(s) OK');
const badVat = items.filter(i => !near(n(i.value) * n(i.vat_rate) / 100, n(i.vat_amount)));
add('Line VAT = value × rate', badVat.length === 0, badVat.length ? badVat.map(i => i.description + ': expected ' + (n(i.value) * n(i.vat_rate) / 100).toFixed(2) + ', printed ' + n(i.vat_amount)).join('; ') : 'all lines correct');
const sv = items.reduce((a, i) => a + n(i.value), 0), svat = items.reduce((a, i) => a + n(i.vat_amount), 0);
add('Totals add up', near(sv, n(x.total_value)) && near(svat, n(x.total_vat)) && near(n(x.total_value) + n(x.total_vat) + n(x.total_sd), n(x.grand_total)), 'value ' + sv + ' / VAT ' + svat + ' vs printed ' + n(x.total_value) + ' / ' + n(x.total_vat) + ' / grand ' + n(x.grand_total));
let ageOk = true, ageTxt = 'date not readable';
if (/^\d{4}-\d{2}-\d{2}$/.test(x.issue_date || '')) { const days = Math.round((Date.now() - Date.parse(x.issue_date)) / 86400e3); ageOk = days >= -1 && days <= 120; ageTxt = days + ' days old (credit window used here: 4 tax periods ≈ 120 days, simplified)'; }
add('Within input-tax-credit window', ageOk, ageTxt);
const correctVat = items.reduce((a, i) => a + n(i.value) * n(i.vat_rate) / 100, 0);
const eligible = checks.every(c => c.ok);
const hold = !eligible && checks.filter(c => /Mushak|Buyer BIN|window/.test(c.name)).every(c => c.ok);
ctx.vat = { checks, eligible, hold, claimable: eligible ? Math.min(correctVat, n(x.total_vat)) : 0, held_pending_correction: hold ? Math.min(correctVat, n(x.total_vat)) : 0, correctVat, printedVat: n(x.total_vat) };""")
    ai_sub("szBdVatLedger003", "BD3 · Mushak 6.3 · 3 Purchase register (Mushak-6.1) entry + explanation",
           "## Sub-workflow 3 · Register writer\nAI writes the Mushak-6.1 purchase-register row, a Bangla explanation for the accountant and the e-mail to the supplier when the challan is wrong.",
           gbody("`You help a Bangladeshi accountant. All amounts are Bangladeshi Taka (write টাকা or ৳, never rupee/রুপি). Extracted challan: ${JSON.stringify(ctx.x)}. VAT checks: ${JSON.stringify(ctx.vat)}.\nFields: register_row ({date, supplier, supplier_bin, challan_no, value, vat, sd, input_tax_credit} for the Mushak-6.1 purchase register; input_tax_credit = claimable amount), explanation_bn (3-4 sentences in Bengali script for the accountant), supplier_email (English; REQUIRED if any check has ok=false: ask the supplier for a corrected Mushak-6.3 and name the exact error and the correct figure; empty only if every check passed).`",
                 schema=S({"register_row": S({"date": STR, "supplier": STR, "supplier_bin": STR, "challan_no": STR, "value": NUM, "vat": NUM, "sd": NUM, "input_tax_credit": NUM}), "explanation_bn": STR, "supplier_email": STR}), temp=0.2, fast=True),
           "ctx.led = gjson(r);\nconst rr = ctx.led.register_row = ctx.led.register_row || {};\nconst N = v => Number(String(v ?? '').replace(/[^\\d.-]/g, '')) || 0;\nObject.assign(rr, { value: N(ctx.x.total_value), vat: N(ctx.x.total_vat), sd: N(ctx.x.total_sd), input_tax_credit: ctx.vat.claimable });")
    wf = WF("BD 3 · Mushak 6.3 VAT Challan Extraction (public demo · main)", "szBdVatMain00001")
    arch_note(wf, "## Mushak-6.3 → VAT checks → purchase register\nChallan photo/text → **SW1** AI extraction (Bangla digits) → **SW2** VAT rules engine (BIN, rates, maths, credit window) → **SW3** Mushak-6.1 register row + Bangla explanation + supplier correction e-mail.\n\nPublic demo `/form/demo-mushak-vat` · simplified rules, not tax advice · free models.")
    form_trigger(wf, "Mushak-6.3 VAT Challan Reader · live demo",
                 "Upload a photo of a Mushak-6.3 tax challan, or leave it empty to use the built-in sample challan (Bangla, with a hidden VAT mistake). The workflows extract it, check VAT rules and prepare the purchase-register (Mushak-6.1) entry. Simplified rules for demonstration, not tax advice. Do not upload real confidential invoices.",
                 "demo-mushak-vat", [
                     field("Challan photo (JPG, PNG or WEBP, optional)", "doc", "file", extra={"multipleFiles": False, "acceptFileTypes": ".jpg,.jpeg,.png,.webp"}),
                     field("…or paste challan text", "text", "textarea", placeholder="Leave empty to use the sample challan"),
                 ], [0, 0], "Read challan")
    main_chain(wf, r"""
const item = $input.first(); const binKey = Object.keys(item.binary || {})[0];
const ctx = { source: 'built-in sample challan', text: '', image: '' };
if (binKey) {
  const bin = item.binary[binKey]; const mime = String(bin.mimeType || '');
  if (!/^image\/(jpeg|png|webp)$/.test(mime)) throw new Error('Please upload a JPG, PNG or WEBP photo.');
  const buf = await this.helpers.getBinaryDataBuffer(0, binKey);
  if (buf.length > 8 * 1024 * 1024) throw new Error('Please upload a photo under 8 MB.');
  ctx.image = 'data:' + mime + ';base64,' + buf.toString('base64'); ctx.source = 'uploaded photo';
} else {
  const t = clip(pick(f, 'text', '…or paste challan text'), 5000).trim();
  ctx.text = t.length > 40 ? t : """ + json.dumps(SAMPLE_MUSHAK, ensure_ascii=False) + r"""; if (t.length > 40) ctx.source = 'pasted text';
}""", [("SW1 · Extract challan (AI)", "szBdVatExtract01"), ("SW2 · VAT rules engine", "szBdVatCheck0002"), ("SW3 · Register entry + explanation (AI)", "szBdVatLedger003")],
               r"""
const x = ctx.x, v = ctx.vat, l = ctx.led, rr = l.register_row || {};
const html = '<div style="text-align:center">' + BADGE(v.eligible ? 'Input tax credit claimable: ' + Math.round(v.claimable) + ' BDT' : v.hold ? 'Credit on hold (' + Math.round(v.held_pending_correction) + ' BDT) until the supplier corrects the challan' : 'Not eligible for input tax credit', v.eligible ? '#1e8449' : v.hold ? '#d68910' : '#c0392b') + '</div>' +
  '<div ' + CARD + '><b>① Extracted (' + esc(ctx.source) + ', confidence ' + esc(x.confidence) + '%)</b>' + TABLE([['Seller', x.seller_name], ['Seller BIN', x.seller_bin], ['Buyer', x.buyer_name], ['Buyer BIN', x.buyer_bin], ['Challan', x.challan_no], ['Date', x.issue_date], ['Value / VAT / SD', x.total_value + ' / ' + x.total_vat + ' / ' + (x.total_sd || 0)], ['Grand total', x.grand_total]]) +
  GRID(['Item', 'Qty', 'Value', 'VAT %', 'VAT'], arr(x.items).map(i => [esc(i.description), esc(i.quantity), esc(i.value), esc(i.vat_rate), esc(i.vat_amount)])) + '</div>' +
  '<div ' + CARD + '><b>② VAT checks</b>' + v.checks.map(c => P((c.ok ? '✅ ' : '❌ ') + '<b>' + esc(c.name) + '</b> — ' + esc(c.detail))).join('') + P('Correct VAT by rate: <b>' + v.correctVat.toFixed(2) + '</b> · printed: <b>' + v.printedVat + '</b>') + '</div>' +
  '<div ' + CARD + '><b>③ Mushak-6.1 purchase register row</b>' + GRID(['Date', 'Supplier', 'BIN', 'Challan', 'Value', 'VAT', 'SD', 'Credit'], [[rr.date, rr.supplier, rr.supplier_bin, rr.challan_no, rr.value, rr.vat, rr.sd, rr.input_tax_credit].map(esc)]) + P(esc(l.explanation_bn)) +
  (l.supplier_email ? '<b>E-mail to supplier</b>' + P(nl2br(l.supplier_email)) : '') + '</div>' +
  P('<small>Simplified VAT rules for demonstration only, not tax advice. Production versions follow the current VAT & SD Act 2012 rules with your accountant.</small>') + FOOT;""", title="Challan processed", rate=(20, 80))
    return wf.dump()


# ============================================================================================
# BANGLADESH 4 · RMG buyer PO → TNA calendar → follow-ups
# ============================================================================================
SAMPLE_PO = """Subject: New PO 4500-7781 / Style NB-2231 Men's Basic Crew Tee (sample)
Dear Merchandiser,
Please find our purchase order for style NB-2231, men's basic crew neck T-shirt, 100% cotton single jersey 160 GSM.
Quantity: 24,000 pcs, colours Navy 12,000 / Heather Grey 8,000 / White 4,000, sizes S-XXL ratio 1:2:3:3:1.
FOB Chattogram USD 2.35/pc, payment by LC at sight. Ex-factory: 2027-02-20, shipment by sea to Hamburg.
Lab dips needed in 7 days, PP sample approval mandatory before bulk cutting. Third-party final inspection by an independent agency.
Best regards, Anna (Sample Buyer GmbH, fictional)"""


def bd_rmg():
    ai_sub("szBdRmgPoExtr001", "BD4 · RMG PO · 1 Extract purchase order (AI)",
           "## Sub-workflow 1 · PO extractor\nReads a buyer e-mail / PO text and returns structured order data: buyer, style, quantities, colour and size breakdown, price, ex-factory date, terms.",
           gbody("`You are an RMG merchandising assistant in Bangladesh. Extract the purchase order from this buyer e-mail (sample data):\n${ctx.po}\n\nFields: buyer, po_number, style, description, fabric, quantity (number), colours (list of {colour, qty}), size_ratio, fob_price_usd (number), payment_terms, ex_factory_date (YYYY-MM-DD), ship_mode, destination, special_requirements (list), missing_info (list of anything a merchandiser must still ask).`",
                 schema=S({"buyer": STR, "po_number": STR, "style": STR, "description": STR, "fabric": STR, "quantity": NUM, "colours": LIST({"colour": STR, "qty": NUM}), "size_ratio": STR,
                           "fob_price_usd": NUM, "payment_terms": STR, "ex_factory_date": STR, "ship_mode": STR, "destination": STR, "special_requirements": ARR, "missing_info": ARR}), temp=0.1),
           "ctx.o = gjson(r);")
    code_sub("szBdRmgTna000002", "BD4 · RMG PO · 2 Build TNA calendar (rules)",
             "## Sub-workflow 2 · TNA engine\nBackward-schedules the Time & Action calendar from the ex-factory date with standard knit lead times and sewing capacity, then rates each milestone green / amber / red.",
             r"""const o = ctx.o || {}; const qty = Number(o.quantity) || 0; const cap = ctx.capacity || 3000;
const exf = /^\d{4}-\d{2}-\d{2}$/.test(o.ex_factory_date || '') ? Date.parse(o.ex_factory_date) : Date.now() + 75 * 86400e3;
const sewDays = Math.max(3, Math.ceil(qty / cap));
// [milestone, days before ex-factory]
const plan = [['Order confirmation + PI', null, 0], ['Lab dip submission', null, 7], ['Lab dip approval', null, 14], ['Yarn / fabric booking', null, 10], ['Fit / PP sample submission', null, 21], ['PP sample approval', null, 28], ['Bulk fabric in-house', null, 30], ['Trims & accessories in-house', null, 30],
  ['Cutting start', null, 33], ['Sewing start', null, 34], ['Sewing finish', null, 34 + sewDays], ['Finishing + packing', null, 37 + sewDays], ['Final inspection (3rd party)', null, 39 + sewDays], ['Ex-factory', null, 40 + sewDays]];
// forward-calc earliest dates from today using offsets; compare with deadline
const today = Date.now() + 6 * 3600e3; const lastOffset = plan[plan.length - 1][2];
const slack = Math.floor((exf - today) / 86400e3) - lastOffset;
const day = t => new Date(t).toISOString().slice(0, 10);
ctx.tna = plan.map(([m, , off], i) => { const planned = today + (off + Math.max(0, slack) * (off / lastOffset)) * 86400e3; return { milestone: m, planned: day(i === plan.length - 1 ? Math.max(exf, planned) : planned), earliest: day(today + off * 86400e3) }; });
ctx.tnaInfo = { sewDays, capacity: cap, slackDays: slack, rag: slack >= 10 ? 'Green' : slack >= 0 ? 'Amber' : 'Red', value_usd: Math.round(qty * (Number(o.fob_price_usd) || 0)),
  note: slack < 0 ? 'Ex-factory date is ' + (-slack) + ' days too early for standard lead times: negotiate date, split shipment or add a sewing line.' : slack < 10 ? 'Tight: only ' + slack + ' days of buffer.' : slack + ' days of buffer.' };""")
    ai_sub("szBdRmgFollow003", "BD4 · RMG PO · 3 Buyer + supplier follow-ups (AI)",
           "## Sub-workflow 3 · Follow-up writer\nWrites the order acknowledgement to the buyer, fabric booking e-mail to the mill, internal task list for the merchandising team and the first weekly status update.",
           gbody("`You are a senior merchandiser at a Bangladeshi knit garment factory (fictional Demo Apparels Ltd). PO: ${JSON.stringify(ctx.o)}. TNA: ${JSON.stringify(ctx.tna)} Info: ${JSON.stringify(ctx.tnaInfo)}.\nFields: buyer_ack_email (professional English, max 140 words, confirm key terms, list missing info as questions, mention TNA risk honestly), mill_booking_email (to the fabric mill, max 90 words), team_tasks (5 bullets with owner role and due date), weekly_update (max 80 words), team_brief_bn (3 sentences in Bengali script for the floor team).`",
                 schema=S({"buyer_ack_email": STR, "mill_booking_email": STR, "team_tasks": ARR, "weekly_update": STR, "team_brief_bn": STR}), temp=0.4),
           "ctx.fu = gjson(r);")
    wf = WF("BD 4 · RMG Buyer PO → TNA → Follow-ups (public demo · main)", "szBdRmgMain00001")
    arch_note(wf, "## RMG order follow-up automation\nBuyer e-mail / PO → **SW1** AI PO extraction → **SW2** TNA backward scheduling + RAG risk → **SW3** buyer acknowledgement, mill booking, team tasks, weekly update.\n\nPublic demo `/form/demo-rmg-tna` · fictional buyer and factory · free models.")
    form_trigger(wf, "RMG Buyer PO → TNA Calendar · live demo",
                 "Garment merchandisers in Bangladesh rebuild TNA sheets and chase e-mails by hand for every PO. Paste a buyer PO e-mail (sample pre-filled, fictional) and get structured order data, a Time & Action calendar with risk rating, and ready follow-up e-mails.",
                 "demo-rmg-tna", [
                     field("Buyer PO e-mail", "po", "textarea", required=True, extra={"defaultValue": SAMPLE_PO}),
                     field("Sewing capacity for this style (pcs/day)", "capacity", "number", placeholder="3000"),
                 ], [0, 0], "Build TNA")
    main_chain(wf, r"""
const po = clip(pick(f, 'po', 'Buyer PO e-mail'), 5000).trim();
if (po.length < 80) throw new Error('Please paste the buyer PO e-mail (at least a few lines).');
const ctx = { po, capacity: Math.min(50000, Math.max(200, Number(pick(f, 'capacity', 'Sewing capacity for this style (pcs/day)')) || 3000)) };""",
               [("SW1 · Extract PO (AI)", "szBdRmgPoExtr001"), ("SW2 · TNA calendar (rules)", "szBdRmgTna000002"), ("SW3 · Follow-ups (AI)", "szBdRmgFollow003")],
               r"""
const o = ctx.o, t = ctx.tnaInfo, fu = ctx.fu;
const rc = { Green: '#1e8449', Amber: '#d68910', Red: '#c0392b' }[t.rag];
const html = '<div style="text-align:center">' + BADGE('TNA risk: ' + t.rag + ' · ' + t.note, rc) + '</div>' +
  '<div ' + CARD + '><b>① Purchase order</b>' + TABLE([['Buyer', o.buyer], ['PO / style', o.po_number + ' / ' + o.style], ['Item', o.description], ['Fabric', o.fabric], ['Quantity', o.quantity + ' pcs (' + arr(o.colours).map(c => c.colour + ' ' + c.qty).join(', ') + ')'], ['Sizes', o.size_ratio], ['FOB', 'USD ' + o.fob_price_usd + ' · order value USD ' + t.value_usd.toLocaleString('en-US')], ['Terms', o.payment_terms], ['Ex-factory', o.ex_factory_date + ' · ' + o.ship_mode + ' → ' + o.destination]]) +
  (arr(o.missing_info).length ? '<b>Still to ask the buyer:</b>' + UL(o.missing_info) : '') + '</div>' +
  '<div ' + CARD + '><b>② TNA calendar</b> <small>(sewing ' + t.sewDays + ' days at ' + t.capacity + ' pcs/day)</small>' + GRID(['Milestone', 'Planned date', 'Earliest possible'], ctx.tna.map(m => [esc(m.milestone), esc(m.planned), esc(m.earliest)])) + '</div>' +
  '<div ' + CARD + '><b>③ Follow-ups</b>' + H('To buyer') + P(nl2br(fu.buyer_ack_email)) + H('To fabric mill') + P(nl2br(fu.mill_booking_email)) + H('Team tasks') + UL(fu.team_tasks) + H('Weekly update') + P(nl2br(fu.weekly_update)) + H('ফ্লোর টিম ব্রিফ') + P(esc(fu.team_brief_bn)) + '</div>' + FOOT;""", title="PO + TNA ready", rate=(15, 60))
    return wf.dump()


ALL = {"lead": lead_pipeline, "cod": ecom_cod, "repurpose": repurpose, "triage": triage,
       "bkash": bd_payments, "courier": bd_courier, "mushak": bd_mushak, "rmg": bd_rmg}

if __name__ == "__main__":
    keys = sys.argv[1:] or list(ALL)
    for k in keys:
        ALL[k]()
    print("built", keys, "into", OUT)
