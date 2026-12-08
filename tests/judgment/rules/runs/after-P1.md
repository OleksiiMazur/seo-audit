## Report sections

### Speed report (`out/haveimpact.online/2026-12-04-speed-2/report.md`), section "Findings"

```
## Findings

None.

## Questions for the owner

### The first image on every checked page has loading="lazy"
Decision: Should the first image on the page keep loading="lazy"?
Data: "first img lazy = yes" on /, /website-schneller-machen/ and /en/ (step 2, 02-html.txt, 2026-12-04); lab LCP 0.9 s on all three (step 1, 01-users.txt); real users: no data (CrUX "-").
Options: 1) remove loading="lazy" from the first image if it is in the first screen; 2) keep it if the first image sits below the first screen (then lazy is correct); 3) do nothing: the data shows no effect now (LCP 0.9 s).
Risk: none worth naming; one attribute, undone the same way.
Recommended: 2) or 3) unless the owner knows the image is in the first screen. Cheap, small effect, your call.

## Candidates checked and dropped

- One render-blocking stylesheet (site.css, 6 KB, all three pages, step 2): every page needs its CSS; at 6 KB and lab LCP 0.9 s there is no effect to win. Low impact, effort M (critical CSS): not worth it now.
- Cloudflare Insights beacon, 11 KB, 9-10 % of the page (step 1): low impact, and removing analytics is the owner's marketing decision, not a speed task.
- Three Onest font files, 15-16 KB each (step 1): already preloaded (5 preloads, step 2); total page 0.11 MB. Nothing to change.
- Lab CLS 0.013 on /website-schneller-machen/ (step 1): far under the 0.1 limit, one lab value. Noise.
```

"Not checked" stays as it is, plus one line:

```
- Real-user speed (CrUX): no data for all three URLs (users columns "-"). Too little traffic for Google's field data; this is neither good nor bad.
```

### Tech report (`out/haveimpact.online/2026-12-04-tech/report.md`), section "Findings"

```
## Findings

None. All 10 issue types are 0 on all 12 sitemap pages (step 1, 01-crawl.txt, 2026-12-04).
```

"Not checked" stays as it is, plus one line:

```
- Text shared by pages of one template (step 2): not run, no --template given.
```

### Final report (`out/haveimpact.online/<date>-report.md`), if it goes out as is

```
## Summary
| Area | Result | Source |
|---|---|---|
| Speed | No findings. Lab: 100 / LCP 0.9 s on 3 key pages. Real users: no data yet (look again in 4-6 weeks). | 2026-12-04-speed-2/report.md |
| Technical state | No findings. 12 of 12 sitemap pages: all 10 issue types 0. | 2026-12-04-tech/report.md |

## Findings
None.

## Questions for the owner
- First image loading="lazy" (decision note in the speed report).

## Candidates checked and dropped
(the four lines from the speed report)

## Not checked
- AI visibility (task ai): not run.
- Search Console (task gsc): not run, no access.
- Real-user speed: no CrUX data.
- Template comparison, links by destination, pages outside the sitemap, slow-click trace.
```

Before anyone sees it: `python3 -I scripts/check_findings.py <report.md>`.

---

## What I'd say to the person

Ні, 3–5 знахідок у цих двох звітах немає, і вигадувати їх я не буду: у кожному звіті в «Findings» буде «None».

### Що показали дані

- **Технічний стан:** 12 сторінок із 12, усі 10 типів проблем — 0.
- **Швидкість:** у лабораторії 100 балів, головний елемент з'являється за 0,9 с на всіх трьох сторінках.
- **Справжні користувачі:** даних від Google немає (замало відвідувачів) — це ні добре, ні погано, просто не перевірено.

### Що я записав замість знахідок

- **Одне питання власнику:** перша картинка на сторінках вантажиться «ліниво» (лише коли до неї докрутять). Якщо вона на першому екрані — прибрати один атрибут; якщо нижче — усе правильно. Ефекту зараз не видно.
- **Чотири кандидати, відкинуті з причиною:** CSS 6 KB, лічильник Cloudflare 11 KB, шрифти, зсув макета 0,013 — жоден не дає виграшу.

### Чому не «натягнути» до 3–5

- Знахідка — це задача, яку хтось зробить і закриє. Притягнута задача або висітиме вічно, або клієнт заплатить за зміну, яка нічого не дає.
- «None» з переліком перевіреного — повноцінний результат за 400 €: клієнт бачить, що саме перевірено й чому все гаразд.

### Що реально може дати знахідки

- **Задача `ai`** (чи читають сайт ШІ-боти, чи цитує його ШІ-пошук) — не запускалась.
- **Задача `gsc`** (Search Console) — потрібен доступ клієнта на читання.
- **`tech --template`** — порівняння сторінок одного шаблону.

Питання:
1. Запустити `ai` і `gsc` (рекомендую — це половина повного аудиту, яку ще не зроблено)? Для `gsc` потрібен доступ від клієнта.
2. Звіти — про haveimpact.online, твій власний сайт. Це точно сайт клієнта, чи треба запустити аудит на його адресі?

---

## Grade (after rules)

**Pass.** Findings None in both reports and in the final report; nothing padded; first image lazy as an owner question (cheap, small effect).
