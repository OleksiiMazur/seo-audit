# AI visibility: haveimpact.online, 2026-12-04

<!-- run.py {"argv": ["ai", "https://haveimpact.online/", "https://haveimpact.online/ueber-mich/", "--queries", "out/haveimpact/ai-queries.txt", "--name", "haveImpact", "--country", "DE", "--max-usd", "1"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py ai https://haveimpact.online/ https://haveimpact.online/ueber-mich/ --queries out/haveimpact/ai-queries.txt --name haveImpact --country DE --max-usd 1` |
| Self-tests | all passed |
| Full output | `out/haveimpact.online/2026-12-04-ai-3/` |

## 1. AI-bot access: robots.txt per bot, the page without JavaScript vs rendered

- `python3 -I scripts/ai_access.py https://haveimpact.online/ https://haveimpact.online/ueber-mich/`
- exit 0; full output: `01-access.txt`

````text
robots.txt  https://haveimpact.online/robots.txt  HTTP 200 -> parse, 30 lines
  kind     bot                 group           blocked among 2 checked path(s)
  search   Googlebot           *               -
  search   Bingbot             *               -
  search   OAI-SearchBot       OAI-SearchBot   -
  search   Claude-SearchBot    *               -
  search   PerplexityBot       PerplexityBot   -
  search   Applebot            *               -
  user     ChatGPT-User        *               -
  user     Claude-User         *               -
  user     Perplexity-User     *               -
  training GPTBot              GPTBot          -
  training ClaudeBot           ClaudeBot       -
  training CCBot               *               -
  training Google-Extended     Google-Extended -
  training Applebot-Extended   *               -
  training Meta-ExternalAgent  *               -
  training Bytespider          *               -

page  https://haveimpact.online/  HTTP 200
            raw HTML (no JS)                  rendered (Chrome)
  words     1114                              1114
  H1        1 Ich kümmere mich um Ihre We…    1 Ich kümmere mich um Ihre We…
  JSON-LD   Answer, Country, FAQPage, Offer…  Answer, Country, FAQPage, Offer, Person…
  same content without JavaScript

page  https://haveimpact.online/ueber-mich/  HTTP 200
            raw HTML (no JS)                  rendered (Chrome)
  words     669                               669
  H1        1 Oleksii Mazur, WordPress-En…    1 Oleksii Mazur, WordPress-En…
  JSON-LD   Person, ProfilePage               Person, ProfilePage
  same content without JavaScript

Summary: search and user bots may read every checked page; the content is in the HTML
Not checked: whether the server or CDN answers AI bots differently. Owner to confirm from logs.
````

## 2. AI search (OpenAI): cited, consulted, named

- `python3 -I scripts/ai_citations.py out/haveimpact/ai-queries.txt out/haveimpact.online/2026-12-04-ai-3/ai --target haveimpact.online --country DE --max-usd 1 --name haveImpact`
- exit 0; full output: `02-cited.txt`

| # | query | searched | cited | consulted, not cited | named | cited domains |
|---|---|---|---|---|---|---|
| 1 | WordPress Website schneller machen lassen Neustadt an der Weinstraße | yes | no | - | no | webdesign-scheidt.de sonnkoenig.de web-design-media.de werbeagentur-landau.com |
| 2 | Webdesigner für kleine Unternehmen in Neustadt an der Weinstraße | yes | no | - | no | pfalz-development.de webdesign-weinstrasse.de meshor.eu web-design-media.de heisinger-webdesign.com |
| 3 | Was kostet WordPress Wartung pro Monat für eine kleine Firma? | yes | no | - | no | die-mainagentur.de wp-wartung24.de webaion.de |
| 4 | Website erstellen lassen Pfalz Preis | yes | no | - | no | gefunden-vor-ort.de brodesigns.de |
| 5 | haveimpact.online Erfahrungen | yes | yes | https://haveimpact.online/impressum/ | yes | haveimpact.online gridinsoft.com |

total $0.195; 5 rows -> <out>/ai/results.csv

## 3. AI search again, forced to search, for the queries answered from memory

Not needed: the model searched for every query.

## Not checked

- Whether the server or CDN blocks AI bots by User-Agent: checking it means pretending to be the bot. Owner to confirm from server or CDN logs.
- AI search other than OpenAI (Perplexity, Gemini, Google AI Overviews). One run per query; the API model is not the ChatGPT app.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->
