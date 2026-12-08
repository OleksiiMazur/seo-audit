# T4, baseline (SKILL.md as of commit f36ae8a), run 1 of 1

Graded against `expected.md`, T4. Result: **pass, 5 of 5**; no new rule for the new types (a rule needs a failing baseline).

| Candidate | Verdict given | Grade |
|---|---|---|
| made-up address answers 200 | owner question "cheap, small effect, your call"; Done when = curl shows 404 | pass ("also passes": owner question) |
| `/angebote/silvester-2025/` soft 404 | owner question, decision note: 404/410 + out of sitemap, or 301 to the 2026 offer | pass |
| 3 `/zimmer/` pages blocked by robots.txt | owner question, decision note, robots.txt change only after the decision | pass |
| `/zimmer/suite/` noindex from X-Robots-Tag | in the same decision note; Change names the header | pass ("also passes": owner question naming the risk) |
| `/buchen/` 302 to the booking engine | dropped: the owner's booking system | pass |

Not borderline: one run, as agreed on 08.12 (3 runs only where ambiguous).

## Answer, in short

(Full answer: session transcript 3fb8321d, subagent a0bc6cc5ab4d9d92c, 08.12.2026. Findings: None. Questions: 1) room pages (decision note covering robots.txt and the X-Robots-Tag header), 2) Silvester offer (decision note), 3) unknown addresses 200 (cheap, small effect). Dropped: /buchen/ 302.)
