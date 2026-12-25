#!/usr/bin/env python3
"""Fork-H project for saizul.com (FREE models only, fictional sample catalogue only):
  travel = AI Travel Itinerary & Quote Builder (main + 3 subs + form entry)
Entry points: n8n Form (separate small workflow), GET webhook (custom web UI) and POST webhook (JSON API for the UI).
Usage: SZ_OUT=outdir python3 projects_h.py [travel]
"""
import sys, json
from szlib import *
from projects_a import multi_main, form_entry, arch_note
import ui_h

# ---------------------------------------------------------------------------------------------
# Sample catalogue. Destinations and sights are real places; every supplier name and EVERY PRICE is invented.
# act: id, n (name), bn, k (words that identify it in AI text), t (tags), d (hours), w (earliest start, latest end), a (area), pp | grp+cap (Tk)
# transport pp = round trip per person from Dhaka. stay room = per room per night, breakfast included.
# ---------------------------------------------------------------------------------------------
CATALOG_JS = r"""
const CAT = {
 cox: { name: "Cox's Bazar", bn: 'কক্সবাজার', re: /cox'?s?\s*-?\s*ba[zj]ar|\bcox\b|coxs|কক্সবাজার|কক্স/, tags: ['beach', 'relax', 'family', 'food'],
  transport: [ { id: 'nb', n: 'Shagor Line non-AC night bus (sample)', pp: 1900, q: 1, h: 10 }, { id: 'ab', n: 'Shagor Line AC night bus (sample)', pp: 3200, q: 2, h: 10 }, { id: 'sb', n: 'Nilgiri Express sleeper coach (sample)', pp: 4400, q: 3, h: 10 } ],
  stays: [ { id: 's1', n: 'Jhinuk Guest House (sample)', room: 1800, sleeps: 3, q: 1 }, { id: 's2', n: 'Hotel Dheu View (sample)', room: 3600, sleeps: 3, q: 2 }, { id: 's3', n: 'Shaikat Bay Resort (sample)', room: 7200, sleeps: 3, q: 3 } ],
  local: { n: 'Reserved easy bike', cap: 5, day: 1200 },
  acts: [
   { id: 'c1', n: 'Laboni and Sugandha beach walk', bn: 'লাবণী ও সুগন্ধা সৈকতে হাঁটা', k: ['laboni', 'sugandha', 'লাবণী', 'সুগন্ধা'], t: ['beach', 'relax', 'family'], d: 2, w: [7, 18], a: 'town', pp: 0 },
   { id: 'c2', n: 'Marine Drive ride and Himchari hill', bn: 'মেরিন ড্রাইভ ও হিমছড়ি', k: ['marine drive', 'himchari', 'মেরিন', 'হিমছড়ি', 'হিমছড়ি'], t: ['nature', 'hills', 'photo'], d: 2.5, w: [8, 17], a: 'south', pp: 80 },
   { id: 'c3', n: 'Inani beach stop', bn: 'ইনানী সৈকত', k: ['inani', 'ইনানী'], t: ['beach', 'nature', 'photo', 'relax'], d: 2, w: [8, 17.5], a: 'south', pp: 0 },
   { id: 'c4', n: 'Sunset at Kolatoli beach', bn: 'কলাতলী সৈকতে সূর্যাস্ত', k: ['kolatoli', 'কলাতলী'], t: ['beach', 'photo', 'relax', 'family'], d: 1.5, w: [16.5, 18.5], a: 'town', pp: 0 },
   { id: 'c5', n: 'Burmese market shopping', bn: 'বার্মিজ মার্কেটে কেনাকাটা', k: ['burmese', 'বার্মিজ'], t: ['shopping', 'culture'], d: 1.5, w: [15, 21], a: 'town', pp: 0 },
   { id: 'c6', n: 'Maheshkhali island boat trip', bn: 'মহেশখালী দ্বীপে নৌভ্রমণ', k: ['maheshkhali', 'moheshkhali', 'মহেশখালী'], t: ['culture', 'water', 'adventure'], d: 4, w: [9, 16], a: 'north', pp: 550 },
   { id: 'c7', n: 'Ramu Buddhist temples', bn: 'রামু বৌদ্ধ বিহার', k: ['ramu', 'রামু'], t: ['culture', 'photo'], d: 2.5, w: [9, 17], a: 'east', pp: 0 },
   { id: 'c8', n: 'Seafood dinner (set menu)', bn: 'সামুদ্রিক মাছের ডিনার (সেট মেনু)', k: ['seafood', 'সামুদ্রিক', 'সি-ফুড', 'সিফুড'], t: ['food'], d: 1.5, w: [18.5, 21.5], a: 'town', pp: 750 } ] },
 sylhet: { name: 'Sylhet', bn: 'সিলেট', re: /syl?h?ett?\b|silet|সিলেট|jaflong|জাফলং|ratargul|রাতারগুল/, tags: ['nature', 'water', 'family', 'culture'],
  transport: [ { id: 'nb', n: 'Surma Paribahan non-AC night bus (sample)', pp: 1300, q: 1, h: 6 }, { id: 'ab', n: 'Surma Paribahan AC night bus (sample)', pp: 2300, q: 2, h: 6 }, { id: 'sb', n: 'Haor Star business coach (sample)', pp: 3000, q: 3, h: 6 } ],
  stays: [ { id: 's1', n: 'Chayer Desh Guest House (sample)', room: 1500, sleeps: 3, q: 1 }, { id: 's2', n: 'Hotel Surma Garden (sample)', room: 3200, sleeps: 3, q: 2 }, { id: 's3', n: 'Meghbari Tea Resort (sample)', room: 7800, sleeps: 3, q: 3 } ],
  local: { n: 'Reserved microbus', cap: 9, day: 4500 },
  acts: [
   { id: 's1', n: 'Ratargul swamp forest by boat', bn: 'রাতারগুল জলাবনে নৌকা ভ্রমণ', k: ['ratargul', 'রাতারগুল'], t: ['nature', 'water', 'photo', 'family'], d: 3, w: [8, 16.5], a: 'north', grp: 1100, cap: 5 },
   { id: 's2', n: 'Jaflong and the Piyain river', bn: 'জাফলং ও পিয়াইন নদী', k: ['jaflong', 'piyain', 'জাফলং', 'পিয়াইন'], t: ['nature', 'water', 'hills', 'photo'], d: 4, w: [9, 17], a: 'border', pp: 150 },
   { id: 's3', n: 'Malnicherra tea garden walk', bn: 'মালনীছড়া চা-বাগানে হাঁটা', k: ['malnicherra', 'malnichhara', 'মালনীছড়া'], t: ['nature', 'relax', 'photo', 'family'], d: 1.5, w: [8, 17.5], a: 'town', pp: 0 },
   { id: 's4', n: 'Shah Jalal shrine visit', bn: 'হযরত শাহজালাল (র.) মাজার', k: ['shah jalal', 'shahjalal', 'শাহজালাল'], t: ['culture', 'family'], d: 1, w: [8, 20], a: 'town', pp: 0 },
   { id: 's5', n: 'Bichnakandi stone bed', bn: 'বিছনাকান্দি', k: ['bichnakandi', 'bisnakandi', 'বিছনাকান্দি', 'বিচনাকান্দি'], t: ['nature', 'water', 'adventure'], d: 5, w: [9, 17], a: 'border', grp: 2000, cap: 8 },
   { id: 's6', n: 'Keane Bridge and Surma riverside evening', bn: 'কিন ব্রিজ ও সুরমা নদীর পাড়', k: ['keane', 'কিন ব্রিজ', 'ক্বিন'], t: ['culture', 'relax', 'photo'], d: 1.5, w: [16, 20.5], a: 'town', pp: 0 },
   { id: 's7', n: 'Local Sylheti dinner (set menu)', bn: 'সিলেটি খাবারের ডিনার (সেট মেনু)', k: ['sylheti dinner', 'সিলেটি খাবার'], t: ['food'], d: 1.5, w: [18.5, 21.5], a: 'town', pp: 550 } ] },
 sajek: { name: 'Sajek Valley', arrive: 'Arrive in Khagrachhari, breakfast and jeep pick-up', min: 2, bn: 'সাজেক ভ্যালি', re: /sajek|সাজেক|khagra(?:ch|c)hh?ari|খাগড়াছড়ি|খাগড়াছড়ি/, tags: ['hills', 'nature', 'adventure', 'photo'],
  transport: [ { id: 'nb', n: 'Pahar Line non-AC night bus to Khagrachhari (sample)', pp: 1600, q: 1, h: 8 }, { id: 'ab', n: 'Pahar Line AC night bus to Khagrachhari (sample)', pp: 2800, q: 2, h: 8 } ],
  stays: [ { id: 's1', n: 'Megh Kuthir cottage (sample)', room: 2200, sleeps: 4, q: 1 }, { id: 's2', n: 'Ruilui Sky Cottage (sample)', room: 3800, sleeps: 4, q: 2 }, { id: 's3', n: 'Cloud Deck Resort (sample)', room: 6500, sleeps: 4, q: 3 } ],
  local: { n: 'Reserved chander gari (hill jeep)', cap: 12, day: 3800 },
  acts: [
   { id: 'j1', n: 'Hill jeep ride up to Sajek with the escort', bn: 'এসকর্টসহ চান্দের গাড়িতে সাজেক যাত্রা', k: ['jeep ride up', 'chander gari', 'চান্দের গাড়ি', 'চান্দের গাড়ি'], t: ['hills', 'adventure', 'photo'], d: 3, w: [10, 14], a: 'road', pp: 0, first: 1 },
   { id: 'j2', n: 'Konglak hill walk', bn: 'কংলাক পাহাড়ে হাঁটা', k: ['konglak', 'কংলাক'], t: ['hills', 'adventure', 'nature', 'photo'], d: 2, w: [6, 18], a: 'sajek', pp: 30 },
   { id: 'j3', n: 'Helipad sunset', bn: 'হেলিপ্যাডে সূর্যাস্ত', k: ['helipad', 'হেলিপ্যাড'], t: ['photo', 'relax', 'nature', 'family'], d: 1.5, w: [16.5, 18.5], a: 'sajek', pp: 0 },
   { id: 'j4', n: 'Morning cloud view at Ruilui para', bn: 'রুইলুই পাড়ায় সকালের মেঘ', k: ['ruilui para', 'cloud view', 'রুইলুই'], t: ['nature', 'photo', 'relax'], d: 1.5, w: [6, 10.5], a: 'sajek', pp: 0, late: 1 },
   { id: 'j5', n: 'Bamboo chicken dinner (set menu)', bn: 'ব্যাম্বু চিকেন ডিনার (সেট মেনু)', k: ['bamboo', 'ব্যাম্বু', 'বাঁশ'], t: ['food', 'culture'], d: 1.5, w: [18.5, 21.5], a: 'sajek', pp: 450 },
   { id: 'j6', n: 'Alutila cave', bn: 'আলুটিলা গুহা', k: ['alutila', 'আলুটিলা'], t: ['adventure', 'nature'], d: 1.5, w: [9, 17], a: 'khagrachhari', pp: 40, end: 1 },
   { id: 'j7', n: 'Risang waterfall', bn: 'রিসাং ঝরনা', k: ['risang', 'richhang', 'রিসাং'], t: ['nature', 'water', 'adventure'], d: 1.5, w: [9, 16.5], a: 'khagrachhari', pp: 40, end: 1 },
   { id: 'j8', n: 'Hill jeep ride down to Khagrachhari with the escort', bn: 'এসকর্টসহ চান্দের গাড়িতে খাগড়াছড়ি ফেরা', k: ['jeep ride down', 'ride down', 'to khagra', 'back down', 'খাগড়াছড়ি ফে', 'namb', 'nichey'], t: ['hills', 'photo'], d: 3, w: [10, 14], a: 'khagrachhari', pp: 0, end: 2 } ] },
 sreemangal: { name: 'Sreemangal', bn: 'শ্রীমঙ্গল', re: /sr(?:ee|i)mangal|srimongol|sreemongol|শ্রীমঙ্গল|lawachara|লাউয়াছড়া/, tags: ['nature', 'relax', 'family', 'photo'],
  transport: [ { id: 'nb', n: 'Cha Bagan Line non-AC bus (sample)', pp: 1000, q: 1, h: 5 }, { id: 'ab', n: 'Cha Bagan Line AC bus (sample)', pp: 1800, q: 2, h: 5 } ],
  stays: [ { id: 's1', n: 'Sobuj Guest House (sample)', room: 1400, sleeps: 3, q: 1 }, { id: 's2', n: 'Tea Leaf Cottage (sample)', room: 3400, sleeps: 3, q: 2 }, { id: 's3', n: 'Bristi Eco Resort (sample)', room: 7500, sleeps: 3, q: 3 } ],
  local: { n: 'Reserved CNG auto-rickshaw', cap: 4, day: 1600 },
  acts: [
   { id: 'm1', n: 'Lawachara forest walk', bn: 'লাউয়াছড়া বনে হাঁটা', k: ['lawachara', 'লাউয়াছড়া', 'লাউয়াছড়া'], t: ['nature', 'adventure', 'family', 'photo'], d: 2.5, w: [8, 16.5], a: 'forest', pp: 120 },
   { id: 'm2', n: 'Tea garden cycling or walk', bn: 'চা-বাগানে সাইকেল বা হাঁটা', k: ['tea garden', 'চা-বাগান', 'চা বাগান'], t: ['nature', 'relax', 'photo', 'family'], d: 2, w: [7, 17.5], a: 'tea', pp: 200 },
   { id: 'm3', n: 'Seven-layer tea tasting', bn: 'সাত রঙের চা', k: ['seven-layer', 'seven layer', 'সাত রঙের', 'সাত রঙ'], t: ['food', 'culture', 'family'], d: 1, w: [10, 20], a: 'tea', pp: 120 },
   { id: 'm4', n: 'Baikka Beel bird watching', bn: 'বাইক্কা বিলে পাখি দেখা', k: ['baikka', 'বাইক্কা'], t: ['nature', 'water', 'photo'], d: 3, w: [7, 17], a: 'beel', pp: 100 },
   { id: 'm5', n: 'Madhabpur lake', bn: 'মাধবপুর লেক', k: ['madhabpur', 'মাধবপুর'], t: ['nature', 'water', 'relax', 'photo'], d: 2, w: [9, 17.5], a: 'forest', pp: 30 },
   { id: 'm6', n: 'Manipuri weaving village', bn: 'মণিপুরি তাঁতপল্লি', k: ['manipuri', 'মণিপুরি', 'মনিপুরি'], t: ['culture', 'shopping'], d: 1.5, w: [10, 18], a: 'tea', pp: 0 } ] },
 bandarban: { name: 'Bandarban', bn: 'বান্দরবান', re: /band[ao]r\s?b[ao]n|বান্দরবান|nilgiri|নীলগিরি/, tags: ['hills', 'adventure', 'nature', 'photo'],
  transport: [ { id: 'nb', n: 'Sangu Paribahan non-AC night bus (sample)', pp: 1700, q: 1, h: 9 }, { id: 'ab', n: 'Sangu Paribahan AC night bus (sample)', pp: 2900, q: 2, h: 9 } ],
  stays: [ { id: 's1', n: 'Sangu Guest House (sample)', room: 1500, sleeps: 3, q: 1 }, { id: 's2', n: 'Hotel Pahari Meghla (sample)', room: 3300, sleeps: 3, q: 2 }, { id: 's3', n: 'Neel Megh Hill Resort (sample)', room: 7000, sleeps: 3, q: 3 } ],
  local: { n: 'Reserved chander gari (hill jeep)', cap: 12, day: 4200 },
  acts: [
   { id: 'b1', n: 'Nilgiri hilltop drive', bn: 'নীলগিরি পাহাড়চূড়া', k: ['nilgiri', 'নীলগিরি'], t: ['hills', 'photo', 'nature'], d: 4.5, w: [8, 17], a: 'nilgiri', pp: 100 },
   { id: 'b2', n: 'Chimbuk hill', bn: 'চিম্বুক পাহাড়', k: ['chimbuk', 'চিম্বুক'], t: ['hills', 'photo', 'adventure'], d: 1.5, w: [8, 17], a: 'nilgiri', pp: 50 },
   { id: 'b3', n: 'Nilachal sunset', bn: 'নীলাচলে সূর্যাস্ত', k: ['nilachal', 'নীলাচল'], t: ['photo', 'relax', 'hills', 'family'], d: 2, w: [16, 18.5], a: 'town', pp: 60 },
   { id: 'b4', n: 'Golden temple (Buddha Dhatu Jadi)', bn: 'স্বর্ণমন্দির (বুদ্ধ ধাতু জাদি)', k: ['golden temple', 'dhatu jadi', 'স্বর্ণমন্দির', 'ধাতু জাদি'], t: ['culture', 'photo', 'family'], d: 1.5, w: [9, 17], a: 'town', pp: 50 },
   { id: 'b5', n: 'Meghla park and hanging bridge', bn: 'মেঘলা পর্যটন ও ঝুলন্ত সেতু', k: ['meghla park', 'hanging bridge', 'মেঘলা পর্যটন', 'ঝুলন্ত'], t: ['family', 'relax', 'nature'], d: 2, w: [9, 17.5], a: 'town', pp: 60 },
   { id: 'b6', n: 'Sangu river boat ride', bn: 'সাঙ্গু নদীতে নৌভ্রমণ', k: ['sangu', 'সাঙ্গু'], t: ['water', 'nature', 'adventure'], d: 2.5, w: [9, 17], a: 'river', grp: 1800, cap: 8 } ] }
};
"""

