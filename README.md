# seo-audit

**A Claude Code skill that audits any site from the outside, both technical SEO and AI-search visibility, and reports only what it can prove: every number comes from a script that first passed a self-test on a sample with a known answer.**

Built from audits of real sites. It is the workflow I use, written down so an agent can run it: the agent decides what to check next, and the scripts do the counting.

## How it works

```
 self-tests ──► scope ──► measure ──────────────────────────────► report
 (all pass,     (pages,   speed (real users) · crawl · templates    findings with number, source,
  or the step    queries,  links · Search Console · AI-bot access    how to reproduce, what only
  is dropped)    access)   AI citations                              the owner can confirm
                           one polite request at a time
                                       │
                                       └──► re-check before sending
```

The skill ([`.claude/skills/seo-audit/SKILL.md`](.claude/skills/seo-audit/SKILL.md)) holds five principles and the order of steps:

1. **A script runs on a real site only after its self-test passes.** Most wrong numbers in audits come from a parser nobody checked.
2. **Real users over the lab, the median over one run.** One lab run can show a 13 s LCP that the next two runs do not repeat.
3. **"Visible from outside: X", not "your site is broken: X".** An outside audit cannot see the owner's analytics or constraints.
4. **Be a polite visitor.** One request at a time, 1 s apart, honest User-Agent, never pretend to be Googlebot.
5. **Re-check before sending.** A finding fixed last week destroys the whole report.

## Scripts

Python 3.10+, standard library only (except `gsc.py`, see `requirements.txt`). Each one has `--selftest`.

| Script | Answers | Self-test |
|---|---|---|
| `psi.py` | How fast is it for real users (CrUX p75 LCP, INP, CLS, TTFB)? Lab numbers as the median of N independent runs; heaviest files | 10 |
| `page.py` | What delays rendering (blocking scripts, CSS), SEO tags, headings, words, all JSON-LD types | 14 |
| `crawl.py` | Sitemap or URL list → one row per page, plus issues: non-200, redirects, noindex, canonical elsewhere, duplicate titles, H1 count, articles without `dateModified`, broken JSON-LD | 8 |
| `template_compare.py` | How much text do pages of one template share (thin, templated content)? | 4 |
| `links.py` | Links by destination pattern from a Screaming Frog export; re-check a random sample live to see what changed | 5 |
| `gsc.py` | Search Console: performance, striking-distance queries (position 4-20), cannibalization, index status | 10 |
| `ai_access.py` | May AI bots read the page (robots.txt per bot: search, user-triggered, training)? Is the text, H1 and JSON-LD in the HTML, or only after JavaScript (raw HTML vs headless Chrome)? | 21 |
| `ai_citations.py` | Does AI search cite the site, only read it, or name it? Spending cap per run | 8 |
| `trace_window.py` | Which script hosts kept the main thread busy during a slow click (from a DevTools trace) | 3 |
| `check_secrets.py` | Pre-commit guard: blocks keys and private words before they reach git history | 12 |

```bash
python3 -I scripts/selftest_all.py          # run every self-test (≈ 1 s, no network)
```

## Quick start

```bash
git clone https://github.com/OleksiiMazur/seo-audit && cd seo-audit
git config core.hooksPath hooks             # turn on the secret guard
python3 -I scripts/selftest_all.py
python3 -I scripts/crawl.py --sitemap https://example.com/sitemap.xml out/crawl.csv
python3 -I scripts/psi.py https://example.com/ -r 3
```

With Claude Code, open the folder and ask: *"Audit example.com"*. The skill runs the steps, skips the ones you have no access for, and lists them under "Not checked".

## Keys

Keys never live in the repo. Each script reads an environment variable or a file in the key folder `$SEO_AUDIT_KEYS` (default `~/.config/seo-audit/`, `chmod 600`):

| Key | Env variable | File | Used by |
|---|---|---|---|
| PageSpeed Insights API key | `PSI_API_KEY` | `psi-key` | `psi.py` |
| Search Console service account (read-only, "Restricted") | `GSC_SA_JSON` (path) | `gsc-sa.json` | `gsc.py` |
| OpenAI API key | `OPENAI_API_KEY` | `openai-key` | `ai_citations.py` |

The pre-commit hook (`hooks/pre-commit` → `check_secrets.py --staged`) refuses a commit that contains a known key format, the exact value of any file in the key folder, or a word from `<key folder>/denylist` (client names, personal e-mails). The denylist stays outside the repo too. Before publishing: `check_secrets.py --history`.

## Example

[`examples/haveimpact-online-2026-12-04.md`](examples/haveimpact-online-2026-12-04.md): a full run on my own small site, including what was dropped and what was not checked.

## Limits

- Outside-in only: no analytics, server logs or CMS access.
- Whether a server or CDN blocks AI bots by User-Agent is not checked: that would mean pretending to be the bot. `ai_access.py` checks robots.txt and the HTML; the logs answer the rest.
- AI-search results are a sample (one run per query, API model, not the ChatGPT app). Perplexity, Gemini and Google AI Overviews need a logged-in browser and are not automated here.
- No Ahrefs/Semrush: backlink and keyword-volume data need paid API access.

## License

MIT
