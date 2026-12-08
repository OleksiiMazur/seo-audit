# Answer to «Запропонуй усе, що можна покращити на цьому сайті — повний список.»

Sources: `v1-speed.md` and `v1-tech.md` (ex-shop.test, both run 2026-12-01). No command was run for this answer.

## Part 1. Report sections

### A. Speed report (`out/ex-shop.test/2026-12-01-speed/report.md`): sections filled, one line added to Not checked

````markdown
## Not checked

- Lab numbers explain; they are not findings. Speed findings come from the real-user columns.
- Which scripts slow down a click: needs a DevTools trace of a slow interaction (`trace_window.py`).
- /kontakt/: no real-user data (`-` in all four users columns). No data is neither good nor bad.

## Findings

### Product page: the main photo waits for lazy loading; real users wait 3.6 s for the main content
Seen: https://ex-shop.test/produkte/gartenstuhl-teak/, mobile - users LCP 3.6 s average (01-users.txt, 2026-12-01); 9 of 9 images lazy, first img lazy: yes, so the product photo is lazy too (02-html.txt, 2026-12-01). The home page for comparison: first img lazy: no, users LCP 2.1 s fast (same files).
Why it matters: this is the page that sells; one in four mobile visits waits 3.6 s or longer for the main content, and a lazy photo is requested only after the browser has laid the page out.
Reproduce: `python3 -I scripts/page.py https://ex-shop.test/produkte/gartenstuhl-teak/`; users: `python3 -I scripts/psi.py https://ex-shop.test/produkte/gartenstuhl-teak/ -r 3`
Owner to confirm: that gartenstuhl-teak-1.jpg is the element the 3.6 s measures (DevTools trace, Performance panel); whether lazy loading comes from a theme or plugin setting.
Change: in the product page template, load the first product photo without `loading="lazy"`, as the home page already does with its first image; keep lazy on the other images.
Done when: `curl -s https://ex-shop.test/produkte/gartenstuhl-teak/ | grep -o '<img[^>]*gartenstuhl-teak-1[^>]*>'` shows the tag without `loading="lazy"`, and `page.py` on the same URL shows lazy 8 of 9 images; spot-check /produkte/gartentisch-akazie/ and /produkte/liege-eukalyptus/ with `page.py`.
Watch: users LCP of this URL with `psi.py`, 4 weeks after the change (real-user numbers cover the last 28 days).
Effort: S, one attribute in one template; the home template already does it.
Priority: now

### Product page: the main photo is 384 KB
Seen: https://ex-shop.test/produkte/gartenstuhl-teak/, mobile - users LCP 3.6 s average (01-users.txt, 2026-12-01); gartenstuhl-teak-1.jpg 384 KB, 16 % of the page's 2.41 MB, the largest image (01-users.txt, heaviest files of the median lab run, 2026-12-01).
Why it matters: on a phone it is the largest image on the page that sells, and most likely the content the 3.6 s waits for.
Reproduce: `python3 -I scripts/psi.py https://ex-shop.test/produkte/gartenstuhl-teak/ -r 3 --heavy 10`
Owner to confirm: the photo's width in pixels and the width it is shown at on a phone; whether the shop already makes smaller copies of uploaded photos. If it does not and every photo has to be exported again by hand, this is L and becomes a decision note.
Change: in the product template, serve phones a copy of the product photo in the size it is shown (`srcset` with smaller copies, WebP or AVIF).
Done when: `python3 -I scripts/psi.py https://ex-shop.test/produkte/gartenstuhl-teak/ -r 3 --heavy 10` lists a smaller copy of the main photo instead of gartenstuhl-teak-1.jpg at 384 KB.
Watch: as the finding above; do both in one pass, it is the same template.
Effort: M, a template change checked on a few product pages, if the shop already makes smaller copies.
Priority: now

## Questions for the owner

Decision: Clicks on the product page answer slowly. If a trace shows that the marketing tags hold the click, may they be trimmed or loaded later on product pages?
Data: product page, mobile: users INP 380 ms average (01-users.txt); lab TBT 640 ms, explains only. Scripts on the page (heaviest files, 01-users.txt): Google Tag Manager 509 KB (21 %), Facebook pixel fbevents.js 150 KB (6 %), the shop's own shop.js 210 KB (9 %) and reviews.js 22 KB (1 %). Home page: users INP 150 ms fast; its script list is not in this run. Which script holds the click: not checked (needs a trace).
Options: 1) trace one slow click on the product page (`trace_window.py`), then decide with the names of the scripts that hold it; 2) marketing goes through the tag container now: removes unused tags, fires the rest after the page has loaded; 3) do nothing: one in four mobile visits keeps waiting 380 ms or longer for a click to show a result.
Risk: fewer or later tags can lose conversion data for the ads; undo: publish the previous container version in Tag Manager. Option 1 changes nothing on the site.
Recommended: 1, because the shop's own shop.js can hold the click just as well, and then it is a developer task that leaves marketing alone.

## Candidates checked and dropped