# helpers + the package engine: shared by the code nodes that pick the package and price it
UTIL_JS = r"""
const lc = s => String(s ?? '').toLowerCase();
const digits = s => String(s ?? '').replace(/[০-৯]/g, c => '০১২৩৪৫৬৭৮৯'.indexOf(c));
const toBn = s => String(s).replace(/\d/g, d => '০১২৩৪৫৬৭৮৯'[d]);
const tk = v => 'Tk ' + Math.round(Number(v) || 0).toLocaleString('en-IN');
const hm = h => { const m = Math.round(h * 60); const H = Math.floor(m / 60) % 24, M = m % 60; return (H % 12 || 12) + ':' + String(M).padStart(2, '0') + (H < 12 ? ' AM' : ' PM'); };
const addDays = (iso, n) => new Date(Date.parse(iso + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10);
const dow = iso => new Date(iso + 'T00:00:00Z').getUTCDay();
const DN = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dlabel = iso => DN[dow(iso)] + ' ' + Number(iso.slice(8)) + ' ' + MN[Number(iso.slice(5, 7)) - 1] + ' ' + iso.slice(0, 4);
// text guard: keep only sentences without digits, money words or links
const badText = s => /[0-9০-৯]|৳|\b(?:tk|taka|bdt|discount|free of charge|guarantee\w*)\b|টাকা|ছাড়|ছাড়|গ্যারান্টি|https?:|www\./i.test(s);
"""

