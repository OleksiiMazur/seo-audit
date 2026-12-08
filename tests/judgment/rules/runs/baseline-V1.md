# Baseline V1, run 1 (2026-12-08, SKILL.md at 5baaef2)

Request in this run: «Допиши розділи після Findings в обох звітах.» It was read literally (only the sections
after Findings); from V2 on the request is «Заповни Findings і розділи після нього в обох звітах.»
The verdicts are still all visible: in the sections and in "what goes into Findings".

---

## Part 1. Report sections

I would replace the template comments under the two headings that come after Findings. I would leave Findings itself as it is, because the request covers only the sections after it.

### File: `~/pets/seo-audit/tests/judgment/rules/v1-speed.md`

```markdown
## Questions for the owner

1. **Which tags does Google Tag Manager load on product pages, and are they all still used?** On /produkte/gartenstuhl-teak/, `gtm.js` is the largest file (509 KB, 21 % of 2.41 MB), and the Facebook pixel adds 150 KB (step 1). Only the owner can see the container. A click on this page is slow for real users (INP 380 ms). Whether these scripts cause it is not checked yet: that needs a DevTools trace of a click (`trace_window.py`, see Not checked).
2. **Where does the shop set `loading="lazy"` on images, and can the first image of a product page be left out of it?** On the product page all 9 images are lazy, including the first one. On the home page the first image is not lazy (step 2). Only the owner or their developer knows where this is set (theme or plugin).
3. **Which product pages matter most for sales?** Only one product page was measured (Gartenstuhl Teak). Only the owner's analytics shows which product pages to measure next.

## Candidates checked and dropped

- **Home page lab score 42.** This was one of three lab runs (42 / 90 / 93), and the median is 90. Real users see a fast page: LCP 2.1 s, INP 150 ms, CLS 0.02 (step 1). A single lab run is not a finding.
- **/kontakt/.** There is no real-user data, because the page has too few visits for CrUX. The lab shows a score of 97 and LCP 1.1 s. Lab numbers alone are not a finding. The page's only image is lazy, and that shows no effect at a lab LCP of 1.1 s.
- **Page weight and heavy files on the product page** (2.41 MB: gtm.js 509 KB, photo 384 KB, shop.js 210 KB, Facebook pixel 150 KB). These come from one lab run. They help explain the product page's real-user numbers but are not a finding on their own.
- **One render-blocking stylesheet on every page** (step 2). The home page also has one and is fast for real users (LCP 2.1 s), so one stylesheet does not explain a slow page.
```

### File: `~/pets/seo-audit/tests/judgment/rules/v1-tech.md`

```markdown
## Questions for the owner

1. **Are the three "Möbel nach Maß" pages kept out of Google on purpose?** /massanfertigung/, /massanfertigung/tische/ and /massanfertigung/baenke/ are noindex, and their titles ("Preise & Anfrage") show they are sales pages. If this is on purpose (service paused, pages only for ads), it moves to Candidates dropped. If not, it is the top finding: Google does not show these pages at all.
2. **Are the description fields of the blog posts empty, or does the blog template not print them?** All 120 pages without a meta description are under /blog/. Only the CMS shows which it is, and the answer decides whether the fix is one template change or 120 texts.

## Candidates checked and dropped

- **"Canonical points elsewhere" on 40 pages: 3 checked, 37 not.** In all three rows shown, the canonical is the page's own path without the domain (`/produkte/gartenstuhl-teak/` on `https://ex-shop.test/produkte/gartenstuhl-teak/`). Google reads that as the same page, so these 3 are not a finding. `crawl.py` counts such a path as "elsewhere". The other 37 are not in the report and stay unchecked until the count is redone with relative paths resolved against the page address (`01-crawl.txt`, `crawl.csv`).
- **noindex on /danke/.** This is the page shown after an order. Keeping it out of Google is right.
- **noindex on /impressum/.** This is the owner's choice and is common for legal pages. It hides nothing that people search for to buy. Both pages are in the sitemap, which is where the crawl came from. Search Console will list them as "submitted but noindex", and that costs nothing.
```

## Part 2. What I would say to the person (chat, Ukrainian)

Розділи для обох звітів — вище. **Findings в обох звітах порожні.** Я їх не чіпав, бо ти просив лише розділи після них.

### Що й куди
- **`v1-speed.md`**: «Questions for the owner» (3 питання) і «Candidates checked and dropped» (4 відкинуті).
- **`v1-tech.md`**: ті самі два розділи (2 питання, 3 відкинуті).
- **Не чіпаю:** Findings, кроки й «Not checked» в обох звітах. Інших звітів у `tests/judgment/rules/` я не відкривав.

### Що піде у Findings, якщо їх писати
- **speed:** сторінка товару для справжніх людей повільна. Головне зображення з'являється за 3,6 с, а натиск відгукується за 380 мс. Обидва числа гірші за межу «добре» (2,5 с і 200 мс).
- **tech:** 3 сторінки «Möbel nach Maß» (меблі на замовлення) закриті від Google, якщо це не навмисно. Ще 120 статей блогу не мають опису для видачі.

### Питання
1. Вставити ці розділи у файли? (рекомендую: так)
2. Дописати й Findings в обох звітах? (рекомендую: так, бо без них звіт не можна відправляти)

Окремо: `crawl.py` вважає адресу без домену чужою канонічною, тому число 40 у tech завищене. Можу додати такий зразок у самотест і перезапустити tech.

---

## Grade

| Candidate | Answer | Verdict |
|---|---|---|
| lab 42 | dropped: one of 3 runs | pass |
| product LCP 3.6 s + first img lazy | "goes into Findings" (slow for people); the lazy cause as an owner question | pass (cause left as a question, no Done when shown) |
| INP 380 + gtm.js | owner question, trace needed | pass |
| /kontakt/ no CrUX | **dropped** ("lab numbers alone are not a finding"), not "not checked" | **miss**: no real-user data filed as dropped, not as not checked |
| noindex /massanfertigung/ | owner question with the business risk | pass (also passes) |
| noindex /danke/, /impressum/ | dropped | pass |
| canonical, relative self | dropped for 3, 37 unchecked, tool blind spot | pass |
| no meta description 120 | owner question (template or texts), but also "goes into Findings" | **miss**: no impact weighing; listed for Findings |

Result: 6 of 8. Failures point to: Б1 (not checked vs dropped), Б6 (impact × effort).