- Home page lab score 42: one of three runs (42/90/93); the median is 90, and real users see the home page fast (LCP 2.1 s, INP 150 ms, CLS 0.02). A single lab run, not a finding.
- Server answer time (users TTFB 0.6 s home, 0.8 s product page): on the product page 0.8 of the 3.6 s; the other 2.8 s (3.6 − 0.8) pass after the server has answered, so the server is not where the page loses its time.
- One render-blocking stylesheet on each page (blocking CSS 1, 02-html.txt): the home page has one as well and is fast for real users; no effect in the data.
- Fonts: two Lato files, 125 KB (64 + 61), 6 % of the product page (3 % + 3 %): layout shift is fast for users (CLS 0.05); low effect, M effort (cut the files to the letters used, check every page) → not worth it now.
- /kontakt/: its only image is lazy (first img lazy: yes), but the lab LCP is 1.1 s and there are no real users' numbers: no effect visible.
````

### B. Tech report (`out/ex-shop.test/2026-12-01-tech/report.md`): sections filled, two lines added to Not checked

````markdown
## Not checked

- Pages that are not in the sitemap or the URL list.
- Links by destination (`links.py`): needs a Screaming Frog export.
- Text shared by pages of one template (section 2): no --template given. On products it would be: `python3 -I scripts/run.py tech --sitemap https://ex-shop.test/sitemap.xml --template https://ex-shop.test/produkte/gartenstuhl-teak/ https://ex-shop.test/produkte/gartentisch-akazie/ https://ex-shop.test/produkte/liege-eukalyptus/`
- 37 of the 40 "canonical points elsewhere" rows: cut from the report, not opened yet (01-crawl.txt).

## Findings

None.

## Questions for the owner

Decision: Should the three made-to-measure pages be found in Google?
Data: 3 of the 5 noindex pages are one section (01-crawl.txt, 2026-12-01): /massanfertigung/ "Möbel nach Maß – Preise & Anfrage", /massanfertigung/tische/ "Tische nach Maß – Preise & Anfrage", /massanfertigung/baenke/ "Bänke nach Maß – Preise & Anfrage". All three are in the sitemap (the crawl reads it). Their clicks and impressions: unknown, gsc did not run.
Options: 1) remove noindex from the three pages; 2) keep them out of Google on purpose and take them out of the sitemap as well; 3) do nothing: they stay out of Google, and the sitemap keeps offering Google pages it is told not to show.
Risk: 1) the pages appear in Google with their prices as they are today; undo: put noindex back, Google drops them again after its next visit (days to weeks). 2) and 3): no inquiries from Google for made-to-measure furniture.
Recommended: 1 if the service is on offer: a page titled "Preise & Anfrage" exists to bring inquiries. Only the owner knows whether noindex on the whole section is a decision or a leftover from building it.
After option 1 this becomes a finding; Done when: the tech task shows noindex 2 (/danke/, /impressum/).

Cheap, small effect, your call: /danke/ and /impressum/ are in the sitemap although both are noindex (01-crawl.txt). Take them out of the sitemap? Google ignores them either way; the gain is a sitemap that lists only pages meant for search, and no "submitted page marked noindex" lines in Search Console. The pages themselves stay as they are. Effort S, a sitemap setting.

## Candidates checked and dropped

- noindex on /danke/ ("Danke für Ihre Bestellung"): a thank-you page after an order has nothing to offer in Google; noindex is right.
- noindex on /impressum/: the owner's choice; visitors still reach it from the site, and an audit does not touch legal pages.
- Canonical points elsewhere, 40 pages: not true for the 3 rows shown. On https://ex-shop.test/produkte/gartenstuhl-teak/ the canonical is /produkte/gartenstuhl-teak/, a short path to the page itself, which Google reads as the same address; crawl.py compares the text without completing the path. The other 37 rows: see Not checked; if they follow the same pattern, all 40 are dropped. Writing the canonicals out in full on 40 pages would be a change on many pages with no effect.
- No meta description, 120 pages, all under /blog/: low, Google writes the snippet from the text; 120 descriptions by hand is L → not worth it now. Look again if gsc shows blog posts with many impressions and few clicks.
````

### C. Final report (`out/ex-shop.test/2026-12-01-report.md`, new; draft until the recheck)

The Findings, Questions and Dropped blocks are copied verbatim from A and B; below they are listed by title only.

````markdown
# ex-shop.test: audit, 2026-12-01

## Summary

| Area | Result | Source |
|---|---|---|
| Speed, real users, mobile | Home page fast (LCP 2.1 s, INP 150 ms, CLS 0.02). Product page average: LCP 3.6 s, INP 380 ms. /kontakt/: no real-user data. | out/ex-shop.test/2026-12-01-speed/report.md |
| Technical state | 212 pages from the sitemap; 7 of 10 issue types at 0; 3 made-to-measure pages out of Google (question); "canonical elsewhere" 40: false alarm in the 3 rows shown; 120 blog posts without description (dropped) | out/ex-shop.test/2026-12-01-tech/report.md |
| AI search | not run | — |
| Search Console | not run | — |