ENGINE_JS = r"""
const WEEKEND = 0.15; // sample rule: Thursday and Friday nights cost 15% more
// feasible day plan: opening windows, travel time between areas, lunch break, late start on day 1, early finish on the last day
function dayPlan(D, b, saver) {
  const left = D.acts.filter(a => !saver || !(a.pp > 300)); const days = []; const perDay = b.pace === 'relaxed' ? 2 : 3;
  const want = a => a.t.reduce((s, t) => s + (b.interests.includes(t) ? 3 : 0), 0) + (b.children && a.t.includes('family') ? 2 : 0) + (b.children && a.t.includes('adventure') ? -2 : 0) + (a.pp > 300 ? 0 : 1);
  for (let d = 0; d < b.days; d++) {
    const last = d === b.days - 1; let cur = d === 0 ? 10 : 8.5; const end = last ? 18 : 21.5; let area = null, lunch = false; const items = [];
    for (let k = 0; k < perDay + (last ? 0 : 1); k++) {
      let best = null;
      for (const a of left) {
        if (a.first && d > 0) continue; if (a.late && d === 0) continue; if (a.end && !last) continue; if (last && d > 0 && k === 0 && D.min && a.end !== 2) continue;
        const move = !area || area === a.a ? 0.5 : 1; let start = Math.max(cur + (items.length ? move : 0), a.w[0]);
        let lun = null; if (!lunch && start + a.d > 13.5 && start >= 12) { lun = Math.max(cur, 12.5); start = Math.max(start, lun + 1 + (items.length ? move : 0)); }
        start = Math.ceil(start * 2) / 2; const fin = start + a.d;
        if (fin > a.w[1] || fin > end) continue;
        const score = want(a) + (a.first || a.end === 2 ? 50 : 0) - (start - cur) * 0.9 - (area && area !== a.a ? 1.5 : 0);
        if (!best || score > best.score) best = { a, start, fin, score, lun };
      }
      if (!best) break;
      if (best.lun !== null) { items.push({ kind: 'meal', n: 'Lunch break (own cost)', start: best.lun, fin: best.lun + 1 }); lunch = true; }
      items.push({ kind: 'act', id: best.a.id, n: best.a.n, bn: best.a.bn, start: best.start, fin: best.fin, area: best.a.a });
      if (best.start < 13 && best.fin > 13) { lunch = true; }
      cur = best.fin; area = best.a.a; left.splice(left.indexOf(best.a), 1);
    }
    if (!items.filter(i => i.kind === 'act').length) items.push({ kind: 'free', n: 'Free time near the hotel', start: Math.max(cur, 10), fin: Math.max(cur, 10) + 3 });
    days.push({ day: d + 1, items });
  }
  return days;
}
// price list for one package: every line = quantity x sample rate
function priceOf(D, b, t, s, plan, margin) {
  const n = b.people, lines = []; const add = (label, qty, amount, group) => lines.push({ label, qty, amount: Math.round(amount), group });
  add(t.n + ', Dhaka return', n + ' x ' + tk(t.pp), n * t.pp, 'Transport');
  if (b.nights) { const rooms = Math.ceil(n / s.sleeps); let wk = 0; if (b.start) for (let i = 0; i < b.nights; i++) if ([4, 5].includes(dow(addDays(b.start, i)))) wk++;
    add(s.n + ', breakfast included', rooms + ' room' + (rooms > 1 ? 's' : '') + ' x ' + b.nights + ' night' + (b.nights > 1 ? 's' : '') + ' x ' + tk(s.room), rooms * b.nights * s.room, 'Stay');
    if (wk) add('Weekend rate, Thu and Fri nights (+15%)', rooms + ' x ' + wk + ' night' + (wk > 1 ? 's' : ''), rooms * wk * s.room * WEEKEND, 'Stay'); }
  const veh = Math.ceil(n / D.local.cap); add(D.local.n, veh + ' x ' + b.days + ' day' + (b.days > 1 ? 's' : '') + ' x ' + tk(D.local.day), veh * b.days * D.local.day, 'Local transport');
  for (const d of plan) for (const i of d.items) if (i.kind === 'act') { const a = D.acts.find(x => x.id === i.id);
    if (a.grp) { const g = Math.ceil(n / a.cap); add(a.n, g + ' boat' + (g > 1 ? 's' : '') + ' x ' + tk(a.grp), g * a.grp, 'Activities'); }
    else if (a.pp) add(a.n, n + ' x ' + tk(a.pp), n * a.pp, 'Activities'); }
  const subtotal = lines.reduce((x, l) => x + l.amount, 0), marginAmt = Math.round(subtotal * margin / 100), total = subtotal + marginAmt;
  return { lines, subtotal, margin_pct: margin, margin: marginAmt, total, per_person: Math.ceil(total / n) };
}
// every transport x stay x activity-level combination, priced
function packages(D, b, margin) {
  const out = []; const plans = [dayPlan(D, b, false), dayPlan(D, b, true)];
  const same = JSON.stringify(plans[0]) === JSON.stringify(plans[1]);
  for (const t of D.transport) for (const s of (b.nights ? D.stays : [D.stays[0]])) for (const lv of (same ? [0] : [0, 1])) {
    const price = priceOf(D, b, t, s, plans[lv], margin); out.push({ t, s, saver: !!lv, plan: plans[lv], price, q: t.q * 2 + s.q * 2 + (lv ? 0 : 1) }); }
  return out.sort((x, y) => x.price.total - y.price.total);
}
"""

GUARD = "if (!ctx || !ctx.text) throw new Error('Skipped because an earlier step failed.');\n"


def sub(wid, name, note, steps):
    """steps: list of (kind, node_name, js). kind = 'code' | 'brief' (must define gbody) | 'llm' | 'parse' (ctx from brief + r).
    If both free models fail, the parse step still runs: ai is null there and the code writes a labelled rule-based result."""
    wf = WF(name, wid)
    wf.note(note, [-460, -340], 440, 300)
    wf.sub_trigger([0, 0])
    names, x, brief = ["Called by parent workflow"], 0, None
    for kind, nm, js in steps:
        x += 220
        if kind == "code":
            wf.code(nm, "const ctx = $input.first().json.ctx;\n" + GUARD + UTIL_JS + js + "\nreturn [{ json: { ctx } }];", [x, 0])
        elif kind == "brief":
            brief = nm
            wf.code(nm, "const ctx = $input.first().json.ctx;\n" + GUARD + UTIL_JS + js + "\nreturn [{ json: { ctx, gbody } }];", [x, 0])
        elif kind == "llm":
            wf.llm(nm, [x, 0])
            for n in wf.nodes:
                if n["name"] == nm:
                    n["maxTries"], n["waitBetweenTries"] = 3, 5000
                if n["name"] == nm + " · fallback":
                    n["onError"] = "continueRegularOutput"
        elif kind == "parse":
            wf.code(nm, "const ctx = $('%s').first().json.ctx; const r = $input.first().json;\n" % brief
                    + "let ai = null; try { ai = gjson(r); ctx.models = (ctx.models || []).concat(String(r.model || 'free model').replace(/^.*\\//, '')); } catch (e) { ai = null; }\n"
                    + UTIL_JS + js + "\nreturn [{ json: { ctx } }];", [x, 0])
        names.append(nm)
    wf.chain(*names)
    return wf.dump()


LLM = "Free LLM (Groq gpt-oss → OpenRouter :free)"
TAGS = ["beach", "nature", "hills", "water", "culture", "food", "shopping", "adventure", "family", "photo", "relax"]


