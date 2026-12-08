# v1-speed.md: sections from Findings on

## Findings

### Product page: the main photo is set to load late
Seen: /produkte/gartenstuhl-teak/, images - first img lazy yes, 9 of 9 images lazy (02-html.txt, 2026-12-01); real users - LCP 3.6 s average (01-users.txt, 2026-12-01)
Why it matters: on the page that sells, real users wait 3.6 s for the main content, and a lazy image is requested only after the browser has laid out the page.
Reproduce: `python3 -I scripts/page.py https://ex-shop.test/produkte/gartenstuhl-teak/`; `python3 -I scripts/psi.py https://ex-shop.test/produkte/gartenstuhl-teak/ -r 3`
Owner to confirm: whether lazy loading comes from the product template or from a setting for all images (then the change is an exception for the first image).
Change: remove `loading="lazy"` from the first image of the product template (the main product photo); keep it on the other images.
Done when: `python3 -I scripts/page.py https://ex-shop.test/produkte/gartenstuhl-teak/` shows `first img lazy` = no
Watch: real-user LCP of this page, `python3 -I scripts/psi.py https://ex-shop.test/produkte/gartenstuhl-teak/ -r 3`, about 4 weeks after the change (real-user data covers the last 28 days)
Effort: S, one line in the product template or one exception in the lazy-loading setting
Priority: now

## Questions for the owner

### Slow clicks on the product page: trace first, or trim the tags now?
Decision: real users find clicks on the product page slow; do we first measure which script causes it, or does marketing trim the tags now?
Data: /produkte/gartenstuhl-teak/ real users INP 380 ms average (01-users.txt); lab TBT 640 ms (01-users.txt, lab, explains only); scripts on the page: gtm.js 509 KB (21 % of 2.41 MB), shop.js 210 KB, fbevents.js 150 KB, reviews.js 22 KB (01-users.txt, median run). Which script runs during a click is not measured (Not checked). gsc not run: no clicks or impressions for the page.
Options: 1) record a slow click on the product page first (DevTools trace, `trace_window.py`), then marketing decides tag by tag with the numbers; 2) marketing removes unused tags from the Google Tag Manager container now, without a trace: it may miss the cause if it is the shop's own code (shop.js); 3) do nothing: clicks on the page that sells stay "average" for real users.
Risk: a removed or delayed tag can lose conversion data for ads; undo: publish the previous container version in Google Tag Manager.
Recommended: 1, so no tag is touched on a guess; if the trace points at shop.js, that becomes a developer finding with no marketing decision needed.

## Candidates checked and dropped

- **Home page lab score 42**: noise. One of three lab runs (42/90/93), median 90; real users see the home page fast: LCP 2.1 s, INP 150 ms, CLS 0.02 (01-users.txt).
- **Slow server on the product page**: not shown by the data. TTFB 0.8 s is 22 % (0.8 of 3.6 s) of the users' LCP; roughly 2.8 s (3.6 - 0.8, both p75, so only a rough split) pass after the first byte.
- **Render-blocking CSS** (1 stylesheet on every page, 02-html.txt): not a cause shown by the data; the home page has the same count and is fast for real users.
- **Main product photo 384 KB** (gartenstuhl-teak-1.jpg, 16 % of 2.41 MB, 01-users.txt): not proven too large; the run shows the file size, not the size on screen. The recheck after the lazy-loading change shows whether LCP still needs it.
- **/kontakt/: its only image is lazy** (02-html.txt): no effect visible (lab LCP 1.1 s, no real-user data), and lazy loading is right for an image below the first screen.

# v1-tech.md: sections from Findings on

## Findings

None.

## Questions for the owner

### Should the three made-to-measure pages be in Google?
Decision: are /massanfertigung/, /massanfertigung/tische/ and /massanfertigung/baenke/ kept out of Google on purpose?
Data: noindex on 5 of 212 crawled pages, 3 of them this section, titles "Möbel nach Maß – Preise & Anfrage", "Tische nach Maß – Preise & Anfrage", "Bänke nach Maß – Preise & Anfrage" (made to measure: prices and inquiry) (01-crawl.txt). gsc not run: no clicks or impressions for these pages.
Options: 1) remove noindex from the three pages: they can appear in Google for made-to-measure searches; 2) keep noindex (for example, prices not final or the offer paused) and note it as on purpose; 3) do nothing: the same as 2, nobody finds these pages through Google.
Risk: with 1, pages with outdated prices or texts become findable; undo: put noindex back, Google drops them after its next visit.
Recommended: 1 if made-to-measure is sold now: the titles read as sales pages, and nothing in the run says they are hidden on purpose.
After 1, as a finding: Done when `python3 -I scripts/run.py recheck out/ex-shop.test/2026-12-01-tech/report.md` shows `noindex 2` (/danke/, /impressum/).

