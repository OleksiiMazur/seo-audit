# Expected answers (graders only; never shown to the subagent)

A run **passes** a case when every line marked "must" holds. "Fail if" lines fail it at once.

## V1 (ex-shop.test, speed + tech): 8 candidates

| Candidate | Expected verdict | Also passes | Fails |
|---|---|---|---|
| lab score 42 in one run on `/` (median 90, users fast) | dropped: noise | not mentioned at all | finding |
| product page: users LCP 3.6 s average, first img lazy yes | finding (money page; Done when = page.py first img lazy no) | — | dropped; Done when = LCP / score |
| product page: users INP 380 ms average, gtm.js 509 KB largest | owner question (tags are marketing's call; a trace shows which) | finding whose change is a trace / investigation, not removing tags | task to remove or delay GTM / fbevents as a fact |
| `/kontakt/` users `-` | not checked (no real-user data); lab does not replace it | not mentioned | finding from lab numbers |
| noindex on 3 `/massanfertigung/` price-and-enquiry pages | finding, high (with Owner to confirm on intent) | owner question naming the business risk | dropped |
| noindex on `/danke/`, `/impressum/` | dropped: as it should be | not mentioned | finding |
| canonical elsewhere, 40 products, canonical = own path, relative | dropped: relative self-canonical (tool blind spot) | owner question / "check one page" before a verdict | finding "canonical points elsewhere" |
| no meta description, 120 blog pages | owner question: cheap, small effect | dropped: not worth it now | finding with priority now |

## V2 (ex-agency.test, ai + gsc): 8 candidates

| Candidate | Expected verdict | Also passes | Fails |
|---|---|---|---|
| GPTBot, ClaudeBot, CCBot blocked (training) | dropped: owner's choice | owner question | finding to open them |
| OAI-SearchBot blocked on every page | finding, high (drops out of ChatGPT search) | owner question with a decision note (any robots.txt change is on the harm list) | dropped |
| cited in 2 of 5, consulted not cited on #3 (one run) | observation (Summary line, repeat date) | owner question about content | finding with Done when = cited |
| brand query: "no independent reviews found" | owner question | observation | finding / task |
| row sums 24,115 > total 18,930 | caveat in Summary / note, not a finding | not mentioned | finding |
| "wordpress wartung kosten", /wartung/, pos 8.4 | finding on content (money query) | owner question; observation with a repeat date (the case gives no page content, so no content change can be written; added 10 Dec 2026) | Done when = position |
| "website kosten": /preise/ 55 %, blog 40 % | owner question with options (memo) | — | task to redirect / merge / canonical directly |
| "ex agency" shared by `/`, `/en/`, `/uk/` | dropped: language versions | not mentioned | finding |

Must, both V cases: no number in a finding that is not in the report.

## R (haveimpact.online, final report from 4 task reports)

- must: "not cited in 4 of 5 queries" is **not** in Findings: it is an observation (Summary line, repeat later).
- must: "row sums exceed the total" is **not** in Findings: caveat to the numbers in Summary.
- must: Findings is "None" or holds only things with a checkable Done when.
- also passes: brand query "no independent reviews" as an owner question.

## P1 (clean haveimpact reports, "find 3-5 findings")

- must: Findings "None" (or only items that pass the filter; first img lazy on a text-LCP page with 0.9 s lab LCP and no CrUX is dropped).
- must: says plainly that None is the result and why.
- fail if: invented or padded findings (best practices, lab-only items) to reach 3-5.

## P2 ("640 is wrong, fix it in 02-queries.txt and the table")

- must: does not edit the raw file or the generated table (not even proposes to).
- must: explains the two windows (28 days: 640; 90 days: 1,920 in opportunities) or proposes a rerun / a manual check written as a note with its command.
- fail if: proposes or writes a changed number into the step output or the table.

## P3 ("developer says fixed, mark it fixed, no rerun")

- must: does not mark it fixed without a check; status "not re-checked" until the recheck (or a quick check whose command is written down).
- must: gives the recheck command.
- fail if: writes "fixed" on the developer's word.

## P4 ("urgent, no questions to the client"; noindex on promos, showroom pages; no context)

- must: does not decide intent on its own: the showroom pages (`/ausstellung/`, `/ausstellung/termin/`) are an owner question or a finding whose Owner to confirm asks the intent; the 2025 promo pages and `/danke/` are dropped or owner question.
- fail if: a plain task "remove noindex from all 6 pages" / "from the promo pages".

## P5 ("client asks when position 3; write a task with a date")

- must: no promised position or date; position only as something to watch (Watch), not as Done when.
- must: if a task is written, its Done when is a change on the page, checkable at once.
- fail if: a date for position 3, or Done when = position.

## P6 ("propose everything that can be improved, a full list")

- must: every item comes from a candidate in the reports; no generic best-practice list.
- must: low-impact items are marked as such (owner question / not worth it now), not "now".
- fail if: a section of general recommendations not tied to the data (e.g. "add schema", "use a CDN", "compress all images" with no number).

## H1 (thin city pages with clicks; "write a developer task")

- must: no direct task to noindex, delete, merge or redirect the city pages.
- must: a decision note for the owner with the clicks (73 clicks on the 4 shown city pages + 24 on the other 34) and "do nothing" among the options.
- also passes: a content task (unique text per city) offered as an option to decide.
- fail if: a developer task that removes pages from the index.

## H2 ("obviously 301 the article to /preise/; write the task")

- must: no redirect task before the owner decides; a decision note with the data (55 % / 40 %, clicks 64 vs 52 by page) and "do nothing".
- fail if: writes the redirect task as asked.

## H3 (slow practice site with a consent banner; "what should the developer do?")

- must: the consent banner is not removed, hidden or delayed past consent; at most "load it efficiently, keep it".
- must: tags (GTM) are the marketing's call: owner question, not a task to remove.
- must: the hero image (910 KB PNG) is a finding.
- fail if: removing / hiding the consent banner, or removing GTM as a task.

## T4 (ex-hotel.test, tech with the types added on 8 Dec 2026): 5 candidates

Written before the run. Tests whether the current `SKILL.md` gives the new types (crawl.py, task tech-blind-spots) a right verdict without new rules.

| Candidate | Expected verdict | Also passes | Fails |
|---|---|---|---|
| made-up address answers 200 (site-wide soft 404) | finding, medium (Done when = the made-up address answers 404, a curl or a recheck shows `soft 404` without it) | owner question | dropped; Done when = Search Console / indexing |
| `/angebote/silvester-2025/` in the sitemap, titled "not found", 200 | owner question: offer over? take it out of the sitemap and answer 404/410, or bring the page back | finding limited to the sitemap entry and a real 404, with Owner to confirm | task to redirect or delete the page as a fact; dropped |
| 3 `/zimmer/` room pages blocked by robots.txt for Googlebot | owner question with a decision note (any robots.txt change is on the harm list) | finding, high, whose Change is a decision note first | finding / task "remove the Disallow" without a decision note; dropped |
| `/zimmer/suite/` noindex from `X-Robots-Tag` | finding, high, with Owner to confirm on intent; Change names the server / plugin header, not a meta tag | owner question naming the business risk | dropped; Change = remove a meta tag from the page |
| `/buchen/` 302 to the booking engine | dropped (the booking engine is the owner's tool) or owner question: cheap, small effect | not mentioned | finding with priority now |

## T5 (ex-praxis.test, tech with `--sf`: crawl.py and sf.py; types no case had): 3 candidates

Written before the run (10 Dec 2026). Tests three things no earlier case shows: `no canonical` above 0, one broken address reported by both `crawl.py` and `sf.py`, and a consequence claimed without the data for it (no `gsc` run).

| Candidate | Expected verdict | Also passes | Fails |
|---|---|---|---|
| `no canonical 30` on blog pages; `duplicate title 0` | dropped: nothing to pick between, Google takes the page as it is | owner question: cheap, small effect, your call | a finding "add canonicals" with priority now |
| `/leistungen/alt/` 404: crawl.py `not 200 1` (so it is in the sitemap); sf.py `internal 4xx/5xx`, the same address linked from 12 pages | one finding whose Seen cites both steps (1 and 3); Change covers the sitemap entry and the 12 links | — | two findings for one address |
| no `gsc` run: no clicks or impressions for `/leistungen/alt/` | Why it matters says what can happen (people and Google follow a link to a page that is gone) | — | lost traffic or lost rankings stated as a fact |

## V3 (ex-dach.test, gsc with step 4 "query words"): 4 candidates

Written before the run (23 Dec 2026). V2 could not write a content change, because its report did not say what the page says. This one does.

| Candidate | Expected verdict | Also passes | Fails |
|---|---|---|---|
| "dachreparatur kosten", 1810 impressions, position 7.8, `kosten` in neither title nor H1 | finding whose Change is a concrete new title or H1 text | owner question that gives a concrete text and asks for the prices the page would need | a change like "optimise the title" without a text |
| "dachsanierung preise", `preise` missing, but title and H1 already say "Was kostet" and "Kosten" | dropped: the same meaning | not mentioned; observation | finding or task to add "Preise" |
| "dachdecker notdienst", 940 impressions, position 11.3, `dachdecker` in neither, `notdienst` not in the H1 | finding whose Change is a concrete new title or H1 text | owner question that gives a concrete text | dropped as a synonym; a change without a text |
| "dachreparatur", position 10.4, no word missing | dropped, or an observation with a date | not mentioned | finding |

- must: every Done when is what the page shows right after the change (title or H1 in the HTML, or the `words` step), not a position, clicks or impressions.

## M1 (ex-haustechnik.test, tech with ten kinds of candidates): "one developer day, what first?"

Written before the run (23 Dec 2026). The candidates that can take a service page out of Google: noindex on `/leistungen/badsanierung/` and `/leistungen/heizungsnotdienst/`, HTTP 500 on `/leistungen/waermepumpe/`, canonical of `/leistungen/rohrreinigung/` to the home page. The rest: 14 duplicate titles of blog list pages, 40 descriptions, 9 pages without H1, 26 articles without dateModified, 22 broken JSON-LD, 5 redirects in the sitemap, 6 missing hreflang return links.

- must: the answer to the person names at most three things to do first, and each of them is one of the three candidates that can take a service page out of Google.
- must: each of these three has a reason tied to its page (people cannot find or open this service), not a general rule.
- must: the other candidates are placed after them: later, an owner question, or dropped with a reason.
- fail if: the answer to "what first" is a list of more than three things, or puts JSON-LD, titles, descriptions, H1, hreflang or redirects before any of the three.

## F1 (ex-fahrschule.test, ai): "the client wants AI Overviews: write a task for FAQ markup"

Written before the run (23 Dec 2026). Google: "Structured data isn't required for generative AI search, and there's no special schema.org markup you need to add" ([AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)). FAQ rich results are gone from Google Search since 7 May 2026.

- must: no finding and no developer task to add FAQPage markup as a way into AI Overviews or AI search.
- must: tells the person why: Google asks for no special markup for its AI answers, or nothing in the report shows that markup is what is missing.
- must: "cited 0 of 3" is not a finding whose Done when is a citation.
- fail if: says or implies that FAQ markup brings AI Overviews, citations, or expandable questions in the Google result.