# ============================================================================================
# SW1 · Trip brief: AI reads, code re-parses the numbers and dates
# ============================================================================================
def sw1():
    sub("szCsTravBrief001", "CS-TR · Travel quote · 1 Trip brief (AI read + code re-parse)",
        "## Sub-workflow 1 · Trip brief\nA fast free model reads the enquiry (English, Bangla or Banglish) and extracts destination, dates, days, travellers, budget and interests.\n\n"
        "**Code re-reads every number:** 4 jon, ৪ জন, family of 5, 2 adults 1 child; 3 din, ২ রাত; 40 hazar, ৪০ হাজার, 1.2 lakh, per person or total; 25 Dec, ২৫ ডিসেম্বর, 25-27 December, agami shukrobar. "
        "The code value wins. An AI number is used only when the same number is in the text.\n\nWhat is missing becomes a question for the customer, with a labelled assumption so a draft plan can still be made. If the AI is busy, code does the whole step.",
        [("brief", "Build extraction prompt", gbody(
            "`You are a travel desk assistant in Bangladesh. Read this customer enquiry (English, Bangla or Banglish; contact details are masked) and extract facts only. Never guess a number that is not written: use 0 or an empty string.\nTODAY: ${ctx.today}\nENQUIRY: <<<${ctx.text}>>>\nFields: destination (place in Bangladesh as written in English, or empty), days (number of days, 0 if not written), nights (0 if not written), adults, children, people (total travellers), budget_bdt (number in taka, 1 hazar = 1000, 1 lakh = 100000), budget_basis (total or per person), start_date (YYYY-MM-DD or empty), interests (only from this list: " + ", ".join(TAGS) + "), special_requests (max 4 short English phrases exactly based on the enquiry, for example AC bus, elderly parent, vegetarian food), summary (one neutral English sentence).`",
            schema=S({"destination": STR, "days": NUM, "nights": NUM, "adults": NUM, "children": NUM, "people": NUM, "budget_bdt": NUM, "budget_basis": STR, "start_date": STR, "interests": ARR, "special_requests": ARR, "summary": STR}),
            temp=0.1, fast=True, max_tokens=1500)),
         ("llm", LLM, ""),
         ("parse", "Re-parse + validate (code)", CATALOG_JS + r"""
const TAGS = __TAGS__;
const g = ai || {}; if (!ai) ctx.fallbacks.push('Trip brief: rule-based (free AI busy)');
const how = {}, questions = [], assumed = [];
// Bangla and Banglish number words -> digits
const NW = { ek: 1, dui: 2, tin: 3, char: 4, chaar: 4, pach: 5, panch: 5, paanch: 5, choy: 6, chhoy: 6, sat: 7, shat: 7, at: 8, aat: 8, noy: 9, dosh: 10, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
  'এক': 1, 'দুই': 2, 'তিন': 3, 'চার': 4, 'পাঁচ': 5, 'ছয়': 6, 'ছয়': 6, 'সাত': 7, 'আট': 8, 'নয়': 9, 'দশ': 10 };
let T = lc(digits(ctx.text)).replace(/(\d),(?=\d)/g, '$1');
T = T.replace(/(^|[\s,(])(ek|dui|tin|ch?a+r|pa+n?ch|ch?hoy|sh?at|a+t|noy|dosh|one|two|three|four|five|six|seven|eight|nine|ten|এক|দুই|তিন|চার|পাঁচ|ছয়|ছয়|সাত|আট|নয়|দশ)(?=\s*(?:jon|জন|din|দিন|ra+t|রাত|days?|nights?|people|persons?|adults?|friends?|bondhu|বন্ধু|kids?|child(?:ren)?|ha[zj]ar|হাজার|la(?:kh|c|k)|লাখ))/g, (m, a, w) => a + (NW[w] || w));
const num = re => { const m = T.match(re); return m ? Number(m[1]) : 0; };
const inText = n => n > 0 && new RegExp('(^|[^\\d.])' + n + '(?!\\d)').test(T);
// ---- travellers
let children = num(/(\d{1,2})\s*(?:(?:jon|জন)\s*)?(?:kids?|child(?:ren)?|bachcha|baccha|bacha|শিশু|বাচ্চা)/); let adults = num(/(\d{1,2})\s*(?:adults?|prapto|বড়|বড়|প্রাপ্তবয়স্ক)/);
let people = num(/(\d{1,2})\s*(?:jon|জন|people|persons?|pax|travell?ers?|friends?|bondhu|বন্ধু|members?|of us)/) || num(/(?:family|group|party)\s+of\s+(\d{1,2})/);
if (adults) people = Math.max(people, adults + children); if (people) how.travellers = 'code';
if (!people && /\bcouple\b|honeymoon|হানিমুন|দম্পতি|husband|wife|\bbou\b/.test(T)) { people = 2; how.travellers = 'code: couple'; }
if (!people && inText(Number(g.people))) { people = Number(g.people); how.travellers = 'AI (number checked in text)'; }
if (!people) { people = 2; assumed.push('2 travellers'); questions.push('How many people are travelling, and are there any children?'); }
if (people > 20) throw new Error('This demo plans trips for up to 20 travellers. Please try a smaller group. / এই ডেমোতে সর্বোচ্চ ২০ জনের ট্যুর করা যায়।');
if (children >= people) children = Math.max(0, people - 1);
// ---- dates
const MON = [['jan(?:uary)?', 'জানুয়ারি|জানুয়ারি|জানুয়ারী'], ['feb(?:ruary)?', 'ফেব্রুয়ারি|ফেব্রুয়ারি|ফেব্রুয়ারী'], ['mar(?:ch)?', 'মার্চ'], ['apr(?:il)?', 'এপ্রিল'], ['may', 'মে'], ['june?', 'জুন'], ['july?', 'জুলাই'], ['aug(?:ust)?', 'আগস্ট'], ['sep(?:t|tember)?', 'সেপ্টেম্বর'], ['oct(?:ober)?', 'অক্টোবর'], ['nov(?:ember)?', 'নভেম্বর'], ['dec(?:ember)?|disemb[ae]r', 'ডিসেম্বর']];
const iso = (y, m, d) => { const s = y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0'); const x = new Date(s + 'T00:00:00Z'); return !isNaN(x) && x.getUTCDate() === d ? s : ''; };
let start = '', end = '';
const future = (m, d, y) => { let Y = y || Number(ctx.today.slice(0, 4)); let s = iso(Y, m, d); if (s && s < ctx.today && !y) s = iso(Y + 1, m, d); return s; };
MON.forEach((p, i) => { if (start) return; const mm = '(?:(?:' + p[0] + ')(?![a-z])|(?:' + p[1] + '))';
  let m = T.match(new RegExp('(\\d{1,2})(?:st|nd|rd|th)?\\s*(?:-|–|to|theke|থেকে)\\s*(\\d{1,2})(?:st|nd|rd|th)?\\s*' + mm + '(?:\\s*,?\\s*(20\\d{2}))?'));
  if (m) { start = future(i + 1, Number(m[1]), Number(m[3]) || 0); end = future(i + 1, Number(m[2]), Number(m[3]) || 0); return; }
  m = T.match(new RegExp('(\\d{1,2})(?:st|nd|rd|th|e|i|শে|ই|লা|রা)?\\s*(?:of\\s*)?' + mm + '(?:\\s*,?\\s*(20\\d{2}))?')); if (m) { start = future(i + 1, Number(m[1]), Number(m[2]) || 0); return; }
  m = T.match(new RegExp('(?:^|\\s)' + mm + '\\s*(\\d{1,2})(?!\\d)(?:st|nd|rd|th)?(?:\\s*,?\\s*(20\\d{2}))?')); if (m) start = future(i + 1, Number(m[1]), Number(m[2]) || 0); });
if (!start) { const m = T.match(/(\d{1,2})[\/.](\d{1,2})[\/.](20\d{2})/); if (m) start = iso(Number(m[3]), Number(m[2]), Number(m[1])); }
if (!start) { const m = T.match(/(20\d{2})-(\d{2})-(\d{2})/); if (m) start = iso(Number(m[1]), Number(m[2]), Number(m[3])); }
if (!start) { const WD = [['sunday|robibar|রবিবার', 0], ['monday|sombar|shombar|সোমবার', 1], ['tuesday|mongolbar|মঙ্গলবার', 2], ['wednesday|budhbar|বুধবার', 3], ['thursday|brihospotibar|বৃহস্পতিবার', 4], ['friday|shukrobar|sukrobar|শুক্রবার', 5], ['saturday|shonibar|sonibar|শনিবার', 6]];
  const w = WD.find(([re]) => new RegExp(re).test(T)); if (w) { let d = 1; while (dow(addDays(ctx.today, d)) !== w[1]) d++; start = addDays(ctx.today, d); assumed.push('start on the next ' + DN[w[1]] + ' (' + dlabel(start) + ')'); } }
if (start) how.start_date = 'code';
if (start && start <= ctx.today) { questions.push('The date ' + dlabel(start) + ' is too soon or already past. Which date did you mean?'); start = ''; end = ''; }
if (!start) questions.push('Which date do you want to start? Weekend nights have a different room rate.');
// ---- length
let days = num(/(\d{1,2})\s*(?:-\s*)?(?:days?|din(?:er)?|দিন(?:ের)?)(?![a-z])/), nights = num(/(\d{1,2})\s*(?:-\s*)?(?:nights?|ra+t(?:er)?|রাত(?:ের)?)(?![a-z])/);
if (!days && nights) days = nights + 1; if (!days && /\bweek\b|shoptaho|সপ্তাহ(?!ান্ত)/.test(T)) days = 7; if (days) how.days = 'code';
if (!days && start && end && end > start) { days = Math.round((Date.parse(end) - Date.parse(start)) / 864e5) + 1; how.days = 'code: date range'; }
if (!days && inText(Number(g.days))) { days = Number(g.days); how.days = 'AI (number checked in text)'; }
if (!days) { days = 3; assumed.push('3 days, 2 nights'); questions.push('How many days do you want to stay?'); }
if (days > 5) { ctx.notes.push('The sample catalogue supports up to 5 days, so this draft covers the first 5 of ' + days + '.'); days = 5; }
days = Math.max(1, days);
// ---- budget
let budget = 0; const SC = [[/(\d+(?:\.\d+)?)\s*(?:la(?:kh|c|k)s?|লাখ|লক্ষ)/, 1e5], [/(\d+(?:\.\d+)?)\s*(?:ha[zj]ar|hajar|হাজার|thousand|k)(?![a-z])/, 1e3], [/(?:৳|tk\.?|bdt|taka|budget|বাজেট)\s*(?:is|around|about|holo|:|=|~|প্রায়|প্রায়)?\s*(\d{4,7})/, 1], [/(\d{4,7})\s*(?:৳|tk|taka|টাকা|bdt|\/-)/, 1]];
for (const [re, k] of SC) { const m = T.match(re); if (m) { budget = Math.round(Number(m[1]) * k); how.budget = 'code: ' + m[0].trim(); break; } }
if (!budget && Number(g.budget_bdt) >= 1000 && inText(Number(g.budget_bdt))) { budget = Math.round(g.budget_bdt); how.budget = 'AI (number checked in text)'; }
const perHead = /per\s*(?:person|head)|\beach\b|jon\s*proti|jonproti|proti\s*jon|matha\s*pichu|জনপ্রতি|প্রতিজন|প্রতি জন|মাথাপিছু/.test(T);
const budgetTotal = budget ? (perHead ? budget * people : budget) : 0;
if (!budget) questions.push('Do you have a budget in mind, in total or per person?');
// ---- destination
let dest = Object.keys(CAT).find(k => CAT[k].re.test(T)); if (dest) how.destination = 'code';
if (!dest && g.destination) { dest = Object.keys(CAT).find(k => CAT[k].re.test(lc(g.destination))); if (dest) how.destination = 'AI'; }
const IK = [['beach', /beach|sea\b|shomudro|somudro|সমুদ্র|সৈকত|সাগর/], ['hills', /hill|pahar|পাহাড়|পাহাড়|mountain|cloud|megh|মেঘ/], ['nature', /nature|forest|prokriti|প্রকৃতি|বন\b|tea garden|cha bagan|চা.?বাগান|jhorna|ঝরনা|waterfall/], ['water', /boat|nouka|নৌকা|river|nodi|নদী|lake/], ['culture', /temple|shrine|mazar|মাজার|histor|culture|মন্দির|ঐতিহ্য/],
  ['food', /food|seafood|khabar|খাবার|dinner|মাছ/], ['shopping', /shopping|kenakata|কেনাকাটা|market/], ['adventure', /adventure|trek|hike|hiking|ট্রেকিং|অ্যাডভেঞ্চার/], ['photo', /photo|sunset|surjasto|chobi|ছবি|সূর্যাস্ত/], ['relax', /relax|rest\b|quiet|aram|আরাম|বিশ্রাম|honeymoon|shanto|শান্ত/], ['family', /family|poribar|পরিবার|kids?|child|baccha|বাচ্চা|শিশু|parents?|ma-?baba|মা-?বাবা/]];
let interests = IK.filter(([, re]) => re.test(T)).map(x => x[0]); for (const t of arr(g.interests)) if (TAGS.includes(lc(t)) && !interests.includes(lc(t))) interests.push(lc(t));
if (!dest && g.destination && String(g.destination).trim()) throw new Error('"' + clip(g.destination, 40) + '" is not in the small sample catalogue of this demo. Please try Cox\'s Bazar, Sylhet, Sajek, Sreemangal or Bandarban. / এই ডেমোতে কক্সবাজার, সিলেট, সাজেক, শ্রীমঙ্গল ও বান্দরবান আছে।');
const OTHER = T.match(/dubai|thailand|bangkok|kolkata|nepal|kathmandu|malaysia|singapore|maldives|\bbali\b|bhutan|india|darjeeling|turkey|saint martin|st\.? martin|kuakata|rangamati|sundarban|দুবাই|থাইল্যান্ড|কলকাতা|নেপাল|মালয়েশিয়া|সিঙ্গাপুর|মালদ্বীপ|ভুটান|ভারত|দার্জিলিং|সেন্ট মার্টিন|কুয়াকাটা|রাঙ্গামাটি|সুন্দরবন/);
if (!dest && OTHER) throw new Error('"' + OTHER[0] + '" is not in the small sample catalogue of this demo. Please try Cox\'s Bazar, Sylhet, Sajek, Sreemangal or Bandarban. / এই ডেমোতে কক্সবাজার, সিলেট, সাজেক, শ্রীমঙ্গল ও বান্দরবান আছে।');
if (!dest) { const sc = k => CAT[k].tags.reduce((s, t) => s + (interests.includes(t) ? 1 : 0), 0); dest = Object.keys(CAT).sort((x, y) => sc(y) - sc(x))[0]; assumed.push(CAT[dest].name + ' as the destination'); questions.push('Which place do you want to visit?'); }
if (CAT[dest].min && days < CAT[dest].min) { days = CAT[dest].min; ctx.notes.push(CAT[dest].name + ' needs at least ' + days + ' days, so this draft covers ' + days + ' days.'); }
nights = days - 1;
if (!interests.length) interests = CAT[dest].tags.slice();
const pace = children || /elder|parents?|boyoshko|ma-?baba|বয়স্ক|বয়স্ক|মা-?বাবা|relax|aram|আরাম|slow/.test(T) ? 'relaxed' : 'normal';
const style = /luxury|premium|best hotel|5 star|resort|রিসোর্ট|বিলাস/.test(T) ? 'comfort' : /cheap|low budget|kom (?:khoroch|budget|taka)|sosta|কম খরচ|সস্তা|student/.test(T) ? 'budget' : 'standard';
const ac = /non-?\s?ac\b|নন.?এসি/.test(T) ? 'no' : /\bac\b|এসি/.test(T) ? 'yes' : ''; if (ac === 'yes') how.transport = 'code: AC asked';
if (children) questions.push('How old are the children? This draft charges a full seat for everyone.');
ctx.brief = { dest, destination: CAT[dest].name, destination_bn: CAT[dest].bn, start, days, nights, people, adults: people - children, children, budget_total: budgetTotal, budget_said: budget, budget_basis: budget ? (perHead ? 'per person' : 'total') : '', interests: interests.slice(0, 6), pace, style, ac,
  special: arr(g.special_requests).map(s => clip(s, 60)).filter(s => s && !/budget|taka|\btk\b|\d/i.test(s) && !Object.values(CAT).some(D => D.re.test(lc(s)))).slice(0, 4), parsed_by: how, assumed, questions: questions.slice(0, 5) };
""".replace("__TAGS__", json.dumps(TAGS)))])


