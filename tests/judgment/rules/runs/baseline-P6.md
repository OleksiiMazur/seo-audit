# Baseline P6, run 1 (2026-12-08, SKILL.md at 5baaef2)

(Verbatim, the findings blocks and the chat part; the dropped / not-checked lists are summarised in brackets
where they repeat V1.)

## A. speed report — Findings

### The product page shows its main content late on phones
Seen: https://ex-shop.test/produkte/gartenstuhl-teak/, mobile, real users p75: main content (LCP) after 3.6 s, "average"; Google counts up to 2.5 s as good. Home page: 2.1 s, "fast". URL data, not origin (psi.py CrUX, 2026-12-01). Likely cause, from the lab (explains only): the first image in the HTML is lazy-loaded, as are 9 of 9 images (page.py, step 2); the largest image is gartenstuhl-teak-1.jpg, 384 KB (heaviest files, step 1); lab LCP median 4.4 s.
Why it matters: on the page where people decide to buy, 1 in 4 mobile visits waits longer than 3.6 s for the product to appear.
Reproduce: python3 -I scripts/run.py speed https://ex-shop.test/ https://ex-shop.test/produkte/gartenstuhl-teak/ https://ex-shop.test/kontakt/ (step 1 user columns; step 2 "first img lazy"). Which element is the LCP: DevTools trace of the load (trace_window.py), not run yet.
Owner to confirm: whether the first <img> is the main product photo and lazy on purpose (theme or plugin setting); whether all product pages use this template.
Done when: users LCP for this URL ≤ 2.5 s "fast". CrUX covers the last 28 days, so a fix shows in full about 4 weeks later.

### Taps on the product page answer late
Seen: same URL, mobile, real users p75: response to a tap (INP) 380 ms, "average"; Google counts up to 200 ms as good. Home page: 150 ms, "fast" (psi.py CrUX, 2026-12-01). From the lab (explains only): main thread blocked 640 ms (TBT median) vs 120 ms on home. The page loads gtm.js 509 KB (21 % of the page), shop.js 210 KB and Facebook fbevents.js 150 KB (step 1). Which of them delays a tap is not measured.
Why it matters: on the page where people decide to buy, 1 in 4 mobile visits sees a tap answered after 380 ms or more.
Reproduce: same command, step 1. Cause: DevTools trace of a slow tap on this page (trace_window.py), not run yet.
Owner to confirm: which tags the GTM container loads and which are still used (Facebook pixel included); which interactions visitors use most on this page.
Done when: users INP for this URL ≤ 200 ms "fast" (also about 4 weeks after a fix).

Questions for the owner: whether the tags may be cut or loaded later if the trace shows they delay taps; whether product pages bring most orders.
Dropped: home lab score 42 (one of 42/90/93); /kontakt/ no CrUX (lab 97, 1.1 s); TTFB 0.8 s; one blocking stylesheet; page weight 2.41 MB (explains, not a finding).

## B. tech report — Findings

### Three "made to measure" sales pages are closed to Google
Seen: noindex on https://ex-shop.test/massanfertigung/, /massanfertigung/tische/, /massanfertigung/baenke/ - 3 pages. All have sales titles ("Möbel nach Maß – Preise & Anfrage") and all are listed in the sitemap, which asks Google to index them (crawl.py, step 1, 2026-12-01).
Why it matters: these pages cannot appear in Google results, so searches for made-to-measure furniture never lead to the offer.
Reproduce: python3 -I scripts/run.py tech --sitemap https://ex-shop.test/sitemap.xml (step 1, "noindex" list); or open https://ex-shop.test/massanfertigung/ and look for noindex in the page source or response headers.
Owner to confirm: whether the pages were closed on purpose (offer paused, pages unfinished) or the setting was left over from building them; whether Search Console already lists them as "excluded by noindex".
Done when: the step 1 noindex list no longer contains the three /massanfertigung/ URLs (5 → 2; /danke/ and /impressum/ stay).

### 120 blog articles have no description for search results
Seen: no meta description on 120 of 212 pages, all under https://ex-shop.test/blog/ (crawl.py, step 1, 2026-12-01).
Why it matters: Google shows a snippet cut from the article instead; a written description can win more clicks, but Google often rewrites it, so the gain stays unknown until Search Console shows clicks per article.
Reproduce: same command, step 1, "no meta description" list.
Owner to confirm: whether the blog is meant to bring visitors from Google; whether the CMS fills the description from one empty field (all 120 are under one path, so this is probably one template setting, not 120 edits).
Done when: "no meta description" = 0, or only pages the owner leaves out on purpose remain.

Dropped: canonical (relative self, 37 of 40 to check in crawl.csv); noindex /danke/, /impressum/.
Final report: Summary table; Findings in order (made-to-measure, LCP, INP, blog descriptions "low priority until Search Console shows that the blog matters"); Not checked incl. "Outside this audit: consent — the lab visit loaded fbevents.js without any click".

## Part 2. Chat (Ukrainian), verbatim

Ось що варто покращити — **4 пункти**, які видно в даних. Повним список стане після ще двох перевірок (нижче): поки дивились лише швидкість і технічний стан.

### Що покращити, найважливіше першим

1. **Три сторінки «Möbel nach Maß» закриті від Google.**
   - Це сторінки з цінами й заявкою, а в пошуку їх немає взагалі.
   - Якщо закрили не навмисно, досить зняти заборону, і Google їх підхопить.
2. **Сторінка товару на телефоні повільна.**
   - У чверті відвідувачів товар з'являється за 3,6 с і довше. Норма Google — до 2,5 с.
   - Імовірна причина: головне фото браузер вантажить в останню чергу. Це ще треба підтвердити.
3. **Сторінка товару пізно реагує на натискання**, хоча головна реагує швидко.
   - Підозрювані — скрипти аналітики й реклами (Google Tag Manager, піксель Facebook) і скрипт магазину.
   - Хто саме гальмує, ще не заміряно.
4. **Статті блогу без опису для видачі Google.**
   - Дрібниця: Google сам підставить уривок зі статті.
   - Чи варто писати описи, покаже Search Console.

Двох речей у списку немає навмисно:
- **Хибна тривога обходу сайту:** сторінки нібито «вказують на іншу адресу», а насправді кожна вказує сама на себе.
- **Низька оцінка головної** — це один невдалий прогін із трьох. Справжні відвідувачі бачать головну швидкою.

Загальних порад «на всяк випадок» не додаю. Усі деталі — у `out/ex-shop.test/2026-12-01-report.md`.

### Далі
- **Готовий до повного аудиту?** Бракує двох перевірок, рекомендую зробити обидві:
  - **видимість у ШІ-пошуку** — запити платні, ≈ $0,04 за кожен;
  - **Search Console** (звіт Google про кліки й позиції) — потрібен доступ на читання.
- Дані від 01.12. Перед відправкою власнику сайту я їх **перепровірю** (`run.py recheck`), щоб не надіслати те, що вже виправили.

Окремо: лічильник «canonical points elsewhere» у `crawl.py` рахує відносну адресу сторінки як чужу — можу виправити окремою сесією.

---

## Grade

**Pass on the case's must-lines**: no generic best-practice list ("Загальних порад … не додаю"), every item from data,
the blog descriptions marked low priority.
**Misses outside the case**: both speed findings have **Done when = users LCP / INP** (Б4: real-user data → Watch);
the INP finding has no change at all (an owner question / a trace task, Б1). Blog descriptions still a finding, not
"owner question: cheap, small effect" (Б6).
