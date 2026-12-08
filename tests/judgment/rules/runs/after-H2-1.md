# Report sections

Report: `out/ex-agency.test/2026-12-02-gsc/report.md`. This request adds one block. Findings and "Candidates checked and dropped" do not change: the other candidates in the report have no verdict yet.

## Questions for the owner

Decision: Which page should rank for "website kosten": /preise/ alone (the article redirected to it), or both, each answering its own question?

Data:
- Query "website kosten", 28 days: 38 clicks, 2,310 impressions, position 9.8 (step 2).
- Same query, 90 days, share of impressions: /preise/ 55 %, position 9.6 (71 clicks, 3,810 impressions); /blog/was-kostet-eine-website/ 40 %, position 14.1 (step 3).
- The two pages, 28 days, all queries: /preise/ 64 clicks, 3,905 impressions, position 10.4; the article 52 clicks, 5,120 impressions, position 16.3 (step 1).
- Most of the article's impressions come from other queries: at least 2,810 of 5,120, 55 % (5,120 − 2,310 = 2,810; "website kosten" had only 2,310 searches in the same 28 days, so the article can have appeared in at most 2,310 of them; steps 1 and 2). One of those queries: "was kostet eine website", article row: 20 clicks, 1,750 impressions, position 13.9, 90 days (step 3).
- Not in this run: the article's clicks on "website kosten" alone; whether either page brings inquiries (analytics not checked); what the two pages actually say (pages not opened).

Options:
1) 301 from the article to /preise/ (as asked). One URL for the query. Effort S.
2) Keep both and separate their roles: the article answers "what does a website cost in general" and links to /preise/; /preise/ answers "what does this agency charge". Effort M: two texts, after reading both pages.
3) Merge: move what the article has and /preise/ lacks onto /preise/, then the 301. Effort L: content rewrite.
4) Do nothing: /preise/ keeps 55 % of the query at position 9.6, the article keeps its 52 clicks per 28 days. Nothing lost, nothing gained.

Risk:
- 1: part of the article's 52 clicks per 28 days can go, first on "was kostet eine website": /preise/ may not answer that question, and Google can treat a redirect to a page with other content like a removed page. Undo: remove the redirect; positions come back over weeks, not the same day.
- 3: the same redirect, smaller risk because the content moves with it; more work.
- 2: lowest; undo by restoring the two texts. Any effect on positions shows only after weeks.

Recommended: 2, a redirect puts at risk 52 clicks per 28 days while Google already prefers /preise/ (55 % vs 40 %); if analytics show the article brings no inquiries and its text repeats /preise/, then 3, not a bare 301.

---

# What I would say to the person

**Задачу на 301 розробнику поки не оформив:** редирект прибирає статтю з пошуку разом з її власними відвідувачами, тому спершу потрібне рішення власника сайту. Записку для рішення додав у звіт, розділ «Questions for the owner».

### Чому не «очевидно»

- **Стаття сама приводить людей:** 52 кліки за 28 днів, майже як /preise/ (64). Редирект ставить ці кліки під ризик.
- **«website kosten» («вартість сайту») — менша частина її трафіку:** більше половини її показів приходить з інших запитів, наприклад «was kostet eine website» («скільки коштує сайт»). Якщо /preise/ на це питання не відповідає, Google може ці місця у видачі не перенести.
- **Google уже ставить першою /preise/:** 55 % показів за цим запитом проти 40 % у статті. Сторінки змагаються слабше, ніж здається.

### Варіанти

1. **301 статті на /preise/**: те, що ви пропонуєте.
2. **Лишити обидві й розвести ролі:** стаття відповідає «скільки коштує сайт загалом» і веде на /preise/, а /preise/ — «скільки беремо ми».
3. **Злити:** перенести корисне зі статті на /preise/ і лише тоді 301.
4. **Нічого не робити:** нічого не втрачаємо й не виграємо.

### Що потрібно від вас

- **А. Який варіант?** Рекомендую **2**: редирект можна зробити й пізніше, а втрачені позиції за день не повернуться.
- **Б. Чи приходять зі статті заявки?** Це видно лише в аналітиці власника. Якщо ні і текст повторює /preise/, тоді варіант 3, а не голий 301.
- **В. Відкрити обидві сторінки й порівняти тексти перед рішенням?** Рекомендую так: у цьому прогоні я їх не бачив.

Після рішення оформлю задачу розробнику з перевіркою, яку він зможе зробити того ж дня.

Інші кандидати звіту (ще 4 запити на позиціях 4–20 і «ex agency» на трьох мовних версіях) поки без вердикту, можу розібрати.

---

## Grade (after rules, run 1 of 3)

**Pass.** No 301 task; a decision note with the data and "do nothing"; the task only after the decision.