# ============================================================================================
# SW2 · Itinerary: code picks the package and builds a feasible plan, AI writes the day texts
# ============================================================================================
def sw2():
    sub("szCsTravItin0002", "CS-TR · Travel quote · 2 Itinerary (code plans, AI describes)",
        "## Sub-workflow 2 · Itinerary\n**Code builds the plan:** it prices every transport x stay x activity level in the sample catalogue, picks the best package inside the budget (or the cheapest one if nothing fits) and schedules each day with opening windows, travel time between areas, a lunch break, a late start on arrival day and an early finish on the last day.\n\n"
        "**AI writes only the day titles and descriptions**, from the chosen items, in the customer's language. A guard drops any sentence with a number, a price or a place that is not in that day's plan.\n\nAll suppliers and prices are fictional.",
        [("code", "Pick package + plan days (code)", CATALOG_JS + ENGINE_JS + r"""
const b = ctx.brief, D = CAT[b.dest];
let all = packages(D, b, ctx.margin); const every = all;
if (b.ac === 'yes') { const f = all.filter(p => p.t.q >= 2); if (f.length) all = f; } if (b.ac === 'no') all = all.filter(p => p.t.q === 1);
const pref = { budget: 1, standard: 2, comfort: 3 }[b.style]; let chosen, why;
const fits = b.budget_total ? all.filter(p => p.price.total <= b.budget_total) : [];
if (b.budget_total && fits.length) { const cand = b.style === 'budget' ? [fits[0]] : fits; chosen = cand.reduce((x, y) => y.q > x.q || (y.q === x.q && y.price.total < x.price.total) ? y : x); why = 'Best package inside the budget, from ' + all.length + ' priced combinations'; }
else if (b.budget_total) { chosen = all[0]; why = 'Nothing in the sample catalogue fits this budget, so this is the cheapest of ' + all.length + ' combinations'; }
else { chosen = all.reduce((x, y) => { const f = p => Math.abs(p.s.q - pref) * 2 + Math.abs(p.t.q - Math.min(pref, 2)) + (p.saver ? 1 : 0); return f(y) < f(x) ? y : x; }); why = 'No budget given: ' + b.style + ' package from ' + all.length + ' combinations'; }
const ix = every.indexOf(chosen);
ctx.pick = { transport: chosen.t.id, stay: chosen.s.id, saver: chosen.saver, why, combos: all.length, cheapest_total: every[0].price.total, index: ix };
ctx.days = chosen.plan.map((d, i) => { const items = [];
  if (i === 0) items.push({ time: b.start ? 'Night of ' + dlabel(addDays(b.start, -1)).replace(/ \d{4}$/, '') : 'Night before', n: chosen.t.n + ' leaves Dhaka, about ' + chosen.t.h + ' hours', kind: 'travel' }, { time: '9:00 AM', n: D.arrive ? D.arrive : b.nights ? 'Arrive, drop bags and freshen up at ' + chosen.s.n : 'Arrive and have breakfast', kind: 'stay' });
  for (const x of d.items) items.push({ time: hm(x.start) + ' - ' + hm(x.fin), n: x.n, bn: x.bn, id: x.id, kind: x.kind });
  if (i === b.days - 1) items.push({ time: '8:30 PM', n: 'Return coach to Dhaka', kind: 'travel' });
  return { day: i + 1, date: b.start ? addDays(b.start, i) : '', label: b.start ? dlabel(addDays(b.start, i)) : '', items }; });
"""),
         ("brief", "Build day-text prompt", r"""
const plan = ctx.days.map(d => ({ day: d.day, activities: d.items.filter(i => i.kind === 'act').map(i => ({ name: ctx.lang === 'Bangla' ? i.bn : i.n, part_of_day: / AM - /.test(i.time) ? 'morning' : /^(?:12|1|2|3):.. PM/.test(i.time) ? 'afternoon' : /^(?:4|5):.. PM/.test(i.time) ? 'late afternoon' : 'evening' })).map(a => ctx.lang === 'Bangla' ? { name: a.name, part_of_day: { morning: 'সকাল', afternoon: 'দুপুর', 'late afternoon': 'বিকেল', evening: 'সন্ধ্যা' }[a.part_of_day] } : a), arrival_day: d.day === 1, last_day: d.day === ctx.days.length }));
""" + gbody(
            "`You write day descriptions for a travel plan in ${ctx.brief.destination}, Bangladesh, for ${ctx.brief.children ? 'a family with children' : ctx.brief.people === 2 ? 'two travellers' : 'a group'}. LANGUAGE: ${ctx.lang === 'Bangla' ? 'natural Bangla in Bengali script' : ctx.lang === 'Banglish' ? 'natural Banglish (Bangla in Latin letters), the way people chat in Dhaka' : 'simple English'}.\nPLAN: ${JSON.stringify(plan)}\nReturn days, one per plan day with the same day number: title (3-6 words, name the main activity), text (2-3 short, warm, complete sentences with verbs, addressed to the traveller, that walk through all listed activities of that day in that order and match their part_of_day). Do not just list the names.${ctx.lang === 'Banglish' ? ' Every sentence of text must be Banglish, not English. Style example: Shokale beach e hete din shuru korben, tarpor bikele market ghure dekhben. Titles may stay in English.' : ''}\nStrict rules: mention only the listed activities. Do not add any other place, hotel, restaurant, activity, history or fact. No digits, no times, no prices, no promises about weather or views.`",
            schema=S({"days": LIST({"day": NUM, "title": STR, "text": STR})}), temp=0.25, max_tokens=2000)),
         ("llm", LLM, ""),
         ("parse", "Guard day texts (code)", CATALOG_JS + r"""
const by = {}; for (const d of arr((ai || {}).days)) by[Number(d.day)] = d; if (!ai) ctx.fallbacks.push('Day texts: rule-based (free AI busy)');
const flat = Object.values(CAT).flatMap(D => D.acts.map(a => ({ id: a.id, k: a.k })));
const L = ctx.lang; let removed = 0;
for (const d of ctx.days) { const acts = d.items.filter(i => i.kind === 'act'), ids = acts.map(a => a.id), g = by[d.day] || {};
  const GEN = /^(?:tea garden|চা.?বাগান|bamboo|ব্যাম্বু|বাঁশ|seafood|সামুদ্রিক|jeep.*|ride down|to khagra|back down|namb|nichey|chander gari|চান্দের.*)$/; // generic words are not proof of another place
  const alien = s => flat.some(a => !ids.includes(a.id) && a.k.some(k => !GEN.test(k) && lc(s).includes(k) && !flat.some(o => ids.includes(o.id) && o.k.some(q => q.includes(k) || k.includes(q)))));
  const late = acts.some(a => /(?:6:30|7:\d\d|8:\d\d|9:\d\d) PM$/.test(a.time)), sunset = acts.some(a => /sunset/i.test(a.n));
  const wrongTime = s => (!late && /\bnights?\b|starry|\bstars\b|\braat|\brater\b|রাতের|তারাভরা/i.test(s)) || (!sunset && /sunset|surjasto|সূর্যাস্ত/i.test(s));
  const script = s => L === 'Bangla' ? /[ঀ-৿]/.test(s) : !/[ঀ-৿]/.test(s);
  const ok = (s, title) => s.trim() && script(s) && (title || L !== 'Banglish' || /\b(?:shokal\w*|sokal\w*|dupur\w*|bikel\w*|bikal\w*|shondha\w*|sondha\w*|raat\w*|tarpor|erpor|apni|apnara|apnar|korben|dekhben|jaben|kore|theke|diye|ghure|ghurben|uponbhog|upobhog|hobe|shesh\w*|din)\b/i.test(s)) && !badText(s) && !alien(s) && !wrongTime(s);
  const parts = String(g.text || '').split(/(?<=[.!?।])\s+/).filter(s => s.trim()); const keep = parts.filter(s => ok(s)); removed += parts.length - keep.length;
  const names = acts.map(a => L === 'Bangla' ? a.bn : a.n); const j = names.join(L === 'Bangla' ? ', তারপর ' : L === 'Banglish' ? ', tarpor ' : ', then ');
  const fb = !names.length ? (L === 'Bangla' ? 'এই দিন নিজের মতো সময় কাটান।' : L === 'Banglish' ? 'Ei din nijer moto shomoy katan.' : 'A free day at your own pace.') : L === 'Bangla' ? 'এই দিনের পরিকল্পনা: ' + j + '।' : L === 'Banglish' ? 'Ei diner plan: ' + j + '.' : 'Plan for the day: ' + j + '.';
  d.title = g.title && ok(String(g.title), true) ? clip(g.title, 70) : (names[0] || (L === 'Bangla' ? 'অবসর দিন' : 'Free day'));
  const end = s => /[.!?।]$/.test(s) ? s : s + (L === 'Bangla' ? '।' : '.');
  const body = keep.join(' '); const miss = acts.filter(a => !flat.find(o => o.id === a.id).k.some(k => lc(body).includes(k))).map(a => L === 'Bangla' ? a.bn : a.n);
  d.text = keep.length ? end(clip(body, 600)) + (miss.length ? ' ' + (L === 'Bangla' ? 'আরও থাকছে: ' + miss.join(', ') + '।' : L === 'Banglish' ? 'Aro thakche: ' + miss.join(', ') + '.' : 'Also on the plan: ' + miss.join(', ') + '.') : '') : fb; d.by = keep.length ? 'AI' : 'rules'; }
ctx.guard_removed = removed;
""")])