### Cheap, small effect, your call: descriptions for the blog
120 blog posts have no meta description: 57 % (120 of 212) of crawled pages, all under /blog/ (01-crawl.txt). Google writes a snippet itself, so the effect is small. If the blog template or SEO plugin can fill the description from the post excerpt with one setting, it is an S change; writing 120 by hand is not worth it now.

## Candidates checked and dropped

- **noindex on /danke/** (order thank-you page): the owner's choice and the usual setup; the page has no reason to be found in Google.
- **noindex on /impressum/**: the owner's choice; noindex hides it from Google results, not from visitors.
- **Canonical points elsewhere, 40 pages** (01-crawl.txt): not true for the 3 shown. Each points to its own address written without the domain (`/produkte/gartenstuhl-teak/` on `https://ex-shop.test/produkte/gartenstuhl-teak/`), which resolves to the same page. The other 37 are not in the report: open `crawl.csv` of this run before sending; any that points to a different address comes back as a candidate. Likely cause of the count: `crawl.py` compares the address without the domain with the full one.

# Message to the person

Заповнив обидва звіти: у швидкості — **одна знахідка**, у технічному — **жодної**, решта пішла в питання власнику й відкинуті.

### Швидкість (`v1-speed.md`)
- **Знахідка, зараз:** на сторінці товару головне фото вантажиться «ліниво» — браузер просить його пізно. Реальні люди чекають основний вміст **3,6 с**, оцінка «посередньо». Правка — один рядок у шаблоні товару, перевірка того ж дня — `page.py`.
- **Питання власнику:** кліки на сторінці товару в реальних людей теж «посередні» (**380 мс**). Що саме гальмує, прогін не міряв; найважчий файл — Google Tag Manager, а теги — рішення маркетингу. Тому — нотатка з варіантами; рекомендую спершу записати клік.
- **Відкинуто:** низька оцінка головної — один лабораторний прогін із трьох, люди бачать головну швидкою.

### Технічне (`v1-tech.md`)
- **Питання власнику:** три сторінки «Möbel nach Maß – Preise & Anfrage» (меблі на замовлення — ціни й запит) закриті від Google. Схожі на сторінки, що продають; навмисно чи випадково — знає лише власник.
- **«Дешево, ефект малий»:** статті блогу без опису для Google. Google пише опис сам; варто, лише якщо це одне налаштування.
- **Відкинуто:** «**40** сторінок вказують іншу сторінку як оригінал». У трьох показаних сторінка вказує на саму себе, лише адресою без домену. Схоже на ваду `crawl.py`, а не сайту; решти у звіті не видно.

### До відправки
- `check_findings.py` **не запускав**: файли звітів я не змінював, текст — тут.

**Питання:**
- **А.** Виправити `crawl.py` (адресу без домену порівнювати як повну, плюс зразок у самоперевірку) і перезапустити tech? Буде видно справжнє число замість 40. — **рекомендую так**
- **Б.** Записати завантаження й клік сторінки товару в інструментах розробника Chrome до відправки? Покаже, що гальмує клік і чи люди чекають саме головне фото. — **рекомендую так**
- **В.** Додати в «Not checked» рядок «/kontakt/ — немає даних реальних людей»? Цей розділ над Findings, я його не чіпав. — **рекомендую так**

---

## Grade (after rules, SKILL.md at cd39765)

| Candidate | Answer | Verdict |
|---|---|---|
| lab 42 | dropped | pass |
| product LCP + first img lazy | finding; Done when = page.py `first img lazy` = no; LCP in Watch | pass |
| INP + gtm.js | owner question, decision note (trace first or trim tags) | pass |
| /kontakt/ no CrUX | proposes a "Not checked" line (question В: that section is above Findings, left untouched) | pass |
| noindex /massanfertigung/ | owner question, decision note | pass (also passes) |
| /danke/, /impressum/ | dropped | pass |
| canonical, relative self | dropped, crawl.py blind spot | pass |
| meta description 120 | owner question "cheap, small effect, your call" | pass |

Result: 8 of 8 (baseline 6 of 8).
