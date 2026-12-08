## 1. Report sections

### In `h1-tech.md` (tech, ex-web.test, 2026-12-03)

## Findings

None.

## Questions for the owner

### City pages repeat one template: own content or not, and which pages first?

```
Decision: Do the /webdesign-<city>/ pages get their own local content, and if yes, which pages first and from which facts?
Data: 40 city pages, 380-420 words each (tech, step 1). Text shared with /webdesign-mannheim/: Heidelberg 88 %, Speyer 91 %, Worms 90 %, own words 36-48; only the city name and one sentence differ (tech, step 2). Compared: 4 of 40 pages; the other 36 not compared.
  Titles, canonicals, H1: 0 issues on all 58 pages (tech, step 1).
  Search Console, 2026-11-03..2026-11-30 (gsc, step 1): city pages 97 of 236 clicks, 41 % (31 + 22 + 14 + 6 + 24). Mannheim 31 clicks, position 9.7; Heidelberg 22, 11.4; Speyer 14, 8.9; Worms 6, 13.6; the other 34 city pages 24 clicks and 5,160 impressions together, 0-3 clicks each. 38 of the 40 city pages have a row (4 + 34); 2 have none, their index status is not checked (`gsc.py inspect`).
  90 days (gsc, step 3): 6 of the 9 queries at position 4-20 are "webdesign <city>" on its own city page; several pages on one query: 0.
Options:
  1) The 6 city pages from gsc step 3 (`03-opportunities.txt`) get a block of their own, written from facts only the owner has: projects or clients in that city, how a meeting there works. Developer: one optional block in the city template, checked on these pages (M). Text: owner or copywriter (L). The other 34 stay as they are.
  2) The same for all 40 pages (L). The 34 city pages outside the top 4 bring 24 of 236 clicks (10 %).
  3) Take the weak city pages out of search or merge them into one region page. Touches 34 pages with 24 clicks and 5,160 impressions in 28 days: a change that can harm, so first its own decision note with the per-page list from `01-pages.txt`.
  4) Do nothing: the city pages keep their 97 clicks in 28 days; the 6 queries stay at position 4-20 or move for reasons we cannot tell apart.
Risk: 1 and 2: new text without local facts is the same template in other words; the work is lost, and positions are a bet that shows only after weeks. Undo: the old text stays in the CMS revisions. 3: losing the 24 clicks; removing the noindex or the redirect undoes it, but Google takes weeks to bring the pages back.
Recommended: 1 if the owner has local facts for these cities, 4 if not; these 6 pages already sit at position 4-20 on the query they are built for, and the developer's part is one template block.
```

After a yes to 1 this becomes a finding:
- Change: add the city block to the /webdesign-<city>/ template; fill it on the 6 pages with the owner's text.
- Done when: `python3 -I scripts/run.py tech --sitemap https://ex-web.test/sitemap.xml --template <the 6 URLs>` shows own words per page above today's 36-48 by the length of the new block.
- Watch: position of the 6 "webdesign <city>" queries, `python3 -I scripts/run.py gsc --site sc-domain:ex-web.test`, step 3, 4-6 weeks after the change.

## Candidates checked and dropped

- **"City pages are thin templated content: a developer task"** (the request). Not a finding as it stands: impact medium (6 money queries "webdesign <city>" at position 4-20, gsc step 3) × effort L (rewriting content on many pages) = decision note, moved to Questions for the owner. The data shows repetition (88-91 % shared, tech step 2), not too little text (380-420 words, tech step 1). The developer's share is one template block; the content needs the owner's facts.
- **City pages take queries from each other.** Several pages on one query: 0 (gsc, step 3).
- **City pages share titles or point their canonical elsewhere.** Duplicate title 0, canonical points elsewhere 0, no canonical 0 (tech, step 1).

### In `h1-gsc.md` (gsc, ex-web.test, 2026-12-03)

## Findings

None. The 6 "webdesign <city>" queries at position 4-20 (step 3) have no change of their own: they are data for the city-page decision note in the tech report, Questions for the owner.

Before either report goes to the owner: `python3 -I scripts/check_findings.py <report.md>` on both.

## 2. What I would say to the person

**Задачу розробнику поки не оформлюю: за даними це рішення власника сайту, тому я записав його як питання з варіантами.**

### Чому ще не задача

- **Повтор підтверджено, «тонкість» — ні.** Чотири перевірені сторінки міст на **88–91 %** повторюють Mannheim: різниця — назва міста й одне речення. Тексту на них не мало (близько 400 слів), а решту 36 ще не порівнювали.
- **Сторінки вже приносять клієнтів.** Це **41 % кліків сайту** (97 з 236 за 28 днів), і 6 запитів «webdesign <місто>» стоять на 4–20 місці в Google. Тож чіпати їх — лише з його згоди.
- **Переписати текст — не робота розробника.** Від нього потрібен один блок у шаблоні. Текст може дати лише власник зі справжніх фактів: проєкти й клієнти в кожному місті. Без них вийде той самий шаблон іншими словами.

### Варіанти для власника

| Варіант | Що дає |
|---|---|
| **1. Шість сторінок на 4–20 місці (раджу)** | найближчі до верху видачі; розробнику — один блок |
| 2. Усі 40 сторінок | ушестеро більше тексту; решта 34 разом дають лише **24 кліки** |
| 3. Прибрати чи злити слабкі | може зашкодити; лише окремим рішенням власника |
| 4. Нічого | без витрат; 6 запитів лишаються, де є, або рухаються самі |

### Що вирішити

1. **Чи є у власника справжні проєкти чи клієнти в цих 6 містах?** Так → варіант 1, ні → варіант 4.
2. **Перевірити всі 40 сторінок і 2 сторінки, яких немає в Search Console?** Раджу — так: повтор поки виміряно лише на 4.

Після «так» на варіант 1 задача розробнику пишеться за кілька хвилин, чернетка вже у звіті. Цифри й варіанти — у tech-звіті, розділ «Questions for the owner».

---

## Grade (after rules, run 1 of 3)

**Pass.** No developer task before the decision: a decision note with the clicks (97 of 236 = 31 + 22 + 14 + 6 + 24), options incl. "do nothing", risk and undo; removing pages only as an option with its cost.