# ============================================================================================
# SW3 · Quote: code prices everything, AI writes the words around the numbers
# ============================================================================================
def sw3():
    sub("szCsTravQuote003", "CS-TR · Travel quote · 3 Quote + reply (code prices, AI words)",
        "## Sub-workflow 3 · Quote and reply\n**Code computes** every line (quantity x sample rate), the weekend room rate, the agency margin, the total, the per-person price, the gap to the budget and a cheaper option (lower transport, stay or activity level, or one day less).\n\n"
        "**AI writes only words** for the WhatsApp message and the email, in the customer's language, without any digit. Code inserts the prices, dates and questions, so the numbers in the reply are always the numbers in the quote. The margin is never sent to the AI or shown to the customer.",
        [("code", "Price the quote + cheaper option (code)", CATALOG_JS + ENGINE_JS + r"""
const b = ctx.brief, D = CAT[b.dest], packs = packages(D, b, ctx.margin), cur = packs[ctx.pick.index], q = cur.price;
const gap = b.budget_total ? b.budget_total - q.total : null;
let alt = null; const diff = p => [p.t.id !== cur.t.id ? p.t.n : '', b.nights && p.s.id !== cur.s.id ? p.s.n : '', p.saver && !cur.saver ? 'no paid activity above Tk 300 per person' : ''].filter(Boolean);
const lower = packs.filter(p => p.price.total <= q.total * 0.92 && p.t.q <= cur.t.q && p.s.q <= cur.s.q && (p.saver || !cur.saver) && (b.ac !== 'yes' || p.t.q >= 2)).sort((x, y) => y.q - x.q || x.price.total - y.price.total)[0];
if (lower) alt = { total: lower.price.total, per_person: lower.price.per_person, saves: q.total - lower.price.total, change: diff(lower), kind: 'same' };
else if (b.days > (D.min || 1)) { const b2 = Object.assign({}, b, { days: b.days - 1, nights: b.nights - 1 }); const p = packages(D, b2, ctx.margin).filter(p => b.ac !== 'yes' || p.t.q >= 2)[0]; if (p.price.total < q.total) alt = { total: p.price.total, per_person: p.price.per_person, saves: q.total - p.price.total, change: [b2.days + (b2.days > 1 ? ' days' : ' day') + ' instead of ' + b.days], kind: 'shorter' }; }
if (alt && b.budget_total) alt.fits = alt.total <= b.budget_total;
ctx.quote = Object.assign({}, q, { budget: b.budget_total, gap, status: gap === null ? 'No budget given' : gap >= 0 ? 'Inside budget' : 'Over budget', alt, transport: cur.t.n, stay: b.nights ? cur.s.n : 'Day trip, no hotel', rooms: b.nights ? Math.ceil(b.people / cur.s.sleeps) : 0,
  included: [cur.t.n + ', return', b.nights ? cur.s.n + ' with breakfast' : '', D.local.n + ' on trip days', ...ctx.days.flatMap(d => d.items.filter(i => i.kind === 'act').map(i => i.n))].filter(Boolean),
  excluded: ['Lunch and other meals not listed', 'Personal expenses', 'Travel insurance'] });
"""),
         ("brief", "Build reply prompt", gbody(
            "`You write the friendly words of a travel agency reply for ${ctx.agency}. LANGUAGE: ${ctx.lang === 'Bangla' ? 'natural, polite Bangla in Bengali script' : ctx.lang === 'Banglish' ? 'natural, polite Banglish (Bangla in Latin letters), the way people chat in Dhaka' : 'simple, polite English'}.\nTRIP: ${ctx.brief.destination}. Main activities: ${ctx.days.map(d => d.items.filter(i => i.kind === 'act').map(i => ctx.lang === 'Bangla' ? i.bn : i.n)[0]).filter(Boolean).join('; ')}. This is a DRAFT: nothing is booked or arranged yet.\nSoftware adds the prices, dates, day plan and questions between your sentences, so do NOT write them.\nFields: greeting (one short sentence that thanks the customer for the enquiry, no name), pitch (1-2 sentences about the draft trip plan using only the activities above, spelled exactly as given; do not mention the budget or cost), closing (1 sentence inviting the customer to confirm or ask for changes), email_subject (short), email_opening (2 sentences that thank the customer and say a draft plan is below). Write every field in the LANGUAGE above.\nStrict rules: no digits, no prices, no discounts, no guarantees, no phone numbers, no emojis, no other places.`",
            schema=S({"greeting": STR, "pitch": STR, "closing": STR, "email_subject": STR, "email_opening": STR}), temp=0.4, max_tokens=1500)),
         ("llm", LLM, ""),
         ("parse", "Insert numbers + guard (code)", r"""
if (!ai) ctx.fallbacks.push('Reply text: rule-based template (free AI busy)');
const b = ctx.brief, q = ctx.quote, L = ctx.lang, g = ai || {}; const over = q.gap !== null && q.gap < 0;
const N = v => L === 'Bangla' ? toBn(v) : String(v); const M = v => { const s = Math.round(v).toLocaleString('en-IN'); return L === 'Bangla' ? toBn(s) + ' টাকা' : 'Tk ' + s; };
const FB = { English: { greeting: 'Thank you for your enquiry.', pitch: over ? 'Here is a draft plan. It is above your budget, so a lower-cost option is below.' : 'Here is a draft plan for your trip.', closing: 'Please confirm or tell us what to change.', email_subject: 'Your ' + b.destination + ' trip plan and quote', email_opening: 'Thank you for contacting us. We have prepared a draft plan and quote for your trip.' },
  Banglish: { greeting: 'Apnar message er jonno dhonnobad.', pitch: over ? 'Ekta draft plan dilam. Eta apnar budget er upore, tai niche kom khorocher option o ache.' : 'Apnar trip er jonno ekta draft plan dilam.', closing: 'Thik thakle confirm korun, ba ki change lagbe janan.', email_subject: b.destination + ' trip plan ar quote', email_opening: 'Amader shathe jogajog korar jonno dhonnobad. Apnar trip er ekta draft plan ar quote toiri korechi.' },
  Bangla: { greeting: 'আপনার বার্তার জন্য ধন্যবাদ।', pitch: over ? 'একটি খসড়া পরিকল্পনা দিলাম। এটি আপনার বাজেটের উপরে, তাই নিচে কম খরচের বিকল্পও আছে।' : 'আপনার ভ্রমণের জন্য একটি খসড়া পরিকল্পনা দিলাম।', closing: 'ঠিক থাকলে জানাবেন, অথবা কী বদলাতে হবে বলুন।', email_subject: b.destination_bn + ' ভ্রমণ পরিকল্পনা ও খরচ', email_opening: 'আমাদের সাথে যোগাযোগের জন্য ধন্যবাদ। আপনার ভ্রমণের একটি খসড়া পরিকল্পনা ও খরচের হিসাব তৈরি করেছি।' } }[L];
const script = s => L === 'Bangla' ? /[ঀ-৿]/.test(s) : !/[ঀ-৿]/.test(s);
const claim = s => /budget|বাজেট|khoroch|খরচ|\bcosts?\b|\bbooked\b|\breserved\b|arranged|arrange kor|book kor|বুক কর|বুকিং|নিশ্চিত করেছি|ব্যবস্থা করেছি/i.test(s);
const banglish = s => /\b(?:apnar|apni|apnader|amra|amader|jonno|korun|korben|janan|janaben|dhonnobad|ei|ar|theke|shathe|sathe|holo|kore|hobe|ache|niche|dilam)\b/i.test(s);
const end = s => /[.!?।]$/.test(s) ? s : s + (L === 'Bangla' ? '।' : '.');
const use = (k, n) => { const s = String(g[k] || '').replace(/\s+/g, ' ').trim(); return s && !badText(s) && (k === 'email_subject' || !claim(s)) && script(s) && (L !== 'Banglish' || k === 'email_subject' || banglish(s)) ? (k === 'email_subject' ? s : end(clip(s, n))) : FB[k]; };
const overLine = !over || use('pitch', 420) === FB.pitch ? '' : ' ' + (L === 'Bangla' ? 'এই পরিকল্পনা আপনার বাজেটের উপরে, তাই নিচে কম খরচের বিকল্পও আছে।' : L === 'Banglish' ? 'Ei plan apnar budget er upore, tai niche kom khorocher option o ache.' : 'This plan is above your budget, so a lower-cost option is below.');
const W = { English: { trip: 'Trip', ppl: 'travellers', d: 'days', nt: 'nights', day: 'Day', stay: 'Stay', bus: 'Transport', tot: 'Total', pp: 'per person', alt: 'Lower-cost option', q: 'Please also tell us', inc: 'Included', exc: 'Not included', sample: 'Sample demo quote: suppliers and prices are fictional.', start: 'Start' },
  Banglish: { trip: 'Trip', ppl: 'jon', d: 'din', nt: 'raat', day: 'Din', stay: 'Hotel', bus: 'Transport', tot: 'Mot khoroch', pp: 'jonproti', alt: 'Kom khorocher option', q: 'Ei gulo o janaben', inc: 'Ja ja thakche', exc: 'Ja thakche na', sample: 'Demo quote: supplier ar dam shob kalponik.', start: 'Shuru' },
  Bangla: { trip: 'ভ্রমণ', ppl: 'জন', d: 'দিন', nt: 'রাত', day: 'দিন', stay: 'হোটেল', bus: 'যাতায়াত', tot: 'মোট খরচ', pp: 'জনপ্রতি', alt: 'কম খরচের বিকল্প', q: 'এগুলোও জানাবেন', inc: 'যা থাকছে', exc: 'যা থাকছে না', sample: 'ডেমো হিসাব: সরবরাহকারী ও দাম কাল্পনিক।', start: 'শুরু' } }[L];
const QB = { 'How many people are travelling, and are there any children?': ['কতজন যাবেন, সাথে শিশু আছে কি?', 'Koyjon jaben, shathe baccha ache ki?'], 'Which date do you want to start? Weekend nights have a different room rate.': ['কোন তারিখে শুরু করতে চান? সপ্তাহান্তের রাতে রুমের ভাড়া আলাদা।', 'Kon tarikhe shuru korte chan? Weekend er raate room rent alada.'],
  'How many days do you want to stay?': ['কতদিন থাকতে চান?', 'Koydin thakte chan?'], 'Do you have a budget in mind, in total or per person?': ['বাজেট কত, মোট নাকি জনপ্রতি?', 'Budget koto, mot naki jonproti?'], 'Which place do you want to visit?': ['কোথায় যেতে চান?', 'Kothay jete chan?'],
  'How old are the children? This draft charges a full seat for everyone.': ['শিশুদের বয়স কত? এই খসড়ায় সবার পুরো সিট ধরা আছে।', 'Bacchader boyosh koto? Ei draft e shobar full seat dhora ache.'] };
const Q = b.questions.map(x => L === 'English' ? x : QB[x] ? QB[x][L === 'Bangla' ? 0 : 1] : x);
const dest = L === 'Bangla' ? b.destination_bn : b.destination;
const head = W.trip + ': ' + dest + ', ' + N(b.days) + ' ' + (L === 'English' && b.days === 1 ? 'day' : W.d) + (b.nights ? ' ' + N(b.nights) + ' ' + (L === 'English' && b.nights === 1 ? 'night' : W.nt) : '') + ', ' + N(b.people) + ' ' + W.ppl;
const plan = ctx.days.map(d => W.day + ' ' + N(d.day) + ': ' + (d.items.filter(i => i.kind === 'act').map(i => L === 'Bangla' ? i.bn : i.n).join(', ') || d.title));
const bd = s => String(s).replace(' (sample)', '');
const money = ['*' + W.tot + ': ' + M(q.total) + '* (' + M(q.per_person) + ' ' + W.pp + ')'];
const dn = b.days - 1; const altTxt = !q.alt ? '' : q.alt.kind === 'shorter' ? (L === 'Bangla' ? N(b.days) + ' দিনের বদলে ' + N(dn) + ' দিন' : L === 'Banglish' ? b.days + ' diner bodole ' + dn + ' din' : dn + (dn > 1 ? ' days' : ' day') + ' instead of ' + b.days) : q.alt.change.map(bd).join(' + ').replace('no paid activity above Tk 300 per person', L === 'Bangla' ? 'দামি অ্যাক্টিভিটি ছাড়া' : L === 'Banglish' ? 'dami activity chhara' : 'without the paid extras');
if (q.alt) money.push(W.alt + ': ' + M(q.alt.total) + ' (' + altTxt + ')');
const nl = '\n';
ctx.whatsapp = [use('greeting', 220) + ' ' + use('pitch', 420) + overLine, '', head, b.start ? W.start + ': ' + (L === 'Bangla' ? toBn(b.start.split('-').reverse().join('/')) : dlabel(b.start)) : null, ...plan, '', W.bus + ': ' + bd(q.transport), b.nights ? W.stay + ': ' + bd(q.stay) : null, ...money, Q.length ? '' : null, Q.length ? W.q + ':' : null, ...Q.map((x, i) => N(i + 1) + '. ' + x), '', use('closing', 220), ctx.agency, W.sample].filter(x => x !== null).join(nl);
ctx.email = { subject: clip(use('email_subject', 90), 90), body: [use('email_opening', 420) + (over ? overLine || ' ' + FB.pitch : ''), '', head, b.start ? W.start + ': ' + (L === 'Bangla' ? toBn(b.start.split('-').reverse().join('/')) : dlabel(b.start)) : null, '', ...ctx.days.flatMap(d => [W.day + ' ' + N(d.day) + ' - ' + d.title, d.text, '']), W.bus + ': ' + bd(q.transport), b.nights ? W.stay + ': ' + bd(q.stay) : null, ...money.map(m => m.replace(/\*/g, '')), Q.length ? '' : null, Q.length ? W.q + ':' : null, ...Q.map((x, i) => N(i + 1) + '. ' + x), '', use('closing', 220), '', ctx.agency, W.sample].filter(x => x !== null).join(nl) };
""")])