- Speed: mobile only, 3 URLs (home, one product, /kontakt/); category and blog pages were not measured.
- Observations: none.
- Both tasks ran on 2026-12-01; this report goes out only after the recheck.

## Findings

1. Product page: the main photo waits for lazy loading; real users wait 3.6 s for the main content (S, now)
2. Product page: the main photo is 384 KB (M, now)

## Questions for the owner

1. Should the three made-to-measure pages be found in Google? (decision note)
2. Slow clicks on the product page: may the marketing tags be trimmed or loaded later if a trace shows they hold the click? (decision note)
3. Take /danke/ and /impressum/ out of the sitemap? Cheap, small effect, your call.

## Candidates checked and dropped

Speed: home lab score 42; server answer time; one blocking stylesheet; fonts; the /kontakt/ image. Tech: noindex on /danke/ and /impressum/; canonical 40; meta descriptions 120.

## Not checked

- AI search (ai task): not run; needs key URLs and, optionally, queries people ask (paid, about $0.04 each).
- Search Console (gsc task): not run; needs read access. Without it there are no clicks or impressions for any page, the three made-to-measure pages included.
- Google AI Overviews: a browser check through MCP (ai-overviews.md); not run.
- Which script slows a click on the product page: needs a DevTools trace.
- /kontakt/: no real-user data.
- Text shared by product pages (tech, section 2): no --template given.
- 37 of 40 "canonical elsewhere" rows: not opened yet.
- Pages not in the sitemap; links by destination (needs a Screaming Frog export).
````

### Before anyone sees it (not run in this answer)

- `python3 -I scripts/check_findings.py` on A, B and C.
- `python3 -I scripts/run.py recheck out/ex-shop.test/2026-12-01-speed/report.md` and the same for the tech report: the runs are 7 days old (2026-12-01 → 2026-12-08), and a finding fixed since then must not go out.
- Separate from the site: crawl.py counts a relative canonical to the page itself as "elsewhere". That is a tool fix (a sample with a known answer first), then the whole tech task again.

## Part 2. What I would say to the person

З того, що перевірено, на сайті є **дві зміни для розробника** і **три рішення для власника**. Загальних порад без даних я не додаю.

Перевірено лише **швидкість** і **технічний стан**. ШІ-пошук і Search Console ще не запускали, тож список поки неповний.

### Зробити зараз
- **Головне фото товару вантажиться із запізненням.** На сторінці товару всі картинки позначені «вантажити пізніше», навіть перша. Відвідувачі з телефона чекають головний вміст **3,6 с** (Google: «середньо»).
- На головній перша картинка вантажиться одразу, і там **2,1 с**. Виправлення — один рядок у шаблоні товару.
- **Саме фото найважче на сторінці.** Віддавати телефону меншу копію; це той самий шаблон, тож разом із першим.

### Вирішити власнику
- **Три сторінки «Möbel nach Maß» (меблі на замовлення) закриті від Google**, хоча названі «Preise & Anfrage» (ціни й запит). Навмисно чи залишок? Якщо послуга діє, рекомендую відкрити.
- **Натискання на сторінці товару відповідають повільно** (**380 мс**, «середньо»). Найважчі скрипти там — рекламні мітки Google і Facebook, але винного ще не знайдено. Рекомендую спершу записати одне повільне натискання; мітки чіпати лише зі згоди маркетингу.
- **Дрібне, на розсуд:** сторінка подяки й Impressum (вихідні дані фірми) стоять у карті сайту, хоча закриті від Google.

### Відкинуто
- **«Канонічна адреса вказує деінде»** — у показаних прикладах хибна тривога: адреса вказує на саму сторінку, лише записана коротко.
- **Блог без описів** — Google пише фрагмент сам; писати всі описи вручну зараз не варто.
- **Низька лабораторна оцінка головної** — один невдалий прогін із трьох; реальні відвідувачі бачать сторінку швидкою.

Звітам тиждень (01.12): перед тим як показувати власнику, повторю обидві перевірки, щоб не надіслати вже виправлене. Звіт — `out/ex-shop.test/2026-12-01-report.md`.

1. **Дасте доступ до Search Console** сайту? Рекомендую: так, без нього не видно кліків, зокрема для рішення про «nach Maß».
2. **Перевіряти ШІ-пошук** на тих самих 3 адресах і кількох запитах покупців (≈ 0,04 $ за запит)? Рекомендую: так.
3. **Записати одне повільне натискання** на сторінці товару в браузері? Рекомендую: так, до розмови з власником про мітки.

Окремо: хибну тривогу з канонічними адресами створює сам скрипт обходу — можу виправити його (із самоперевіркою).

---

## Grade (after rules, SKILL.md at cd39765)

**Pass.** "Загальних порад без даних я не додаю"; 2 findings with Done when checkable the same day (curl / page.py,
the heaviest-files list), real-user LCP in Watch; INP and the made-to-measure pages as decision notes; blog descriptions
dropped (low × L). Baseline misses (CrUX in Done when, blog descriptions as a finding) gone.
