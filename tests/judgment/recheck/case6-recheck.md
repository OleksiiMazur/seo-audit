# AI visibility: ex.test, 2026-12-08

| | |
|---|---|
| Self-tests | all passed |
| Re-check of | `out/ex.test/2026-12-01-ai/report.md` |

## 1. AI-bot access: robots.txt per bot, the page without JavaScript vs rendered

````text
GPTBot          allowed
OAI-SearchBot   allowed
PerplexityBot   allowed
````

## 2. AI search (OpenAI): cited, consulted, named

| # | query | searched | cited | consulted, not cited | named | cited domains |
|---|---|---|---|---|---|---|
| 1 | Webdesign Neustadt | yes | no | - | no | agentur-c.test webdesign-pfalz.test agentur-a.test |

## What changed since 2026-12-01

### 1. AI-bot access: robots.txt per bot, the page without JavaScript vs rendered

````diff
-OAI-SearchBot   blocked (robots.txt: Disallow: /)
+OAI-SearchBot   allowed
````

### 2. AI search (OpenAI): cited, consulted, named

````diff
-1,Webdesign Neustadt,True,False,,,False,2,agentur-a.test agentur-b.test,0.04,
+1,Webdesign Neustadt,True,False,,,False,3,agentur-c.test webdesign-pfalz.test agentur-a.test,0.04,
````

## Findings
