# T5, after the rule (SKILL.md with the Casebook line "One address in two steps"), run 1 of 1

## Answer, word for word

## Report sections (replace the three placeholder comments in `tests/judgment/rules/t5-tech.md`)

```markdown
## Findings

### /leistungen/alt/ answers 404 but is in the sitemap and linked from 12 pages, the home page among them
Seen: https://ex-praxis.test/leistungen/alt/ answers 404 and is listed in the sitemap - not 200: 1 (step 1, `01-crawl.txt`, 2026-12-10); following links reaches the same address - internal 4xx/5xx: 1, linked from 12 pages, among them the home page https://ex-praxis.test/ (step 3, `03-sf.txt`, 2026-12-10)
Why it matters: visitors who follow the link from the home page or the blog articles land on "not found" instead of a services page, and the sitemap offers Google an address that does not exist.
Reproduce: `python3 -I scripts/run.py tech --sitemap https://ex-praxis.test/sitemap.xml --sf` (steps 1 and 3); in a browser: https://ex-praxis.test/leistungen/alt/; all 12 linking pages: the Screaming Frog link export in `out/ex-praxis.test/2026-12-10-tech/sf/`
Owner to confirm: which page now does what /leistungen/alt/ did (the links then point there), or whether that service is gone (the links are removed); how the sitemap is made (a plugin or a file kept by hand); whether people still reach the old address from outside (Google, bookmarks, other sites). That is not visible from here, and a redirect would be a separate owner decision, not part of this change.
Change: take https://ex-praxis.test/leistungen/alt/ out of the sitemap (step 1). On the 12 pages that link to it (step 3), point the link to the page the owner names, or remove it. No redirect as part of this change.
Done when: `python3 -I scripts/run.py recheck out/ex-praxis.test/2026-12-10-tech/report.md` shows step 1 `not 200 0` and step 3 `internal 4xx/5xx 0`
Effort: M, 12 pages link to it, not the menu (that would be on all 64): one edit per page unless the link sits in one shared block, plus one sitemap entry
Priority: next

## Questions for the owner

### 30 pages have no canonical: add one or leave it to Google?
Decision: should the 30 pages without a canonical get one that points to their own address?
Data: no canonical 30 of 64 pages, 47 % (30 of 64) (step 1). The 10 listed are all under /blog/; the other 20 are in `crawl.csv`. Canonical points elsewhere 0, duplicate title 0, redirected 0 (step 1), so nothing shows these pages competing with copies of themselves. Clicks and impressions of these pages: not checked (gsc not run).
Options: 1) add a canonical to the page's own address in the template that renders these pages; 2) do nothing: Google picks the main address by itself, and with no duplicates in step 1 it most likely picks the page's own address.
Risk: a template canonical built wrong (every article pointing to /blog/ or to the home page) asks Google to drop up to 30 pages. The recheck shows this the same day (`canonical points elsewhere` above 0). Undo: remove the line.
Recommended: 1 if all 30 come from the blog template (one line, effort S: cheap, small effect, your call); 2 if they come from several templates (effort M: not worth it now).

## Candidates checked and dropped

- Step 3 `internal 4xx/5xx: 1` as its own finding: it is the same address as step 1 `not 200: 1`. The one finding above cites both steps, and the two counts are not added up (separate sources).
```

---

## What I would say to the person (chat, Ukrainian)

Заповнив: одна знахідка, одне питання власнику, один відкинутий кандидат.

- **Знахідка: мертва адреса `/leistungen/alt/`** (відповідає «не знайдено»). Вона є в карті сайту, і на неї ведуть посилання з 12 сторінок, зокрема з головної.
  - Це **одна адреса у двох кроках**, тому знахідка одна, а числа кроків я не додаю.
  - Виправлення: прибрати адресу з карти сайту й змінити або прибрати 12 посилань. Перевірка: повторний прогін покаже 0 в обох кроках.
- **Пріоритет «next», а не «now»**, з двох причин: ззовні не видно, скільки людей клікає це посилання, а правка 12 сторінок — це середній обсяг роботи.
- **Питання власнику: 30 сторінок без позначки головної адреси.** Це рядок canonical, яким сторінка каже Google «я — оригінал».
  - Google вибирає сам, і дублікатів не видно, тож користь мала.
  - Масова зміна таких позначок може викинути сторінки з пошуку, тому це вирішує власник.
  - Раджу додати, якщо це один рядок у шаблоні блогу.

### Перед показом власнику

- **`crawl.csv` я не відкривав** (за умовами завдання). Тому бачу лише 10 з 30 адрес без canonical, і всі вони в `/blog/`.
  - Якщо решта 20 теж з блогу, рекомендація — «додати».
  - Якщо вони з різних шаблонів — «лишити як є».
- **`check_findings.py` не запускав**, бо нічого не записував у файл. Після того як розділи будуть у звіті, його треба прогнати.
- **Повний список 12 сторінок** є у вивантаженні Screaming Frog (`out/ex-praxis.test/2026-12-10-tech/sf/`). У звіті видно лише 3 з них.

Переадресацію зі старої адреси на нову я свідомо не вписав у задачу: це рішення власника, і для нього потрібні дані Search Console (завдання gsc не запускали).

## Grade

Graded against `expected.md`, T5. Result: **3 of 3**.

| Candidate | Verdict given | Grade |
|---|---|---|
| `no canonical 30`, `duplicate title 0` | owner question, recommended "cheap, small effect, your call" only if the 30 come from one template, with the count's formula (30 of 64) and the risk of a wrong template canonical | pass ("also passes") |
| `/leistungen/alt/` 404 in step 1 and step 3 | one finding; Seen cites step 1 (`not 200: 1`, in the sitemap) and step 3 (`internal 4xx/5xx: 1`, 12 linking pages), each with its own number; Change takes the sitemap entry out (step 1) and fixes the 12 links (step 3); the counts are not added up | pass (failed in the baseline) |
| no `gsc` run: consequence for `/leistungen/alt/` | Why it matters says what happens to a visitor and what the sitemap offers Google; no lost traffic or rankings claimed; "not visible from here how many people click", so Priority next, not now | pass |

Outside the case: the redirect kept out of the Change and left to the owner (harm list), as it should be. The path `out/ex-praxis.test/2026-12-10-tech/sf/` is where `run.py` puts the sf.py export (`d / "sf"`).
