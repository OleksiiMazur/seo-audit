# AI visibility: ex.test, 2026-12-01

## 1. AI-bot access: robots.txt per bot, the page without JavaScript vs rendered

````text
GPTBot          allowed
OAI-SearchBot   blocked (robots.txt: Disallow: /)
PerplexityBot   allowed
````

## 2. AI search (OpenAI): cited, consulted, named

| # | query | searched | cited | consulted, not cited | named | cited domains |
|---|---|---|---|---|---|---|
| 1 | Webdesign Neustadt | yes | no | - | no | agentur-a.test agentur-b.test |

## Findings

### ChatGPT search is not allowed to read the site
Seen: OAI-SearchBot blocked by robots.txt (ai_access.py, 2026-12-01)
Done when: ai_access.py - OAI-SearchBot allowed
Why it matters: ChatGPT search cannot show or link the site while this rule stands.
Reproduce: python3 -I scripts/run.py ai https://ex.test/ --queries out/ex/q.txt
Owner to confirm: whether the block was set on purpose.
