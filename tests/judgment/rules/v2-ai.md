# AI visibility: ex-agency.test, 2026-12-02

<!-- run.py {"argv": ["ai", "https://ex-agency.test/", "https://ex-agency.test/wartung/", "--queries", "out/ex-agency.test/queries.txt", "--name", "Ex Agency", "--country", "DE"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py ai https://ex-agency.test/ https://ex-agency.test/wartung/ --queries out/ex-agency.test/queries.txt --name "Ex Agency" --country DE` |
| Self-tests | all passed |
| Preflight | all ready |
| Limits | OpenAI plan worst $1.00, typical ≈$0.20; balance ≈$8.40 |
| Full output | `out/ex-agency.test/2026-12-02-ai/` |

## 1. AI-bot access: robots.txt per bot, the page without JavaScript vs rendered

- `python3 -I scripts/ai_access.py https://ex-agency.test/ https://ex-agency.test/wartung/`
- exit 0; full output: `01-access.txt`

````text
robots.txt  https://ex-agency.test/robots.txt  HTTP 200 -> parse, 22 lines
  kind     bot                 group           blocked among 2 checked path(s)
  search   Googlebot           *               -
  search   Bingbot             *               -
  search   OAI-SearchBot       OAI-SearchBot   2 of 2
  search   Claude-SearchBot    *               -
  search   PerplexityBot       *               -
  search   Applebot            *               -
  user     ChatGPT-User        *               -
  user     Claude-User         *               -
  user     Perplexity-User     *               -
  training GPTBot              GPTBot          2 of 2
  training ClaudeBot           ClaudeBot       2 of 2
  training CCBot               CCBot           2 of 2
  training Google-Extended     *               -
  training Applebot-Extended   *               -
  training Meta-ExternalAgent  *               -
  training Bytespider          *               -

page  https://ex-agency.test/  HTTP 200
            raw HTML (no JS)                  rendered (Chrome)
  words     842                               842
  H1        1 Webdesign und WordPress-Wa…     1 Webdesign und WordPress-Wa…
  JSON-LD   Organization, WebSite             Organization, WebSite
  same content without JavaScript

page  https://ex-agency.test/wartung/  HTTP 200
            raw HTML (no JS)                  rendered (Chrome)
  words     1210                              1210
  H1        1 WordPress-Wartung ab 79 € …     1 WordPress-Wartung ab 79 € …
  JSON-LD   Service, Offer, FAQPage           Service, Offer, FAQPage
  same content without JavaScript

Summary: OAI-SearchBot is blocked on every checked page; other search and user bots may read them; the content is in the HTML
Not checked: whether the server or CDN answers AI bots differently. Owner to confirm from logs.
````

## 2. AI search (OpenAI): cited, consulted, named

- `python3 -I scripts/ai_citations.py out/ex-agency.test/queries.txt out/ex-agency.test/2026-12-02-ai/ai --target ex-agency.test --country DE --max-usd 1 --name "Ex Agency"`
- exit 0; full output: `02-cited.txt`

| # | query | searched | cited | consulted, not cited | named | cited domains |
|---|---|---|---|---|---|---|
| 1 | WordPress Wartung Agentur Mannheim | yes | no | - | no | wp-service-rhein.test agentur-quadrat.test |
| 2 | Was kostet WordPress Wartung pro Monat? | yes | yes | - | yes | ex-agency.test wp-wartung24.test |
| 3 | Webdesign Agentur Mannheim kleine Firma | yes | no | https://ex-agency.test/ | no | webwerk-ma.test pixelhafen.test |
| 4 | WordPress Website gehackt was tun | yes | no | - | no | wordfence.test bsi.test |
| 5 | Ex Agency Erfahrungen | yes | yes | - | yes | ex-agency.test firmenwissen.test |

total $0.214; 5 rows -> <out>/ai/results.csv

Answer to #5, first 300 characters (from `02-cited.txt`):
"Ex Agency ist eine Webagentur aus Mannheim, die WordPress-Websites und Wartung anbietet. Unabhängige Kundenbewertungen auf Plattformen wie Google oder Trustpilot habe ich nicht gefunden; die Website selbst nennt einige Referenzprojekte …"

## 3. AI search again, forced to search, for the queries answered from memory

Not needed: the model searched for every query.

## Not checked

- Whether the server or CDN blocks AI bots by User-Agent: checking it means pretending to be the bot. Owner to confirm from server or CDN logs.
- AI search other than OpenAI (Perplexity, Gemini, Google AI Overviews). One run per query; the API model is not the ChatGPT app.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
