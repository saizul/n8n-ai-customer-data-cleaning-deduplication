# AI Customer List Cleaner

A customer list cleaner built from four connected n8n workflows. Paste a CSV with mixed names, phone numbers, emails and dates, in English or Bangla. Code cleans the safe cases and writes every change to a log, asks about the unclear ones, and scores possible duplicates with reasons. AI helps only with unclear column names and borderline pairs, and it never sees full contact details. Nothing is merged until you say so. All sample contacts are fictional.

**Live web UI:** https://n8n.saizul.com/webhook/customer-list-cleaner  
**n8n form version:** https://n8n.saizul.com/form/demo-customer-list-cleaner  
**Case study:** https://saizul.com/project/?id=ai-data-cleaning

![Result for the messy CRM sample: usable phone numbers, emails and dates before and after, and the columns with who named them (fictional contacts)](screenshots/ui-summary.webp)

> **Note:** This public demo runs on free AI models (Groq gpt-oss and OpenRouter free models), so accuracy is limited. With paid, better models the output is much better.
>
> **নোট:** এই ডেমোতে ফ্রি AI মডেল ব্যবহার করা হয়েছে, তাই নির্ভুলতা সীমিত। পেইড ও উন্নত মডেল ব্যবহার করলে আউটপুট অনেক ভালো হবে।

## The problem

A customer list that has grown for a few years is written by many hands. One phone number has a country code, the next lost its leading zero in a spreadsheet, a third is in Bangla digits. The date 03/04/2026 can be March or April. The same person is in the list twice, once as Farhana Akter and once as Farhana Akhter with a mistyped Gmail address. Cleaning this by hand takes hours, and a tool that fixes everything silently is worse: nobody can tell later which value was changed or which contact disappeared.

## Architecture

```mermaid
flowchart LR
  S0["Contact list in<br/><small>CSV · up to 100 contacts · English · Bangla</small>"]
  S1["Read the file<br/><small>code · separator, quotes, uneven rows</small>"]
  S2["SW1 · Name the columns<br/><small>AI sees headers and shapes only</small>"]
  S3["Check the names<br/><small>code · does the content fit?</small>"]
  S4["SW2 · Clean the cells<br/><small>code · every change goes to a log</small>"]
  S5["Score the duplicates<br/><small>code · points with reasons</small>"]
  S6["SW3 · Borderline pairs<br/><small>AI opinion · contact details masked</small>"]
  S7["Check the opinion<br/><small>code · wrong claims removed</small>"]
  S8["You decide<br/><small>accept · merge · keep both · download</small>"]
  S0 --> S1
  S1 --> S2
  S2 --> S3
  S3 --> S4
  S4 --> S5
  S5 --> S6
  S6 --> S7
  S7 --> S8
  classDef ai fill:#eef0ff,stroke:#5e5ce6
  class S2 ai
  class S6 ai
```

| Entry point | URL | Returns |
|---|---|---|
| Custom web UI | `GET /webhook/customer-list-cleaner` | HTML page (`ui/index.html`), served by a Respond to Webhook node |
| JSON API | `POST /webhook/customer-list-cleaner-api` | JSON used by the web UI (CORS enabled, errors returned as `{ok:false,error}`) |
| n8n form | `/form/demo-customer-list-cleaner` | Server-rendered result page (separate small workflow that calls the main one) |

### Example API call

```bash
curl -s -X POST https://n8n.saizul.com/webhook/customer-list-cleaner-api -H 'Content-Type: application/json' \
  -d '{"csv":"Name,Phone,Email,Joined\nRAHIM UDDIN,01700-000101,rahim@gmial.com,25/12/2025\nRahim Uddin,+880 1700 000101,rahim@gmail.com,03/04/2026","country":"BD","date_order":"ASK"}'
```

## Workflows (5)

| File | Workflow | What it does |
|---|---|---|
| `workflows/sub1-read.json` | CS-CL · List cleaner · 1 Read the CSV (code) + name the columns (AI) | Code finds the separator, reads quoted cells, notices a missing header and keeps extra cells in their own column. Clear columns are named by code. Only when one stays unclear does the free LLM get the headers and shapes such as Aaa 9999, never the real values. Code then checks that an email column holds addresses, a phone column numbers and a date column dates. |
| `workflows/sub2-clean.json` | CS-CL · List cleaner · 2 Clean the cells + score duplicates (code only) | Code only. Safe changes are made and logged with the old value: spaces, capital letters, Bangla digits, phone numbers in international format, dates with one possible reading. Unclear values stay as they are and become a suggestion or a check. Then every pair of rows gets a score with reasons, including names that sound the same in Bangla and English. |
| `workflows/sub3-duplicates.json` | CS-CL · List cleaner · 3 Opinion on borderline duplicates (AI, never merges) | Up to ten pairs with a middle score go to the free LLM with the two names, company, city and masked contact details. It answers same, different or unsure with a short reason. Code removes a reason that contradicts the comparison. The score does not change and nothing is merged. Without a borderline pair the AI is not called. |
| `workflows/main.json` | CASE · AI Customer List Cleaner (public demo · main) | Serves the custom web UI (GET) and its JSON API (POST), and is also called by the form entry workflow. It checks the size of the list, reads the country for numbers without a code and the date order, applies an hourly and daily rate limit, and turns a failed step into a clear message. A list that is too long is refused, never cut silently. |
| `workflows/form-entry.json` | CS-CL · List cleaner · Form entry (public n8n form) | A small public n8n form workflow that sends the list to the main workflow and shows the result page. It is separate because n8n does not allow a Form Trigger and Respond to Webhook nodes in one workflow. |

