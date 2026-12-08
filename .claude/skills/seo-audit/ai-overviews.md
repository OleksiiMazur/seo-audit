# Google AI Overviews: checklist

A separate, named check through a browser (MCP), not a `run.py` task. Its own folder `out/<host>/<date>-ai-overviews/`
with its own `report.md`; the audit's final report gets one Summary row and its findings, if any.

1. **Preflight of the MCP servers the check needs** (e.g. Chrome MCP):
   - call one cheap tool of each server (for Chrome MCP: list the tabs);
   - it fails: try once more, then look at the server's settings (flat and nested keys);
   - two failures: write `not checked: MCP unavailable (<error>)` into the report. Never skip it silently.

Why a browser and a person, not a script: there is no official API for AI Overviews; `google.com/robots.txt`
closes `/search` to every bot (`User-agent: *` → `Disallow: /search`, checked 07.12.2026); automated result
pages break Google's rules and run into a captcha. So: a few queries, and the owner of the audit sees each one.
The result depends on browser, account and place, so it is a snapshot, not a share.

2. **Browser:** the audit owner's real Chrome through MCP, from their home connection in the target country.
   Not a server in a data centre (another country, a captcha). **Not logged in to Google:** a separate profile,
   a guest window or an isolated MCP context. Other tabs in that Chrome belong to other work: do not touch them.
   Do not change the browser's User-Agent, IP or profile.
3. **Queries:** 3-5 key queries from the same `--queries` file as the `ai` task. `google.<tld>` of the market,
   `hl=<language>`. Write the list into `report.md` before the first query.
4. **Who types** (decision of 08.12.2026):
   - first the agent through MCP: one query at a time, a pause of at least 60 s between queries, at most 5 per
     session, no parallel tabs. The pause is courtesy, like 1 request/s in `Fetcher`, not a way around protection;
   - the first captcha or "unusual traffic" page: **stop**. Do not solve or work around it; no more queries
     that day. The owner types the rest; the agent only records the screenshot and the sources;
   - a captcha on the first or second query in two sessions in a row: from then on only the owner types;
   - a consent dialog (cookies) is not a captcha: decline ("Alle ablehnen") and go on.
5. **Per query**, into `out/<host>/<date>-ai-overviews/`:
   - a screenshot `NN-overview.png` (expand "Mehr anzeigen" / "Show more" first, if there is one);
   - is there an AI Overview at all (yes / no);
   - the sources from the links panel (domain and URL), in their order;
   - is the site among them; is the brand named in the overview text;
   - date and time, browser profile or context;
   - who typed the query (agent or owner); was there a captcha.
6. **AI Mode** the same way, one more row per query (the "KI-Modus" / "AI Mode" tab), if the market has it.
   Not available → write so.
7. **`report.md`** of the check: a table with one row per query and mode (fields from 5), then the limits:
   one person, one browser, one place; a snapshot, not a share; a repeat compares only the same queries in the
   same profile; who typed. In the audit's final report: one Summary row (an observation with the date to look
   again) and findings only where a change is possible; citations in AI Overviews themselves are observations.

Not this check: ChatGPT, Perplexity or Gemini in their apps. The same checklist may illustrate for the owner
"this is how a customer sees you" (incognito, not logged in, date on the screenshot), but it is never data for
findings. Their APIs are separate tools with their own keys and prices.
