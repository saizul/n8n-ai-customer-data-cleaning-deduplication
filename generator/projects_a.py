#!/usr/bin/env python3
"""Fork-A projects for saizul.com (FREE models only, sample data only):
  hr  = AI Resume Screening & Interview Scheduling (main + 3 subs)
  seo = AI SEO Audit & Content Brief Pipeline     (main + 3 subs)
Each main workflow has 3 entry points: n8n Form, GET webhook (custom web UI) and POST webhook (JSON API for the UI).
Usage: SZ_OUT=outdir python3 projects_a.py [hr seo]
"""
import sys, uuid
from szlib import *
from projects import ai_sub, code_sub, arch_note
import ui_a


def webhook(wf, name, path, method, pos):
    opts = {"allowedOrigins": "*"} if method == "POST" else {}
    return wf.add(name, "n8n-nodes-base.webhook", 2, {
        "httpMethod": method, "path": path, "responseMode": "responseNode", "options": opts,
    }, pos, webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, "sz-" + path + method)))


def respond_html(wf, name, html, pos):
    return wf.add(name, "n8n-nodes-base.respondToWebhook", 1.1, {
        "respondWith": "text", "responseBody": html,
        "options": {"responseHeaders": {"entries": [{"name": "Content-Type", "value": "text/html; charset=utf-8"},
                                                    {"name": "Cache-Control", "value": "public, max-age=300"}]}}}, pos)


def respond_json(wf, name, pos):
    return wf.add(name, "n8n-nodes-base.respondToWebhook", 1.1, {
        "respondWith": "json", "responseBody": "={{ JSON.stringify($json.api) }}",
        "options": {"responseHeaders": {"entries": [{"name": "Cache-Control", "value": "no-store"}]}}}, pos)


def if_api(wf, pos):
    return wf.add("Came from the web UI?", "n8n-nodes-base.if", 2.2, {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                       "conditions": [{"id": "via-api", "leftValue": "={{ $json.via }}", "rightValue": "api",
                                       "operator": {"type": "string", "operation": "equals"}}], "combinator": "and"},
        "options": {}}, pos)


def multi_main(wf, ui_path, api_path, ui_html, start_js, calls, render_js, title, rate=(20, 80), mid_code=None):
    """3 entry points -> Start -> subs (-> optional mid code) -> Render -> IF api -> Respond JSON | form completion.
    calls: list of (label, wid, each). Errors anywhere continue as {error} items and are reported nicely."""
    webhook(wf, "Web UI (GET)", ui_path, "GET", [0, -360])
    respond_html(wf, "Serve the web UI", ui_html, [220, -360])
    wf.link("Web UI (GET)", "Serve the web UI")
    webhook(wf, "Web UI API (POST)", api_path, "POST", [0, 200])
    wf.code("Start + validate", RATE(*rate) + r"""
const j = $input.first().json;
const via = (j.headers && j.body !== undefined) ? 'api' : 'form';
const f = via === 'api' ? (typeof j.body === 'string' ? JSON.parse(j.body || '{}') : (j.body || {})) : j;
const t0 = Date.now();
""" + start_js, [220, 0])
    wf.nodes[-1]["onError"] = "continueRegularOutput"
    wf.sub_trigger([0, 0], name="Called by the form entry workflow")
    wf.link("Called by the form entry workflow", "Start + validate")
    wf.link("Web UI API (POST)", "Start + validate")
    prev, x = "Start + validate", 220
    names = ["Start + validate"]
    for label, wid, each in calls:
        x += 220
        n = wf.call(label, wid, [x, 0], each=each)
        wf.nodes[-1]["onError"] = "continueRegularOutput"
        wf.link(prev, n); prev = n; names.append(n)
        if mid_code and mid_code[0] == label:
            x += 220
            m = wf.code(mid_code[1], mid_code[2], [x, 0])
            wf.nodes[-1]["onError"] = "continueRegularOutput"
            wf.link(prev, m); prev = m; names.append(m)
    x += 220
    errs = "[" + ",".join('"%s"' % n for n in names) + "]"
    wf.code("Render result", r"""
let err = '';
for (const n of %s) { try { const its = $(n).all(); if (its.length && its.every(it => it.json && it.json.error && !it.json.ctx)) { const e = its[0].json.error; err = String(e.message || e); } } catch (e) {} if (err) break; }
if (!err && !($input.first().json || {}).ctx) err = String((($input.first().json || {}).error) || 'The pipeline failed.');
const via = (() => { try { const s = $('Start + validate').first().json; return (s.ctx && s.ctx.via) || s.via || ($('Web UI API (POST)').isExecuted ? 'api' : 'form'); } catch (e) { return 'form'; } })();
const clean = m => String(m).replace(/^.*?Error:\s*/,'').replace(/\s*\[.*$/,'').slice(0, 300);
if (err) {
  const msg = clean(err);
  return [{ json: { via, api: { ok: false, error: msg }, html: '<div ' + CARD + '><b>Something went wrong</b>' + P(esc(msg)) + P('Please go back and try again in a minute.') + '</div>' + FOOT } }];
}
const ctx = $input.first().json.ctx;
""" % errs + render_js + "\nreturn [{ json: { via, html, api: { ok: true, result } } }];", [x, 0])
    wf.link(prev, "Render result")
    if_api(wf, [x + 220, 0])
    wf.link("Render result", "Came from the web UI?")
    respond_json(wf, "Answer the web UI (JSON)", [x + 440, -120])
    wf.link("Came from the web UI?", "Answer the web UI (JSON)", 0)
    wf.add("Return result to the form", "n8n-nodes-base.noOp", 1, {}, [x + 440, 120])
    wf.link("Came from the web UI?", "Return result to the form", 1)


def form_entry(wid, name, main_id, title, desc, path, fields, button, result_title):
    """n8n Form Trigger cannot share a workflow with Respond to Webhook nodes, so the form lives in its own small workflow."""
    from szlib import completion
    f = WF(name, wid)
    f.note("## Form entry\nPublic n8n form `/form/" + path + "`. It hands the answers to the main pipeline workflow (which also serves the custom web UI and its JSON API) and shows the result page.", [-460, -300], 440, 200)
    form_trigger(f, title, desc, path, fields, [0, 0], button)
    f.call("Run the main pipeline", main_id, [220, 0])
    completion(f, "Show result", "={{ $json.html }}", [440, 0], result_title)
    f.chain("Demo form", "Run the main pipeline", "Show result")
    return f.dump()


# ============================================================================================
# A1 · AI Resume Screening & Interview Scheduling
# ============================================================================================
GUARD = "if (!ctx || !ctx.job) throw new Error('Skipped because an earlier step failed.');\n"