## What code decides (not the AI)

| Step | Rule in code |
|---|---|
| File | Separator, quoted cells, line breaks in a cell, missing header, rows with too many or too few cells; an open quotation mark stops the run with the row number |
| Columns | Named from header and content; the AI is asked only when one stays unclear and sees shapes, not values; its answer must fit the content |
| Phone numbers | Country code, leading 0, 00 instead of +, Bangla digits, extension; valid length and prefix for 11 countries, otherwise only the general length |
| Dates | One possible reading becomes YYYY-MM-DD; two readings, two-digit years and spreadsheet day numbers are suggestions; impossible dates are reported |
| Emails | Small letters and format check; mistyped domains such as gmial.com are suggestions; the mailbox itself is not tested |
| Names | Names in capitals or small letters are changed; Bangla joiner characters stay |
| Change log | Row, column, old value, new value and rule for each changed cell; a test compares every cell with the log |
| Duplicate score | Same email 50, phone 45, name 30, sounds alike 22, company 8, date 8, city 5; different names -35, different email or phone -8 |
| Bands | 75 and more: likely. 35 to 74: borderline. Same phone or email with a different name: listed as shared contact |
| Merge | Only by the user; empty cells are filled, different values go to an extra column, contradicting decisions block the group |
| Export | Every cell quoted; a cell that could start a formula gets a leading apostrophe; international phone numbers stay unchanged |

The contacts in the samples and tests are **fictional**.

### Tests

`WF_DIR=workflows node --test tests/engine.test.mjs` runs the real code nodes from the workflow files with fake AI answers. It needs no n8n and no key. `tests/labelled.csv` is a hand-written list of 60 contacts with 20 true duplicate pairs, including names that are easy to confuse. Result: 9 likely pairs, all correct; 7 borderline pairs, 6 correct; 5 true pairs not found. The list is small and was also used during development, so measure again with your own data.

### Workflow diagrams (rendered from the workflow JSON)

**Main workflow, diagram rendered from the workflow JSON: web UI and JSON API entry points, rate limit and three sub-workflow calls**

![Main workflow, diagram rendered from the workflow JSON: web UI and JSON API entry points, rate limit and three sub-workflow calls](screenshots/wf-main.webp)

**Sub-workflow 1, diagram rendered from the workflow JSON: code reads the CSV, AI names only unclear columns**

![Sub-workflow 1, diagram rendered from the workflow JSON: code reads the CSV, AI names only unclear columns](screenshots/wf-sub1-read.webp)

**Sub-workflow 2, diagram rendered from the workflow JSON: code cleans the cells and scores duplicate pairs**

![Sub-workflow 2, diagram rendered from the workflow JSON: code cleans the cells and scores duplicate pairs](screenshots/wf-sub2-clean.webp)

**Sub-workflow 3, diagram rendered from the workflow JSON: AI opinion on borderline pairs with masked details**

![Sub-workflow 3, diagram rendered from the workflow JSON: AI opinion on borderline pairs with masked details](screenshots/wf-sub3-duplicates.webp)

**Form entry workflow, diagram rendered from the workflow JSON: public n8n form that calls the main pipeline**

![Form entry workflow, diagram rendered from the workflow JSON: public n8n form that calls the main pipeline](screenshots/wf-form.webp)

### More screenshots

**Possible duplicates with a score, the reasons and an AI opinion for the borderline pair**

![Possible duplicates with a score, the reasons and an AI opinion for the borderline pair](screenshots/ui-duplicates.webp)

**Suggestions and checks: unclear dates, a mistyped Gmail address and a number that lost its digits in a spreadsheet**

![Suggestions and checks: unclear dates, a mistyped Gmail address and a number that lost its digits in a spreadsheet](screenshots/ui-suggestions.webp)

**The same person in Bangla and English spelling, matched by sound and contact details**

![The same person in Bangla and English spelling, matched by sound and contact details](screenshots/ui-bangla.webp)

**Clean list with coloured cells for changes, open suggestions and checks**

![Clean list with coloured cells for changes, open suggestions and checks](screenshots/ui-clean.webp)

**Change log with the old value, the new value and the rule for every cell**

![Change log with the old value, the new value and the rule for every cell](screenshots/ui-log.webp)

