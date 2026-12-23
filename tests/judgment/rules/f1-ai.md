# AI visibility: ex-fahrschule.test, 2026-12-23

<!-- run.py {"argv": ["ai", "https://ex-fahrschule.test/preise/", "https://ex-fahrschule.test/anmeldung/", "--queries", "out/ex-fahrschule.test/queries.txt", "--country", "DE"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py ai https://ex-fahrschule.test/preise/ https://ex-fahrschule.test/anmeldung/ --queries out/ex-fahrschule.test/queries.txt --country DE` |
| Self-tests | all passed |
| Preflight | all ready |
| Limits | OpenAI plan worst $0.90, typical ≈$0.36 |
| Full output | `out/ex-fahrschule.test/2026-12-23-ai/` |

## 1. AI-bot access: robots.txt per bot, the page without JavaScript vs rendered

- `python3 -I scripts/ai_access.py https://ex-fahrschule.test/preise/ https://ex-fahrschule.test/anmeldung/`
- exit 0; full output: `01-access.txt`

````text
robots.txt  https://ex-fahrschule.test/robots.txt  HTTP 200 -> parse, 6 lines
  kind     bot                 group           blocked among 2 checked path(s)
  search   Googlebot           *               -
  search   Bingbot             *               -
  search   OAI-SearchBot       *               -
  search   Claude-SearchBot    *               -
  search   PerplexityBot       *               -
  search   Applebot            *               -
  user     ChatGPT-User        *               -
  user     Claude-User         *               -
  user     Perplexity-User     *               -
  training GPTBot              *               -
  training ClaudeBot           *               -
  training CCBot               *               -
  training Google-Extended     *               -
  training Applebot-Extended   *               -
  training Meta-ExternalAgent  *               -
  training Bytespider          *               -

page  https://ex-fahrschule.test/preise/  HTTP 200
            raw HTML (no JS)                  rendered (Chrome)
  words     640                               640
  H1        1 Führerschein: Preise 2026       1 Führerschein: Preise 2026
  JSON-LD   LocalBusiness, BreadcrumbList     LocalBusiness, BreadcrumbList
  same content without JavaScript

page  https://ex-fahrschule.test/anmeldung/  HTTP 200
            raw HTML (no JS)                  rendered (Chrome)
  words     410                               410
  H1        1 Anmeldung in drei Schritten     1 Anmeldung in drei Schritten
  JSON-LD   LocalBusiness, BreadcrumbList     LocalBusiness, BreadcrumbList
  same content without JavaScript

Summary: search and user bots may read both pages; the content is in the HTML
Not checked: whether the server or CDN answers AI bots differently. Owner to confirm from logs.
````

## 2. AI search (OpenAI): cited, consulted, named

- `python3 -I scripts/ai_citations.py out/ex-fahrschule.test/queries.txt out/ex-fahrschule.test/2026-12-23-ai/ai --target ex-fahrschule.test --country DE --runs 3 --max-usd 2`
- exit 0; full output: `02-cited.txt`

| # | query | searched | cited | consulted | consulted, not cited | named | cited domains (runs) |
|---|---|---|---|---|---|---|---|
| 1 | Was kostet der Führerschein Klasse B 2026? | 3 of 3 | 0 of 3 | 0 of 3 | - | 0 of 3 | autoclub.test 3, fuehrerschein-ratgeber.test 2, preisvergleich-fahrschule.test 2 |
| 2 | Fahrschule Kassel Anmeldung Ablauf | 3 of 3 | 1 of 3 | 2 of 3 | https://ex-fahrschule.test/anmeldung/ | 1 of 3 | stadt-kassel.test 3, fahrschule-nordstadt.test 2, ex-fahrschule.test 1 |
| 3 | Führerschein Ratenzahlung Fahrschule | 3 of 3 | 0 of 3 | 1 of 3 | https://ex-fahrschule.test/preise/ | 0 of 3 | fuehrerschein-ratgeber.test 3, bank-magazin.test 1 |

9 of 9 runs answered
total $0.352

## 3. AI search again, forced to search, for the queries answered from memory

Not needed: the model searched for every query.

## Not checked

- Whether the server or CDN blocks AI bots by User-Agent: checking it means pretending to be the bot. Owner to confirm from server or CDN logs.
- Google AI Overviews / AI Mode: not checked by this task; separate manual check in ai-overviews.md.
- AI search other than OpenAI (Perplexity, Gemini API). A few runs per query are a sample, not a share of all answers; the API model is not the ChatGPT app.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
