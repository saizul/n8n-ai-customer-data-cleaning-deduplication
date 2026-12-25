// Runs the code nodes of the workflow files in Node, with a fake AI answer. Used by the tests; needs no n8n and no key.
import fs from 'node:fs';
const DIR = process.env.WF_DIR, F = process.env.WF_NAMES ? JSON.parse(process.env.WF_NAMES) : { main: 'main.json', read: 'sub1-read.json', norm: 'sub2-clean.json', dupe: 'sub3-duplicates.json' };
const W = Object.fromEntries(Object.entries(F).map(([k, f]) => [k, JSON.parse(fs.readFileSync(DIR + '/' + f, 'utf8'))]));
function code(w, n, item, named) { const js = w.nodes.find(x => x.name === n).parameters.jsCode; const $ = k => { if (!(k in named)) throw new Error('no node ' + k); return { first: () => ({ json: named[k] }), all: () => [{ json: named[k] }], isExecuted: false }; };
  return new Function('$input', '$', '$getWorkflowStaticData', js)({ first: () => ({ json: item }) }, $, () => ({}))[0].json; }
// ai: { read: ctx => answer object or null, dupe: ctx => answer object or null }. null = every free model is busy
export function run(body, ai = {}) { const named = {}, info = { asked: [], prompts: {} }; let o; const start = JSON.parse(JSON.stringify(body));
  try { o = code(W.main, 'Start + validate', { headers: {}, body: start }, named); named['Start + validate'] = JSON.parse(JSON.stringify(o));
    for (const k of ['read', 'norm', 'dupe']) { const nm = {}; for (const n of W[k].nodes.filter(x => x.type.endsWith('.code'))) { const isParse = /r = \$input/.test(n.parameters.jsCode);
        if (isParse) { const c = Object.values(nm).pop(); let r = c; if (c.ctx.ask) { info.asked.push(k); info.prompts[k] = c.gbody.messages[0].content; const a = ai[k] ? ai[k](c.ctx, info.prompts[k]) : null; r = a ? { model: 'test', choices: [{ message: { content: JSON.stringify(a) } }] } : { error: 'busy' }; } o = code(W[k], n.name, r, nm); }
        else { o = code(W[k], n.name, o, nm); nm[n.name] = o; } } }
    return { ...code(W.main, 'Render result', o, named).api, html: code(W.main, 'Render result', o, named).html, info }; }
  catch (e) { return { ok: false, error: String(e.message), stack: e.stack, info }; } }
export const page = W.main.nodes.find(n => n.name === 'Serve the web UI').parameters.responseBody;
export const SAMPLES = JSON.parse(page.match(/const SAMPLES = (.*);\n/)[1]);
const a = page.indexOf('const risky'), b = page.indexOf("const API = "); export const ui = new Function(page.slice(a, b) + '; return { risky, toCsv, applyDecisions };')();