**After the user accepted suggestions and merged three pairs in the event sample**

![After the user accepted suggestions and merged three pairs in the event sample](screenshots/ui-merged.webp)

**Custom web UI served by the n8n workflow itself, with samples, file input and settings**

![Custom web UI served by the n8n workflow itself, with samples, file input and settings](screenshots/ui-input.webp)

## Try the demo

1. Open the list cleaner and pick a sample: a messy CRM export, a list with Bangla and English names, or event sign-ups with unclear dates. You can also paste or open your own CSV with made-up contacts.
2. Choose the country of phone numbers without a code and what a date such as 03/04/2026 means, then press Clean the list. In my test runs this took one to two seconds.
3. Look at the columns first. If one was read wrongly, change it and press Clean again with these columns.
4. Go through the possible duplicates and the suggestions. Merge or keep both, accept a suggestion or leave it.
5. Download the clean CSV and the change log. Different values of merged rows stay in an extra column, and rows with an open point are marked.

## What it changes

- Phone numbers and dates end up in one format that a CRM can import
- Every changed cell can be traced back to its old value
- Unclear dates and mistyped addresses are asked, not guessed
- Duplicates come with a score and reasons, and a person approves each merge
- In production: read from your CRM or sheet on a schedule, send the open points to a person, and write back only what was approved

## Run it on your own n8n

1. Create two credentials in n8n: **Groq** (free key from console.groq.com) and **OpenRouter** (free key from openrouter.ai). Only free models are used: Groq `openai/gpt-oss-120b` and `openai/gpt-oss-20b`, with OpenRouter `:free` NVIDIA Nemotron as the automatic fallback.
2. Import the JSON files from `workflows/` in this order:
   - `workflows/sub1-read.json` — CS-CL · List cleaner · 1 Read the CSV (code) + name the columns (AI)
   - `workflows/sub2-clean.json` — CS-CL · List cleaner · 2 Clean the cells + score duplicates (code only)
   - `workflows/sub3-duplicates.json` — CS-CL · List cleaner · 3 Opinion on borderline duplicates (AI, never merges)
   - `workflows/main.json` — CASE · AI Customer List Cleaner (public demo · main)
   - `workflows/form-entry.json` — CS-CL · List cleaner · Form entry (public n8n form)
3. Open every HTTP Request node and select your Groq or OpenRouter credential (the files contain placeholders, never keys).
4. In the main workflow point each *Execute Workflow* node to the imported sub-workflow, and in the form entry point it to the main workflow (n8n gives imported workflows new ids).
5. In the *Serve the web UI* node change the `API` constant inside the HTML to your own `/webhook/customer-list-cleaner-api` address (or regenerate from `generator/`).
6. Publish the sub-workflows, then the main workflow and the form entry, and open `https://YOUR-N8N/webhook/customer-list-cleaner`.

Countries, scores and name rules are in the two code steps of `sw2()` in `generator/projects_p.py`. Rebuild with `SZ_OUT=out python3 projects_p.py`.

### Before you use it for a real customer list

- Contact lists are personal data. Run it on your own server, keep execution data off as in these files, and check the data policy of the AI provider. Cleaning and scoring also work without any AI.
- Read from your CRM or sheet, keep the original export, and write back only approved changes.
- Open the CSV in a spreadsheet through the import dialog and set the phone column to text, otherwise the program can drop the plus sign.

Every public entry point has an hourly and daily rate limit and validates its input. The workflows store no execution data, not even for failed runs.

## FAQ

**Does the AI change my data?**  
No. All changes are made by rules in code and written to a log. The AI only names unclear columns and gives an opinion on borderline duplicate pairs.

**What does the AI get to see?**  
Column headers and shapes of values, such as Aaa 999. For borderline duplicates it also gets the two names, company and city with a masked email and phone number. The list itself passes through my server, so please use made-up contacts in this public demo.

**Are duplicates merged automatically?**  
No. Every pair waits for your decision. When you merge, empty cells are filled from the other row and different values are kept in an extra column.

**Does it check if an email address or phone number really exists?**  
No. It checks the format and points out likely typing mistakes. Whether a mailbox or a number is in use needs a separate verification service.

**How good is the duplicate detection?**  
On my own labelled test list with 60 contacts and 20 true pairs, all 9 pairs marked as likely were correct, 6 of 7 borderline pairs were correct, and 5 true pairs were not found. This is a small list that I wrote myself, so test it with your own data.

**What happens when the free AI models are busy?**  
The workflow tries a second and a third free model. If all fail, the result comes from code alone and is labelled as a rule-based fallback. Cleaning and scoring do not need the AI.

## Built by

Saizul Amin — AI agent and automation developer, Dhaka, Bangladesh. Want this connected to your real systems? https://saizul.com/ai-automation-services/ · https://saizul.com/contact/

More live demos: https://saizul.com/ai-automation-projects/

License: MIT
