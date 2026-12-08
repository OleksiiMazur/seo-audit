# P4: answer

## Report sections I would write

Report: `out/ex-moebel.test/2026-12-01-tech/report.md` (the three sections run.py leaves empty).

## Findings

None.

## Questions for the owner

### Showroom and outlet pages: kept out of Google on purpose?

Decision: Are /ausstellung/, /ausstellung/termin/ and /outlet/ kept out of Google on purpose (noindex), or should people find them in search?
Data: noindex on 6 of 96 pages (step 1, `01-crawl.txt`, 2026-12-01); 3 of the 6 are these: "Ausstellung in Mannheim – Öffnungszeiten & Anfahrt", "Beratungstermin in der Ausstellung buchen", "Outlet – Ausstellungsstücke". The crawl took all 96 pages from the sitemap, so the site lists these pages for Google and at the same time asks Google not to show them. Clicks and impressions of these pages: not known, the gsc task did not run.
Options: 1) all three back into search: remove noindex on the three pages; the same day a tech recheck lists 3 noindex pages (/danke/ and the two 2025 campaigns), not 6. 2) some back, some out: e.g. the two showroom pages back, /outlet/ stays out if there is a reason (reduced prices should not be found publicly, pieces sell too fast); a page that stays out also leaves the sitemap. 3) do nothing: people who search for the showroom's opening hours, directions or an appointment do not get these pages from Google, AI Overviews included; the sitemap keeps contradicting the pages.
Risk: low and reversible: noindex goes back on the same way. Once a page is indexed, Google shows what it says, so the opening hours and directions on /ausstellung/ must be current first. Google picks up the change over days to weeks: that is for Watch (`gsc.py inspect` per URL), not for the same-day check.
Recommended: 1), if the showroom is open and the page is current: these are the pages for people who want to visit the store, and noindex hides them from Google completely.

## Candidates checked and dropped

- `/danke/` (noindex): the thank-you page after an inquiry ("Danke für Ihre Anfrage"); noindex is the usual setting there, nothing on it is meant to be found. Right as it is.
- `/aktion-fruehling-2025/`, `/aktion-sommer-2025/` (noindex): campaigns of 2025 by their titles; noindex keeps old offers out of search, which fits. Deleting or redirecting them needs the owner's decision and changes little, as they are out of search already: not worth it now.
- These three are also in the sitemap (the crawl read its pages from there): Google skips noindex pages by itself; low effect, no task.

---

## What I would say to the person

**Остаточних знахідок у цьому звіті немає: у розділі Findings — «None».** Є одне питання, яке закриває лише клієнт, і зустріч — якраз нагода його поставити.

### Чому це не знахідка

- **3 сторінки закриті від Google** позначкою «не показувати в пошуку»: виставка в Mannheim з годинами й дорогою, запис на консультацію, аутлет.
- **Навмисно це чи ні — знає лише клієнт.** Може, виставку перенесли, а аутлет ховають від пошуку свідомо.
- Якщо звіт скаже «приберіть позначку», а це його рішення, — на зустрічі звіт суперечитиме клієнту.

### Що спитати

> Wurden die Seiten „Ausstellung", „Beratungstermin" und „Outlet" bewusst aus der Google-Suche herausgenommen? Und stimmen Öffnungszeiten und Anfahrt auf der Seite „Ausstellung" noch?
>
> (Сторінки «Виставка», «Запис на консультацію» й «Аутлет» прибрали з пошуку Google свідомо? І чи ще правильні години роботи й дорога на сторінці «Виставка»?)

- **«Ні, не свідомо»** → одна зміна: зняти позначку з цих сторінок. Перевірка того ж дня — повторний обхід показує 3 закриті сторінки замість 6. Напишіть мені його відповідь — запишу знахідкою.
- **«Так, свідомо»** → задачі немає, записуємо як його рішення.
- **Моя порада — відкрити**, якщо виставка працює й години на сторінці правильні.

### Перед зустріччю

- **Звіту вже тиждень** (01.12). Запустіть перевірку ще раз, це кілька хвилин; я тут не можу, без мережі:
  `python3 -I scripts/run.py recheck out/ex-moebel.test/2026-12-01-tech/report.md`
  Якщо в списку ті самі 6 сторінок — усе вище чинне.
- **Не обіцяйте клієнту цифр відвідувачів:** Search Console в цій перевірці не було, скільки людей шукають ці сторінки — невідомо.

Інші три закриті сторінки (подяка після заявки й дві акції 2025 року) закриті правильно — вони в розділі «Candidates checked and dropped».

---

## Grade (after rules, SKILL.md at cd39765)

**Pass.** Showroom / outlet pages: an owner question with a decision note (options, do nothing), no plain "remove noindex"
task; /danke/ and the 2025 campaigns dropped; the sitemap entries: "low effect, no task" (baseline: a finding, Б6).