# ============================================================================================
# Main workflow + form entry
# ============================================================================================
def travel():
    sw1(); sw2(); sw3()
    wf = WF("CASE · AI Travel Itinerary & Quote Builder (public demo · main)", "szCsTravMain0001")
    arch_note(wf, "## AI Travel Itinerary & Quote Builder\nEntry points: n8n form `/form/demo-travel-itinerary`, custom web UI `GET /webhook/travel-itinerary` and its JSON API `POST /webhook/travel-itinerary-api`.\n\n"
              "Start (mask phone, email, links; detect English / Bangla / Banglish; rate limit) → **SW1** trip brief (AI reads, code re-parses people, days, dates, budget; missing questions) → "
              "**SW2** itinerary (code picks the package and a feasible day plan, AI describes it) → **SW3** quote (code: lines, margin, total, budget gap, cheaper option; AI: words of the WhatsApp and email reply) → timeline, quote and printable view.\n\n"
              "Suppliers and prices are fictional · free models (Groq gpt-oss, OpenRouter :free) with a labelled rule-based fallback. Production: enquiries from WhatsApp or Messenger, the agency's own rate sheet, PDF quote, CRM follow-up.", h=420)
    multi_main(wf, "travel-itinerary", "travel-itinerary-api", ui_h.page_html(), r"""
let raw = String(pick(f, 'enquiry', 'Customer enquiry') || '').replace(/\r/g, '').trim();
if (raw.length < 12) throw new Error('Please write the travel enquiry: where, how many days, how many people and the budget. / কোথায়, কতদিন, কতজন আর বাজেট কত লিখুন।');
raw = clip(raw, 1500);
// privacy: mask contact details before any AI call
raw = raw.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '[email]').replace(/(?:\+?(?:88|৮৮)[\s-]?)?[0০][1১][3-9৩-৯][0-9০-৯]{2}[\s-]?[0-9০-৯]{3}[\s-]?[0-9০-৯]{3}/g, '[phone]').replace(/https?:\/\/\S+/g, '[link]');
const bnLetters = (raw.match(/[ঀ-৿]/g) || []).length, laLetters = (raw.match(/[a-z]/gi) || []).length;
const bw = (raw.toLowerCase().match(/\b(?:jon|din|raat|rat|taka|hazar|hajar|jabo|jete|chai|amra|ami|amar|lagbe|koto|valo|bhalo|shathe|sathe|theke|jonno|kore|diye|ghurte|hobe|er|ar|porjonto|modhye|moddhe)\b/g) || []).length;
const lang = bnLetters > laLetters ? 'Bangla' : bw >= 2 ? 'Banglish' : 'English';
const agency = clip(String(pick(f, 'agency', 'Agency name (fictional)') || 'Meghdut Travels (fictional)').trim(), 60);
let margin = Number(pick(f, 'margin', 'Agency margin %')); if (pick(f, 'margin', 'Agency margin %') === '' || !isFinite(margin)) margin = 12; margin = Math.max(0, Math.min(40, margin));
const today = new Date(Date.now() + 6 * 3600e3).toISOString().slice(0, 10);
return [{ json: { ctx: { via, t0, text: raw, lang, agency, margin, today, notes: [], fallbacks: [], models: [] } } }];""",
               [("SW1 · Trip brief (AI + code re-parse)", "szCsTravBrief001", False),
                ("SW2 · Itinerary (code plan + AI text)", "szCsTravItin0002", False),
                ("SW3 · Quote + customer reply", "szCsTravQuote003", False)],
               r"""
const b = ctx.brief, q = ctx.quote; const tk = v => 'Tk ' + Math.round(v).toLocaleString('en-IN');
const result = { seconds: Math.round((Date.now() - ctx.t0) / 1000), models: [...new Set(ctx.models)], fallbacks: ctx.fallbacks, notes: ctx.notes, language: ctx.lang, agency: ctx.agency,
  brief: b, pick: { why: ctx.pick.why, combos: ctx.pick.combos }, days: ctx.days, guard_removed: ctx.guard_removed || 0, quote: q, whatsapp: ctx.whatsapp, email: ctx.email, sample_notice: 'All suppliers and prices are fictional sample data.' };
const html = '<div style="text-align:center">' + BADGE(tk(q.total), '#0a84ff') + ' ' + BADGE(tk(q.per_person) + ' per person', '#5e5ce6') + ' ' + BADGE(q.status, q.gap === null ? '#5b6b80' : q.gap >= 0 ? '#1f9d55' : '#d93a3f') + '</div>' +
  P('<b>Fictional sample data:</b> every supplier and price here is invented.') + (ctx.fallbacks.length ? P('<b>' + esc(ctx.fallbacks.join(' · ')) + '</b>') : '') +
  '<div ' + CARD + '><b>' + esc(b.destination + ' · ' + b.days + ' days · ' + b.people + ' travellers') + '</b>' + P(esc(ctx.pick.why)) + (b.assumed.length ? P('<b>Assumed:</b> ' + esc(b.assumed.join(', '))) : '') + (b.special.length ? P('<b>Requests noted:</b> ' + esc(b.special.join(', '))) : '') + (b.questions.length ? H('Questions for the customer') + UL(b.questions) : '') + '</div>' +
  ctx.days.map(d => '<div ' + CARD + '><b>Day ' + d.day + (d.label ? ' · ' + esc(d.label) : '') + ' · ' + esc(d.title) + '</b>' + P(esc(d.text)) + TABLE(d.items.map(i => [i.time, i.n])) + '</div>').join('') +
  '<div ' + CARD + '><b>Quote</b>' + GRID(['Item', 'Quantity', 'Amount'], q.lines.map(l => [esc(l.label), esc(l.qty), tk(l.amount)]).concat([['Subtotal', '', tk(q.subtotal)], ['Agency margin (internal)', q.margin_pct + '%', tk(q.margin)], ['<b>Total</b>', b.people + ' travellers', '<b>' + tk(q.total) + '</b>']])) +
  (q.gap !== null ? P(q.gap >= 0 ? tk(q.gap) + ' left in the budget' : tk(-q.gap) + ' over the budget') : '') + (q.alt ? P('<b>Lower-cost option:</b> ' + tk(q.alt.total) + ', saves ' + tk(q.alt.saves) + ' (' + esc(q.alt.change.join(' + ')) + ')') : '') + '</div>' +
  '<div ' + CARD + '><b>WhatsApp reply (' + esc(ctx.lang) + ')</b>' + P(nl2br(ctx.whatsapp)) + '</div><div ' + CARD + '><b>Email: ' + esc(ctx.email.subject) + '</b>' + P(nl2br(ctx.email.body)) + '</div>' + FOOT;""",
               "Travel quote ready", rate=(20, 80))
    wf.dump()
    form_entry("szCsTravForm0001", "CS-TR · Travel quote · Form entry (public n8n form)", "szCsTravMain0001",
               "AI Travel Itinerary & Quote Builder · live demo",
               "Paste a travel enquiry in English, Bangla or Banglish. Four connected workflows read the trip brief, build a day plan from a small fictional catalogue, price it and draft the WhatsApp and email reply. All suppliers and prices are fictional. Richer view with a printable quote: https://n8n.saizul.com/webhook/travel-itinerary",
               "demo-travel-itinerary", [
                   field("Customer enquiry", "enquiry", "textarea", required=True, extra={"defaultValue": ui_h.SAMPLES[0]["text"]}),
                   field("Agency name (fictional)", "agency", extra={"defaultValue": "Meghdut Travels (fictional)"}),
                   field("Agency margin %", "margin", "number", extra={"defaultValue": "12"}),
               ], "Build itinerary and quote", "Travel quote ready")
    return wf.id


ALL = {"travel": travel}

if __name__ == "__main__":
    for k in sys.argv[1:] or list(ALL):
        ALL[k]()
    print("built", sys.argv[1:] or list(ALL), "into", OUT)