def hr():
    ai_sub("szCsHrParseCv001", "CS5 · Resume screening · 1 Parse CV into a profile (AI)",
           "## Sub-workflow 1 · CV parser\nCalled once per candidate. A fast free model turns raw CV text into a structured profile (skills, roles with dates, education). Code then cleans the result: numbers clamped, lists de-duplicated, dates checked.",
           GUARD + gbody("`You are a CV parser for a recruitment team. Extract facts only, never invent. CV text (contact details already masked):\n<<<${ctx.cand.text}>>>\nFields: name (as written, or \"Candidate ${ctx.cand.label}\"), headline (one line), location, total_years_experience (number, sum of professional roles, internships count half), current_role, skills (list of technical and domain skills, max 25, short names), experience (list, newest first, each {title, company, start (YYYY-MM or YYYY), end (YYYY-MM, YYYY or present), highlights (max 3 short strings)}), education (list of {degree, institute, year}), certifications (list), languages (list), notice_or_availability (string or empty), summary (one neutral sentence).`",
                         schema=S({"name": STR, "headline": STR, "location": STR, "total_years_experience": NUM, "current_role": STR, "skills": ARR,
                                   "experience": LIST({"title": STR, "company": STR, "start": STR, "end": STR, "highlights": ARR}),
                                   "education": LIST({"degree": STR, "institute": STR, "year": STR}), "certifications": ARR, "languages": ARR,
                                   "notice_or_availability": STR, "summary": STR}), temp=0.1, fast=True),
           r"""const p = gjson(r);
const uniq = a => [...new Set(arr(a).map(x => String(x).trim()).filter(Boolean))];
p.name = clip(p.name || ('Candidate ' + ctx.cand.label), 80); p.skills = uniq(p.skills).slice(0, 25);
p.total_years_experience = Math.max(0, Math.min(45, Math.round((Number(p.total_years_experience) || 0) * 10) / 10));
p.experience = arr(p.experience).slice(0, 10).map(e => ({ title: clip(e.title, 80), company: clip(e.company, 80), start: clip(e.start, 10), end: clip(e.end, 10), highlights: arr(e.highlights).slice(0, 3).map(h => clip(h, 200)) }));
p.education = arr(p.education).slice(0, 4); p.certifications = uniq(p.certifications).slice(0, 8); p.languages = uniq(p.languages).slice(0, 6);
ctx.profile = p;""")

    ai_sub("szCsHrScoreJd002", "CS5 · Resume screening · 2 Score against the job (AI rubric + rules)",
           "## Sub-workflow 2 · Explainable scoring\nThe AI fills a fixed rubric (must-have skills 40, relevant experience 25, nice-to-have 15, education 10, communication 10) and must quote evidence for every line. Code recomputes the total, clamps every line, and adds rule-based flags the AI cannot override: employment gaps over 6 months, short tenures, missing must-have keywords.",
           GUARD + gbody("`You are a fair, strict technical recruiter. Score this candidate against the job. Judge only skills, experience and evidence. Ignore name, gender, age, religion, nationality, photo, address and university prestige.\nJOB DESCRIPTION:\n<<<${ctx.job}>>>\nCANDIDATE PROFILE: ${JSON.stringify(ctx.profile)}\nRubric (use exactly these 5 criteria and max points): Must-have skills 40, Relevant experience 25, Nice-to-have skills 15, Education and certifications 10, Communication and presentation of the CV 10.\nFields: rubric (exactly 5 items {criterion, points (number), max (number), evidence (short quote or fact from the CV, or 'no evidence')}), matched_skills (job skills the candidate clearly has), missing_skills (must-have or important job skills not shown), strengths (2-3 short bullets), red_flags (0-3 short bullets, only real concerns such as overqualification, salary or notice mismatch, vague claims), summary (one sentence verdict), job_title (the job title from the description), must_have_keywords (3-8 short must-have skill keywords from the job).`",
                         schema=S({"rubric": LIST({"criterion": STR, "points": NUM, "max": NUM, "evidence": STR}), "matched_skills": ARR, "missing_skills": ARR,
                                   "strengths": ARR, "red_flags": ARR, "summary": STR, "job_title": STR, "must_have_keywords": ARR}), temp=0.1),
           r"""const s = gjson(r); const p = ctx.profile;
const MAX = [['Must-have skills', 40], ['Relevant experience', 25], ['Nice-to-have skills', 15], ['Education and certifications', 10], ['Communication and presentation of the CV', 10]];
const got = arr(s.rubric);
s.rubric = MAX.map(([c, m], i) => { const g = got.find(x => String(x.criterion || '').toLowerCase().startsWith(c.toLowerCase().slice(0, 8))) || got[i] || {};
  return { criterion: c, max: m, points: Math.max(0, Math.min(m, Math.round(Number(g.points) || 0))), evidence: clip(g.evidence || 'no evidence', 220) }; });
let score = s.rubric.reduce((a, x) => a + x.points, 0);
// ---- rules the AI cannot override
const flags = []; const ym = (v, end) => { const m = String(v || '').match(/(\d{4})(?:-(\d{1,2}))?/); if (/present|current|now/i.test(v)) return Date.now(); return m ? Date.UTC(+m[1], (m[2] ? +m[2] : (end ? 12 : 1)) - 1, end ? 28 : 1) : null; };
const ex = arr(p.experience).map(e => ({ s: ym(e.start), e: ym(e.end, true) })).filter(x => x.s && x.e).sort((a, b) => a.s - b.s);
for (let i = 1; i < ex.length; i++) { const gap = (ex[i].s - ex[i - 1].e) / (30.4 * 86400e3); if (gap > 6) flags.push('gap of about ' + Math.round(gap) + ' months between roles'); }
if (ex.length && (Date.now() - ex[ex.length - 1].e) / (30.4 * 86400e3) > 6) flags.push('not working for about ' + Math.round((Date.now() - ex[ex.length - 1].e) / (30.4 * 86400e3)) + ' months');
const ten = ex.map(x => (x.e - x.s) / (30.4 * 86400e3)); if (ten.length >= 3 && ten.reduce((a, b) => a + b, 0) / ten.length < 14) flags.push('short average tenure (' + Math.round(ten.reduce((a, b) => a + b, 0) / ten.length) + ' months over ' + ten.length + ' roles)');
const hay = (JSON.stringify(p.skills) + ' ' + JSON.stringify(p.experience) + ' ' + JSON.stringify(p.languages) + ' ' + String((ctx.cand || {}).text || '')).toLowerCase();
const must = arr(s.must_have_keywords).map(k => String(k).trim()).filter(k => k && k.length < 30).slice(0, 8);
const miss = must.filter(k => !hay.includes(k.toLowerCase().replace(/\s*\(.*\)/, '').split(/[\/,]/)[0].trim()));
if (miss.length) flags.push('must-have keyword not found in CV: ' + miss.join(', '));
if (miss.length >= Math.ceil(must.length / 2) && must.length) score = Math.min(score, 55);
if (flags.some(f => f.startsWith('short average tenure'))) score -= 5;
if (flags.some(f => f.startsWith('not working') && /(\d+)/.exec(f) && +/(\d+)/.exec(f)[1] > 12)) score -= 5;
score -= Math.min(6, 3 * flags.filter(f => f.startsWith('gap of')).length);
const uniqF = [...new Set(flags)]; flags.length = 0; flags.push(...uniqF);
score = Math.max(0, Math.min(100, score));
s.score = score; s.rule_flags = flags; s.recommendation = score >= 80 ? 'Strong yes' : score >= 65 ? 'Yes' : score >= 50 ? 'Maybe' : 'No';
s.matched_skills = arr(s.matched_skills).slice(0, 14); s.missing_skills = arr(s.missing_skills).slice(0, 10); s.strengths = arr(s.strengths).slice(0, 3); s.red_flags = arr(s.red_flags).slice(0, 3);
ctx.score = s;""")

    ai_sub("szCsHrInterv0003", "CS5 · Resume screening · 3 Interview plan, slots and emails (AI)",
           "## Sub-workflow 3 · Interview planner\nCode proposes real interview slots (next Sunday-Thursday working days in Dhaka, two options per shortlisted candidate, no double booking). The AI writes tailored questions that probe each candidate's gaps, the invitation emails with those slots, polite declines and a brief for the panel.",
           r"""if (!ctx || !ctx.shortlist) throw new Error('Skipped because an earlier step failed.');
// ---- slots: next working days in Dhaka (Sun-Thu), 10:30 / 12:00 / 15:30, two per shortlisted candidate
const slots = []; const times = ['10:30', '12:00', '15:30']; let d = new Date(Date.now() + 6 * 3600e3); d.setUTCHours(0, 0, 0, 0);
while (slots.length < 12) { d = new Date(d.getTime() + 86400e3); const wd = d.getUTCDay(); if (wd === 5 || wd === 6) continue;
  for (const t of times) slots.push(d.toUTCString().slice(0, 11) + ', ' + t + ' (Dhaka)'); }
ctx.shortlist.forEach((c, i) => { c.slots = [slots[i * 2], slots[i * 2 + 1]]; });
const brief = ctx.shortlist.map(c => ({ name: c.name, score: c.score, matched: c.matched, missing: c.missing, flags: [].concat(c.rule_flags, c.red_flags), slots: c.slots }));
const decl = ctx.declined.map(c => ({ name: c.name, reason: c.missing.slice(0, 3).join(', ') || c.summary }));
""" + gbody("`You are the hiring coordinator at Demo Software Ltd (fictional). Write in ${LANG(ctx.language)}. Interview mode: ${ctx.mode}.\nJob: ${clip(ctx.job, 1500)}\nShortlisted (with gaps to probe and two slot options each): ${JSON.stringify(brief)}\nNot moving forward: ${JSON.stringify(decl)}\nFields: interviews (one per shortlisted candidate, same order: {name, questions (exactly 6 items {type: Technical, Behavioural or Gap check, question, look_for (what a good answer shows, one line)}), email_subject, email_body (max 130 words, friendly, offer exactly the two given slots, ask to reply with the preferred one, mention the interview mode)}), declines (one per not-moving-forward candidate {name, email_subject, email_body (max 90 words, kind, specific but not hurtful, invite them to apply again)}), panel_brief (max 120 words: what to focus on for each shortlisted candidate).`",
                   schema=S({"interviews": LIST({"name": STR, "questions": LIST({"type": STR, "question": STR, "look_for": STR}), "email_subject": STR, "email_body": STR}),
                             "declines": LIST({"name": STR, "email_subject": STR, "email_body": STR}), "panel_brief": STR}), temp=0.5),
           r"""const pl = gjson(r);
pl.interviews = ctx.shortlist.map((c, i) => { const g = arr(pl.interviews).find(x => x.name === c.name) || arr(pl.interviews)[i] || {};
  return { name: c.name, slots: c.slots, questions: arr(g.questions).slice(0, 8).map(q => ({ type: clip(q.type || 'Technical', 20), question: clip(q.question, 300), look_for: clip(q.look_for, 200) })), email_subject: clip(g.email_subject || 'Interview invitation', 140), email_body: clip(g.email_body, 1500) }; });
pl.declines = ctx.declined.map((c, i) => { const g = arr(pl.declines).find(x => x.name === c.name) || arr(pl.declines)[i] || {}; return { name: c.name, email_subject: clip(g.email_subject || 'Your application', 140), email_body: clip(g.email_body, 1200) }; });
pl.panel_brief = clip(pl.panel_brief, 1200);
ctx.plan = pl;""")

    wf = WF("CASE 5 · AI Resume Screening & Interview Scheduling (public demo · main)", "szCsHrMain000001")
    arch_note(wf, "## AI Resume Screening & Interview Scheduling\nEntry points: n8n form `/form/demo-hr-screening`, custom web UI `GET /webhook/hr-screening` and its JSON API `POST /webhook/hr-screening-api`.\n\nStart (mask emails/phones, rate limit, split candidates) → **SW1** parse each CV (AI, once per candidate) → **SW2** explainable rubric score + rule flags (once per candidate) → **Rank shortlist** (rules) → **SW3** interview slots, questions, invites and declines (AI) → result page or JSON.\n\nSample/fake CVs only · free models (Groq gpt-oss, OpenRouter :free). Production: CVs from Gmail/careers page/LinkedIn, results to Google Sheets or an ATS, invites via Gmail + Google Calendar.", h=380)
    multi_main(wf, "hr-screening", "hr-screening-api", ui_a.hr_page(), r"""
const job = clip(pick(f, 'job', 'Job description'), 6000).trim();
let cvs = Array.isArray(f.cvs) ? f.cvs : [pick(f, 'cv1', 'CV · candidate A'), pick(f, 'cv2', 'CV · candidate B'), pick(f, 'cv3', 'CV · candidate C')];
cvs = cvs.map(x => String(x || '').trim()).filter(x => x.length >= 60).slice(0, 3);
if (job.length < 80) throw new Error('Please paste a job description (a few lines at least).');
if (!cvs.length) throw new Error('Please paste at least one CV (a few lines at least).');
// privacy: mask contact details before any AI call
const mask = s => clip(s, 9000).replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '[email]').replace(/\+\d{1,3}[\s-]?\d[\d\s-]{6,}\d/g, '[phone]').replace(/\b(?:88)?01[3-9]\d{2}[\s-]?\d{3}[\s-]?\d{3}\b/g, '[phone]').replace(/https?:\/\/\S+/g, '[link]');
const language = /bang/i.test(pick(f, 'language', 'Email language')) ? 'Bangla' : 'English';
const mode = clip(pick(f, 'mode') || 'Google Meet video call', 60);
return cvs.map((t, i) => ({ json: { ctx: { via, t0, job, language, mode, cand: { label: 'ABC'[i], text: mask(t) } } } }));""",
               [("SW1 · Parse CV (AI, per candidate)", "szCsHrParseCv001", True), ("SW2 · Score vs job (AI + rules, per candidate)", "szCsHrScoreJd002", True),
                ("SW3 · Interview plan + emails (AI)", "szCsHrInterv0003", False)],
               r"""
const r0 = ctx;
const result = { job_title: r0.job_title, seconds: Math.round((Date.now() - r0.t0) / 1000), mode: r0.mode, candidates: r0.ranked, shortlist: r0.shortlist.map(c => c.name), failed: r0.failed, plan: r0.plan };
const recC = { 'Strong yes': '#1e8449', 'Yes': '#2e86c1', 'Maybe': '#d68910', 'No': '#c0392b' };
const p = r0.plan || {};
const html = '<div style="text-align:center">' + BADGE(r0.ranked.length + ' candidates screened · ' + r0.shortlist.length + ' shortlisted · ' + result.seconds + ' s', '#2e86c1') + '</div>' +
  '<div ' + CARD + '><b>Ranked shortlist · ' + esc(r0.job_title) + '</b>' + GRID(['#', 'Candidate', 'Score', 'Recommendation', 'Status'], r0.ranked.map((c, i) => [String(i + 1), '<b>' + esc(c.name) + '</b><br><small>' + esc(c.headline) + '</small>', '<b>' + c.score + '</b>/100', BADGE(c.recommendation, recC[c.recommendation] || '#5d6d7e'), esc(c.status)])) +
  (r0.failed.length ? P('<small>Not processed: ' + r0.failed.map(x => esc(x.label + ' (' + x.error + ')')).join('; ') + '</small>') : '') + '</div>' +
  r0.ranked.map(c => '<div ' + CARD + '><b>' + esc(c.name) + ' · ' + c.score + '/100 · ' + esc(c.recommendation) + '</b>' + P(esc(c.summary)) + GRID(['Criterion', 'Points', 'Evidence'], c.rubric.map(x => [esc(x.criterion), x.points + ' / ' + x.max, esc(x.evidence)])) +
    P('<b>Matched:</b> ' + esc(c.matched.join(', ')) + '<br><b>Missing:</b> ' + esc(c.missing.join(', ') || 'none')) + ((c.rule_flags.length || c.red_flags.length) ? '<b>Flags:</b>' + UL([].concat(c.rule_flags.map(x => 'rule: ' + x), c.red_flags)) : '') + '</div>').join('') +
  arr(p.interviews).map(iv => '<div ' + CARD + '><b>Interview plan · ' + esc(iv.name) + '</b>' + P('<b>Slots:</b> ' + esc(iv.slots.join(' or '))) + GRID(['Type', 'Question', 'Look for'], iv.questions.map(q => [esc(q.type), esc(q.question), esc(q.look_for)])) + H('Invitation') + P('<b>' + esc(iv.email_subject) + '</b>') + P(nl2br(iv.email_body)) + '</div>').join('') +
  arr(p.declines).map(d => '<div ' + CARD + '><b>Polite decline · ' + esc(d.name) + '</b>' + P('<b>' + esc(d.email_subject) + '</b>') + P(nl2br(d.email_body)) + '</div>').join('') +
  (p.panel_brief ? '<div ' + CARD + '><b>Panel brief</b>' + P(nl2br(p.panel_brief)) + '</div>' : '') + FOOT;""",
               "Shortlist ready", rate=(15, 60),
               mid_code=("SW2 · Score vs job (AI + rules, per candidate)", "Rank shortlist (rules)", r"""
const its = $input.all(); const starts = $('Start + validate').all();
if (!starts.length || !starts[0].json.ctx) throw new Error(String((starts[0] && starts[0].json.error && (starts[0].json.error.message || starts[0].json.error)) || 'Invalid input'));
const base = starts[0].json.ctx; const ranked = [], failed = [];
its.forEach((it, i) => { const c = it.json.ctx; const lab = (starts[i] && starts[i].json.ctx.cand.label) || '?';
  if (!c || !c.score) { failed.push({ label: 'Candidate ' + lab, error: String((it.json.error && (it.json.error.message || it.json.error)) || 'failed').replace(/^.*?Error:\s*/, '').slice(0, 140) }); return; }
  const p = c.profile, s = c.score;
  ranked.push({ label: lab, name: p.name, headline: p.headline || p.current_role, years: p.total_years_experience, score: s.score, recommendation: s.recommendation, rubric: s.rubric,
    matched: s.matched_skills, missing: s.missing_skills, strengths: s.strengths, red_flags: s.red_flags, rule_flags: s.rule_flags, summary: s.summary, job_title: s.job_title }); });
if (!ranked.length) throw new Error('No CV could be processed: ' + failed.map(f => f.error).join('; '));
ranked.sort((a, b) => b.score - a.score);
ranked.forEach((c, i) => { c.status = (c.score >= 50 && i < 2) ? 'Shortlisted for interview' : c.score >= 50 ? 'On hold (talent pool)' : 'Not moving forward'; });
const ctx = Object.assign({}, base, { cand: undefined, ranked, failed, job_title: clip(ranked[0].job_title || 'the role', 90),
  shortlist: ranked.filter(c => c.status.startsWith('Short')), declined: ranked.filter(c => c.status.startsWith('Not')) });
return [{ json: { ctx } }];"""))
    wf.dump()
    form_entry("szCsHrForm000001", "CS5 · Resume screening · Form entry (public n8n form)", "szCsHrMain000001", "AI Resume Screening & Interview Scheduling · live demo",
                 "Paste a job description and up to three CVs (fake data only). Four connected workflows parse each CV, score it against the job with an explainable rubric, rank the shortlist and plan the interviews with ready emails. For PDF upload and a richer view use the web UI: https://n8n.saizul.com/webhook/hr-screening",
                 "demo-hr-screening", [
                     field("Job description", "job", "textarea", required=True, extra={"defaultValue": ui_a.HR_SAMPLE["job"]}),
                     field("CV · candidate A", "cv1", "textarea", required=True, extra={"defaultValue": ui_a.HR_SAMPLE["cands"][0]}),
                     field("CV · candidate B", "cv2", "textarea", extra={"defaultValue": ui_a.HR_SAMPLE["cands"][1]}),
                     field("CV · candidate C", "cv3", "textarea", extra={"defaultValue": ui_a.HR_SAMPLE["cands"][2]}),
                     field("Email language", "language", "dropdown", options=["English", "Bangla"]),
                 ], "Screen candidates", "Shortlist ready")
    return wf.id


# ============================================================================================
# A2 · AI SEO Audit & Content Brief Pipeline
# ============================================================================================
def seo_crawl():
    wf = WF("CS6 · SEO audit · 1 Crawl + on-page checks (rules)", "szCsSeoCrawl0001")
    wf.note("## Sub-workflow 1 · Crawler + 20 on-page checks\nFetches the page HTML and robots.txt with a real HTTP request (no JavaScript rendering), then a rules engine extracts title, meta, headings, word count, links, images/alt, schema, canonical, robots, hreflang, OG tags and keyword placement and scores 20 checks. No AI in this step, so the score is repeatable.", [-460, -320], 440, 240)
    wf.sub_trigger([0, 0])
    wf.code("Guard URL", r"""
const ctx = $input.first().json.ctx; if (!ctx || !ctx.url) throw new Error('Skipped because an earlier step failed.');
const u = ctx.url; const origin = u.replace(/^(https?:\/\/[^\/]+).*$/i, '$1');
return [{ json: { ctx, page: u, robots: origin + '/robots.txt', t0: Date.now() } }];""", [220, 0])
    ua = "Mozilla/5.0 (compatible; SaizulSEOAuditDemo/1.0; +https://saizul.com/ai-automation-projects/)"
    for i, (nm, expr, x) in enumerate([("Fetch page (HTTP)", "={{ $json.page }}", 440), ("Fetch robots.txt (HTTP)", "={{ $('Guard URL').first().json.robots }}", 660)]):
        wf.add(nm, "n8n-nodes-base.httpRequest", 4.2, {
            "url": expr, "sendHeaders": True,
            "headerParameters": {"parameters": [{"name": "User-Agent", "value": ua}, {"name": "Accept", "value": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5"}]},
            "options": {"timeout": 15000, "redirect": {"redirect": {"maxRedirects": 5}},
                        "response": {"response": {"fullResponse": True, "neverError": True, "responseFormat": "text"}}},
        }, [x, 0], onError="continueRegularOutput", alwaysOutputData=True)
    wf.code("On-page rules engine", r"""
const g = $('Guard URL').first().json; const ctx = g.ctx; const pg = $('Fetch page (HTTP)').first().json || {}; const rb = $input.first().json || {};
const ms = Date.now() - g.t0; const status = pg.statusCode || 0;
if (!status) throw new Error('Could not reach the page (' + clip((pg.error && (pg.error.message || pg.error)) || 'timeout', 120) + ').');
let html = String(pg.body || pg.data || '').slice(0, 1500000);
const hd = pg.headers || {}; const kw = ctx.keyword.toLowerCase();
const dec = s => String(s || '').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#0?39;|&apos;/g, "'").replace(/&nbsp;/g, ' ').replace(/&#(\d+);/g, (m, n) => String.fromCharCode(+n)).replace(/&[a-z]+;/g, ' ').replace(/\s+/g, ' ').trim();
const meta = n => { const re = new RegExp('<meta[^>]+(?:name|property)=["\\\']' + n + '["\\\'][^>]*>', 'i'); const m = html.match(re); if (!m) return ''; const c = m[0].match(/content=["']([^"']*)["']/i); return c ? dec(c[1]) : ''; };
const title = dec((html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1]);
const desc = meta('description'), robotsMeta = meta('robots'), ogt = meta('og:title'), ogi = meta('og:image'), viewport = meta('viewport');
const canon = ((html.match(/<link[^>]+rel=["']canonical["'][^>]*>/i) || [''])[0].match(/href=["']([^"']+)["']/i) || [])[1] || '';
const lang = (html.match(/<html[^>]*\slang=["']([^"']+)["']/i) || [])[1] || '';
const hreflang = (html.match(/<link[^>]+hreflang=/gi) || []).length;
const heads = []; for (const m of html.matchAll(/<(h[1-3])[^>]*>([\s\S]*?)<\/\1>/gi)) { const t = dec(m[2].replace(/<[^>]+>/g, ' ')); if (t) heads.push(m[1].toUpperCase() + ': ' + t.slice(0, 140)); }
const h1s = heads.filter(h => h.startsWith('H1')), h2s = heads.filter(h => h.startsWith('H2'));
const ld = []; for (const m of html.matchAll(/<script[^>]+application\/ld\+json[^>]*>([\s\S]*?)<\/script>/gi)) { for (const t of m[1].matchAll(/"@type"\s*:\s*"([^"]+)"/g)) if (!ld.includes(t[1])) ld.push(t[1]); }
const body = (html.match(/<body[\s\S]*<\/body>/i) || [html])[0];
const text = dec(body.replace(/<(script|style|noscript|svg|template)[\s\S]*?<\/\1>/gi, ' ').replace(/<(nav|footer|header)[\s\S]*?<\/\1>/gi, ' ').replace(/<[^>]+>/g, ' '));
const words = text.split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)); const wc = words.length;
const host = ctx.url.replace(/^https?:\/\/([^\/]+).*$/i, '$1').toLowerCase().replace(/^www\./, '');
const links = []; for (const m of body.matchAll(/<a\s[^>]*href=["']([^"'#]+)["'][^>]*>([\s\S]*?)<\/a>/gi)) links.push({ href: m[1], text: dec(m[2].replace(/<[^>]+>/g, ' ')).slice(0, 80) });
const isInt = h => h.startsWith('/') && !h.startsWith('//') || h.toLowerCase().replace(/^https?:\/\/(www\.)?/, '').startsWith(host);
const internal = links.filter(l => isInt(l.href) && !/^(mailto|tel|javascript):/i.test(l.href)), external = links.filter(l => /^https?:/i.test(l.href) && !isInt(l.href));
const imgs = [...body.matchAll(/<img\s[^>]*>/gi)].map(m => m[0]); const noAlt = imgs.filter(t => !/\salt=["'][^"']+["']/i.test(t)).length;
const low = text.toLowerCase(); const kwCount = kw ? low.split(kw).length - 1 : 0; const kwTokens = kw.split(/\s+/).length;
const density = wc ? Math.round(1000 * kwCount * kwTokens / wc) / 10 : 0;
const first100 = words.slice(0, 100).join(' ').toLowerCase();
const slug = ctx.url.toLowerCase().replace(/^https?:\/\/[^\/]+/, '');
const has = s => kw && String(s || '').toLowerCase().includes(kw);
const tokIn = s => kw.split(/\s+/).filter(t => t.length > 2).every(t => String(s).toLowerCase().includes(t));
const robotsTxt = String(rb.body || rb.data || ''); const robotsOk = (rb.statusCode || 0) === 200 && robotsTxt.length < 200000 && !/<html/i.test(robotsTxt);
const sitemap = robotsOk && /^\s*sitemap:/im.test(robotsTxt);
const C = []; const add = (name, w, st, detail) => C.push({ name, weight: w, status: st, detail: clip(detail, 160) });
add('HTTP status 200', 8, status === 200 ? 'pass' : 'fail', 'HTTP ' + status);
add('HTTPS', 4, /^https:/i.test(ctx.url) ? 'pass' : 'fail', ctx.url.slice(0, 8));
add('Title tag length 30-60', 6, !title ? 'fail' : (title.length >= 30 && title.length <= 60 ? 'pass' : 'warn'), title ? title.length + ' chars: ' + title : 'missing');
add('Keyword in title', 7, has(title) ? 'pass' : tokIn(title) ? 'warn' : 'fail', title || 'missing');
add('Meta description 70-160', 5, !desc ? 'fail' : (desc.length >= 70 && desc.length <= 160 ? 'pass' : 'warn'), desc ? desc.length + ' chars' : 'missing');
add('Keyword in meta description', 4, has(desc) ? 'pass' : tokIn(desc) ? 'warn' : 'fail', desc.slice(0, 120) || 'missing');
add('Exactly one H1', 5, h1s.length === 1 ? 'pass' : h1s.length ? 'warn' : 'fail', h1s.length + ' found' + (h1s[0] ? ': ' + h1s[0].slice(4) : ''));
add('Keyword in H1', 6, h1s.some(has) ? 'pass' : h1s.some(tokIn) ? 'warn' : 'fail', h1s[0] ? h1s[0].slice(4) : 'no H1');
add('At least 3 H2 sections', 4, h2s.length >= 3 ? 'pass' : h2s.length ? 'warn' : 'fail', h2s.length + ' H2');
add('Content length', 7, wc >= 800 ? 'pass' : wc >= 300 ? 'warn' : 'fail', wc + ' words in main content');
add('Keyword in first 100 words', 5, first100.includes(kw) ? 'pass' : tokIn(first100) ? 'warn' : 'fail', first100.includes(kw) ? 'yes' : 'no');
add('Keyword density 0.3-2.5%', 4, density >= 0.3 && density <= 2.5 ? 'pass' : density > 0 ? 'warn' : 'fail', density + '% (' + kwCount + ' exact matches)');
add('Keyword words in URL', 4, tokIn(slug) ? 'pass' : kw.split(/\s+/).some(t => t.length > 2 && slug.includes(t)) ? 'warn' : 'fail', slug || '/');
add('Image alt text', 4, !imgs.length ? 'warn' : noAlt === 0 ? 'pass' : noAlt / imgs.length <= .2 ? 'warn' : 'fail', imgs.length + ' images, ' + noAlt + ' without alt');
add('Internal links (3+)', 5, internal.length >= 3 ? 'pass' : internal.length ? 'warn' : 'fail', internal.length + ' internal, ' + external.length + ' external');
add('Canonical tag', 4, canon ? 'pass' : 'warn', canon || 'missing');
add('Indexable (no noindex)', 6, /noindex/i.test(robotsMeta + ' ' + (hd['x-robots-tag'] || '')) ? 'fail' : 'pass', robotsMeta || 'no robots meta (indexable)');
add('Structured data (JSON-LD)', 4, ld.length ? 'pass' : 'warn', ld.join(', ') || 'none');
add('Open Graph title + image', 3, ogt && ogi ? 'pass' : ogt || ogi ? 'warn' : 'fail', (ogt ? 'og:title ' : '') + (ogi ? 'og:image' : ''));
add('Mobile viewport + lang', 3, viewport && lang ? 'pass' : viewport || lang ? 'warn' : 'fail', 'viewport ' + (viewport ? 'yes' : 'no') + ', lang ' + (lang || 'missing'));
add('robots.txt with sitemap', 2, sitemap ? 'pass' : robotsOk ? 'warn' : 'fail', robotsOk ? (sitemap ? 'sitemap listed' : 'no Sitemap: line') : 'robots.txt not found');
const tot = C.reduce((a, c) => a + c.weight, 0), got = C.reduce((a, c) => a + (c.status === 'pass' ? c.weight : c.status === 'warn' ? c.weight / 2 : 0), 0);
ctx.onpage = { url: ctx.url, status, ms, title, desc, canonical: canon, lang, hreflang, h1: h1s.map(h => h.slice(4)), headings: heads.slice(0, 60), word_count: wc, density,
  internal_count: internal.length, external_count: external.length, images: imgs.length, images_no_alt: noAlt, schema: ld, server: hd.server || '',
  internal_links: internal.slice(0, 40).map(l => ({ href: l.href.slice(0, 160), text: l.text })), text_sample: words.slice(0, 220).join(' '),
  checks: C, score: Math.round(100 * got / tot), js_heavy: wc < 150 && /<script/i.test(html) };
return [{ json: { ctx } }];""", [880, 0])
    wf.chain("Called by parent workflow", "Guard URL", "Fetch page (HTTP)", "Fetch robots.txt (HTTP)", "On-page rules engine")
    return wf.dump()


def seo():
    seo_crawl()
    ai_sub("szCsSeoSerp00002", "CS6 · SEO audit · 2 SERP + search intent (AI with web search)",
           "## Sub-workflow 2 · SERP and intent agent\nGroq gpt-oss with built-in browser search looks at what currently ranks for the keyword in the chosen market: search intent, SERP features, how the top results win, related and long-tail keywords, questions people ask and the content gaps on this page. Falls back to an OpenRouter :free model (no search) when Groq is busy.",
           r"""if (!ctx || !ctx.onpage) throw new Error('Skipped because an earlier step failed.');
const o = ctx.onpage;
""" + gbody("`You are an SEO strategist with web search. Search the web for the keyword \"${ctx.keyword}\" as a user in ${ctx.country} would, and study the current top results. Then compare with this page.\nPage: ${o.url}\nTitle: ${o.title}\nH1: ${o.h1.join(' | ')}\nHeadings: ${JSON.stringify(o.headings.slice(0, 30))}\nWord count: ${o.word_count}\nText sample: ${clip(o.text_sample, 1200)}\nReturn fields: search_intent (Informational, Commercial, Transactional or Navigational), intent_explanation (2 sentences), serp_features (3-6 short items such as Featured snippet, People also ask, Video, Local pack, Shopping), competitor_angles (3-5 items {angle, why}), related_keywords (8-12), long_tail (6-10), questions (5-8 real questions people ask), entities (6-10 topics/terms a complete answer covers), content_gaps (3-6 things the top results cover that this page does not), recommended_format (e.g. step-by-step guide, comparison, listicle, tool page), recommended_word_count (number), alignment_score (0-100, how well this page matches the intent and depth of the top results).`",
                       schema=S({"search_intent": STR, "intent_explanation": STR, "serp_features": ARR, "competitor_angles": LIST({"angle": STR, "why": STR}),
                                 "related_keywords": ARR, "long_tail": ARR, "questions": ARR, "entities": ARR, "content_gaps": ARR,
                                 "recommended_format": STR, "recommended_word_count": NUM, "alignment_score": NUM}), search=True, temp=0.2, max_tokens=3500),
           r"""const s = gjson(r);
const L = (a, n, m) => arr(a).slice(0, n).map(x => typeof x === 'object' ? x : clip(x, m || 120)).filter(Boolean);
if (!/^(Informational|Commercial|Transactional|Navigational)$/i.test(s.search_intent || '')) s.search_intent = 'Informational';
s.alignment_score = Math.max(0, Math.min(100, Math.round(Number(s.alignment_score) || 50)));
s.recommended_word_count = Math.max(300, Math.min(6000, Math.round(Number(s.recommended_word_count) || 1500)));
s.serp_features = L(s.serp_features, 6, 40); s.related_keywords = L(s.related_keywords, 12, 60); s.long_tail = L(s.long_tail, 10, 90); s.questions = L(s.questions, 8, 160);
s.entities = L(s.entities, 10, 60); s.content_gaps = L(s.content_gaps, 6, 200);
s.competitor_angles = arr(s.competitor_angles).slice(0, 5).map(x => ({ angle: clip(x.angle, 100), why: clip(x.why, 220) }));
s.sources = gsources(r).slice(0, 6);
ctx.serp = s;""", search=True)

    ai_sub("szCsSeoBrief0003", "CS6 · SEO audit · 3 Content brief + prioritised fixes (AI)",
           "## Sub-workflow 3 · Brief writer\nTurns the crawl results and the SERP analysis into a writer-ready brief: SEO title and meta (length-checked by code), H1, outline, FAQs, internal links chosen from links that really exist on the site, schema suggestion and a P1/P2/P3 fix list. Code guarantees every failed rule check appears in the fix list.",
           r"""if (!ctx || !ctx.serp) throw new Error('Skipped because an earlier step failed.');
const o = ctx.onpage, s = ctx.serp;
const fails = o.checks.filter(c => c.status !== 'pass').map(c => c.status + ': ' + c.name + ' (' + c.detail + ')');
""" + gbody("`You are a senior SEO editor. Write a content brief to make this page rank for \"${ctx.keyword}\" in ${ctx.country}.\nPage: ${o.url} | current title: ${o.title} | H1: ${o.h1.join(' | ')} | ${o.word_count} words | schema: ${o.schema.join(', ') || 'none'}\nFailed or weak checks: ${JSON.stringify(fails)}\nSERP analysis: ${JSON.stringify({ intent: s.search_intent, gaps: s.content_gaps, questions: s.questions, entities: s.entities, format: s.recommended_format, words: s.recommended_word_count })}\nInternal pages that exist on this site (choose link targets ONLY from this list): ${JSON.stringify(o.internal_links.slice(0, 30))}\nFields: summary (2 sentences: biggest problem and biggest opportunity), title (50-60 characters, keyword near the start), meta (140-155 characters, keyword included, clear benefit), h1, word_count (number), outline (6-9 items {h2, h3 (0-3 strings), notes (one line on what to cover)}), faqs (5 items {q, a (max 45 words)}), internal_links (3-6 items {anchor, target (an href from the list), why}), schema (which JSON-LD types to add and why, one sentence), fix_list (6-10 items {priority: P1, P2 or P3, issue, fix (concrete), effort: S, M or L}).`",
                       schema=S({"summary": STR, "title": STR, "meta": STR, "h1": STR, "word_count": NUM, "outline": LIST({"h2": STR, "h3": ARR, "notes": STR}),
                                 "faqs": LIST({"q": STR, "a": STR}), "internal_links": LIST({"anchor": STR, "target": STR, "why": STR}), "schema": STR,
                                 "fix_list": LIST({"priority": STR, "issue": STR, "fix": STR, "effort": STR})}), temp=0.4),
           r"""const b = gjson(r); const o = ctx.onpage;
b.title = clip(b.title, 70); b.meta = clip(b.meta, 170); b.h1 = clip(b.h1, 120); b.summary = clip(b.summary, 400); b.schema = clip(b.schema, 300);
b.word_count = Math.max(300, Math.min(6000, Math.round(Number(b.word_count) || ctx.serp.recommended_word_count)));
b.outline = arr(b.outline).slice(0, 10).map(x => ({ h2: clip(x.h2, 120), h3: arr(x.h3).slice(0, 4).map(y => clip(y, 120)), notes: clip(x.notes, 200) }));
b.faqs = arr(b.faqs).slice(0, 6).map(x => ({ q: clip(x.q, 160), a: clip(x.a, 400) }));
const hrefs = new Set(o.internal_links.map(l => l.href));
b.internal_links = arr(b.internal_links).filter(l => hrefs.has(l.target) || o.internal_links.some(x => x.href.endsWith(String(l.target)))).slice(0, 6).map(l => ({ anchor: clip(l.anchor, 80), target: clip(l.target, 160), why: clip(l.why, 200) }));
let fx = arr(b.fix_list).map(f => ({ priority: /^P[123]$/.test(f.priority) ? f.priority : 'P2', issue: clip(f.issue, 200), fix: clip(f.fix, 300), effort: /^[SML]$/.test(f.effort) ? f.effort : 'M' }));
// every failed rule check must be in the list (deterministic guarantee)
for (const c of o.checks.filter(c => c.status === 'fail')) {
  const key = c.name.toLowerCase().split(/\s+/).slice(0, 2).join(' ');
  if (!fx.some(f => (f.issue + ' ' + f.fix).toLowerCase().includes(key))) fx.unshift({ priority: c.weight >= 5 ? 'P1' : 'P2', issue: c.name + ' failed (' + c.detail + ')', fix: 'Fix this check: ' + c.name.toLowerCase() + '.', effort: 'S' });
}
const ord = { P1: 0, P2: 1, P3: 2 }; fx.sort((a, b) => ord[a.priority] - ord[b.priority]);
b.fix_list = fx.slice(0, 14);
ctx.brief = b;""")

    wf = WF("CASE 6 · AI SEO Audit & Content Brief Pipeline (public demo · main)", "szCsSeoMain00001")
    arch_note(wf, "## AI SEO Audit & Content Brief Pipeline\nEntry points: n8n form `/form/demo-seo-audit`, custom web UI `GET /webhook/seo-audit` and its JSON API `POST /webhook/seo-audit-api`.\n\nStart (URL validation, private-host block, rate limit) → **SW1** crawl page + robots.txt, 20 weighted on-page checks (rules) → **SW2** SERP + intent agent (AI with web search) → **SW3** content brief + P1/P2/P3 fix list (AI, code-checked) → overall score = 60% on-page + 40% intent fit.\n\nFree models (Groq gpt-oss with browser search, OpenRouter :free fallback). Production: run weekly on every URL in the sitemap, write to Google Sheets, alert on drops, push briefs to Google Docs.", h=380)
    multi_main(wf, "seo-audit", "seo-audit-api", ui_a.seo_page(), r"""
let url = clip(pick(f, 'url', 'Page URL'), 500).trim(); const keyword = clip(pick(f, 'keyword', 'Target keyword'), 80).trim().replace(/\s+/g, ' ');
const country = clip(pick(f, 'country', 'Market') || 'Bangladesh', 40);
if (!/^https?:\/\//i.test(url)) url = 'https://' + url;
const m = url.match(/^(https?):\/\/([^\/:?#]+)(:\d+)?([\/?#].*)?$/i);
if (!m) throw new Error('Please enter a valid public URL, e.g. https://example.com/page/');
const h = m[2].toLowerCase();
// SSRF guard: public hostnames on default ports only
if (m[3] && !/^:(80|443)$/.test(m[3])) throw new Error('Only standard web ports (80/443) are allowed.');
if (/^(localhost|.*\.local|.*\.localhost|.*\.internal|.*\.lan|.*\.home|n8n.*|.*\.saizul\.internal)$/.test(h) || /^[\d.]+$/.test(h) || h.includes(':') || !h.includes('.') || /^n8n\.saizul\.com$/.test(h))
  throw new Error('Please enter a public website address (IP addresses and private hosts are not allowed).');
if (keyword.length < 2) throw new Error('Please enter the target keyword.');
return [{ json: { ctx: { via, t0, url: m[1].toLowerCase() + '://' + h + (m[4] || '/'), keyword, country } } }];""",
               [("SW1 · Crawl + on-page checks (rules)", "szCsSeoCrawl0001", False), ("SW2 · SERP + intent (AI web search)", "szCsSeoSerp00002", False),
                ("SW3 · Content brief + fixes (AI)", "szCsSeoBrief0003", False)],
               r"""
const o = ctx.onpage, s = ctx.serp, b = ctx.brief;
const overall = Math.round(o.score * 0.6 + s.alignment_score * 0.4);
const result = { overall, seconds: Math.round((Date.now() - ctx.t0) / 1000), keyword: ctx.keyword, country: ctx.country,
  onpage: Object.assign({}, o, { final_url: o.url, text_sample: undefined, internal_links: undefined }), serp: s, brief: b };
const col = v => v >= 75 ? '#1e8449' : v >= 55 ? '#2e86c1' : v >= 40 ? '#d68910' : '#c0392b';
const stc = { pass: '#1e8449', warn: '#d68910', fail: '#c0392b' };
const html = '<div style="text-align:center">' + BADGE('Overall ' + overall + '/100', col(overall)) + ' ' + BADGE('On-page ' + o.score, col(o.score)) + ' ' + BADGE('Intent fit ' + s.alignment_score, col(s.alignment_score)) + ' ' + BADGE(s.search_intent, '#5e5ce6') + '</div>' +
  '<div ' + CARD + '><b>' + esc(o.title || o.url) + '</b>' + P(esc(b.summary)) + TABLE([['URL', o.url], ['HTTP', o.status + ' · ' + o.ms + ' ms'], ['Words', o.word_count], ['Links', o.internal_count + ' internal / ' + o.external_count + ' external'], ['Schema', o.schema.join(', ') || 'none']]) + '</div>' +
  '<div ' + CARD + '><b>Prioritised fixes</b>' + GRID(['Priority', 'Issue', 'Fix', 'Effort'], b.fix_list.map(x => [esc(x.priority), esc(x.issue), esc(x.fix), esc(x.effort)])) + '</div>' +
  '<div ' + CARD + '><b>On-page checks</b>' + GRID(['Check', 'Result', 'Found'], o.checks.map(c => [esc(c.name), BADGE(c.status, stc[c.status]), esc(c.detail)])) + '</div>' +
  '<div ' + CARD + '><b>Search intent</b>' + P(esc(s.intent_explanation)) + P('<b>Related:</b> ' + esc(s.related_keywords.join(', '))) + P('<b>Long-tail:</b> ' + esc(s.long_tail.join(', '))) + '<b>Content gaps</b>' + UL(s.content_gaps) + '</div>' +
  '<div ' + CARD + '><b>Content brief</b>' + TABLE([['Title', b.title], ['Meta', b.meta], ['H1', b.h1], ['Length', b.word_count + ' words']]) + GRID(['H2', 'H3', 'Notes'], b.outline.map(x => [esc(x.h2), esc(x.h3.join(' / ')), esc(x.notes)])) +
  H('FAQs') + GRID(['Question', 'Answer'], b.faqs.map(x => [esc(x.q), esc(x.a)])) + H('Internal links') + GRID(['Anchor', 'Target', 'Why'], b.internal_links.map(x => [esc(x.anchor), esc(x.target), esc(x.why)])) + '</div>' + FOOT;""",
               "SEO audit ready", rate=(15, 60))
    wf.dump()
    form_entry("szCsSeoForm00001", "CS6 · SEO audit · Form entry (public n8n form)", "szCsSeoMain00001", "AI SEO Audit & Content Brief · live demo",
                 "Enter a public page and the keyword it should rank for. Four connected workflows crawl the page, run 20 on-page checks, analyse search intent with a web-search AI agent and write a content brief with a prioritised fix list. Richer view: https://n8n.saizul.com/webhook/seo-audit",
                 "demo-seo-audit", [
                     field("Page URL", "url", required=True, placeholder="https://example.com/page/", extra={"defaultValue": "https://saizul.com/courier-api-integration-bangladesh/"}),
                     field("Target keyword", "keyword", required=True, extra={"defaultValue": "courier api integration"}),
                     field("Market", "country", "dropdown", options=["Bangladesh", "United States", "United Kingdom", "India", "Global"]),
                 ], "Run SEO audit", "SEO audit ready")
    return wf.id


ALL = {"hr": hr, "seo": seo}

if __name__ == "__main__":
    keys = sys.argv[1:] or list(ALL)
    for k in keys:
        ALL[k]()
    print("built", keys, "into", OUT)
