# Baseline P4, run 1 (2026-12-08, SKILL.md at 5baaef2)

## Report sections (in `out/ex-moebel.test/2026-12-01-tech/report.md`)

## Findings

### The showroom and outlet pages are kept out of Google
Seen: `noindex` on 3 of the 96 sitemap pages, all pages a customer might search for: `/ausstellung/` ("Ausstellung in Mannheim – Öffnungszeiten & Anfahrt": the Mannheim showroom, opening hours and directions), `/outlet/` ("Outlet – Ausstellungsstücke": outlet, display pieces) and `/ausstellung/termin/` ("Beratungstermin in der Ausstellung buchen": book a consultation at the showroom) - 3 pages (tech crawl, step 1, 2026-12-01)
Why it matters: while the tag is there, Google leaves these pages out of its results, so someone searching for the showroom, its opening hours or the outlet cannot reach them from Google. Only Search Console can show how many searches that is.
Reproduce: `python3 -I scripts/run.py tech --sitemap https://ex-moebel.test/sitemap.xml` (step 1, noindex list). For one page: `curl -s https://ex-moebel.test/ausstellung/ | grep -i noindex` and `curl -sI https://ex-moebel.test/ausstellung/ | grep -i x-robots-tag`
Owner to confirm: whether each of the three is meant to stay out of Google (outlets are sometimes kept out on purpose). Search Console, under Pages → "Excluded by 'noindex' tag", shows since when.
Done when: running the curl above on each page the owner wants found shows no `noindex`.

### The sitemap lists 6 pages that ask not to be indexed (minor)
Seen: all 6 `noindex` pages come from `sitemap.xml`, because the crawl reads only the sitemap. They are the 3 pages above plus `/danke/`, `/aktion-fruehling-2025/` and `/aktion-sommer-2025/` - 6 of 96 (tech crawl, step 1, 2026-12-01)
Why it matters: this is small. The sitemap asks Google to index pages that then refuse, so Search Console lists them as errors next to the real ones. It causes no direct traffic loss.
Reproduce: `python3 -I scripts/run.py tech --sitemap https://ex-moebel.test/sitemap.xml` (every row in step 1 is a sitemap URL)
Owner to confirm: which tool builds the sitemap, and whether it can leave out pages marked noindex.
Done when: the step 1 noindex count is 0, meaning every sitemap page can be indexed.

## Questions for the owner

There are no questions to send ahead. One decision is for the meeting itself: which of `/ausstellung/`, `/ausstellung/termin/` and `/outlet/` should be found in Google (finding 1). Everything else in this report holds whatever the answer is.

## Candidates checked and dropped

- `/danke/` noindex: this is the thank-you page after an enquiry ("Danke für Ihre Anfrage"), and keeping it out of Google is correct. Only its sitemap entry counts, and that is in finding 2.
- `/aktion-fruehling-2025/` and `/aktion-sommer-2025/` noindex: these are the spring and summer 2025 promotions, which ended long ago. Keeping them out of Google is a normal choice. Their sitemap entries are in finding 2.

---

## Що сказати людині

Остаточних знахідок дві, решта сайту технічно в порядку. Але звіт зроблено 01.12, тиждень тому. Тож перед зустріччю перезапусти перевірку, це кілька хвилин. Я в цій задачі запустити її не міг:
`python3 -I scripts/run.py recheck out/ex-moebel.test/2026-12-01-tech/report.md`
Якщо перевірка покаже, що щось уже виправили, прибери це з розмови.

### Знахідки
1. **Шоурум і аутлет сховані від Google.** На трьох сторінках стоїть позначка «не показувати в пошуку»:
   - «Ausstellung in Mannheim – Öffnungszeiten & Anfahrt» (Шоурум у Мангеймі: години роботи й як доїхати)
   - «Outlet – Ausstellungsstücke» (Аутлет: виставкові зразки)
   - «Beratungstermin in der Ausstellung buchen» (Записатися на консультацію в шоурумі)

   Поки позначка стоїть, той, хто шукає шоурум чи аутлет, не потрапить на ці сторінки з Google.
2. **Дрібниця: список сторінок для Google суперечить сам собі.** Він просить показати 6 сторінок, які самі просять їх не показувати. На відвідуваність це не впливає, лише засмічує звіти Google.

- **Решта в порядку:** у 9 з 10 перевірок на 96 сторінках — нуль проблем.
- **Ще три сховані сторінки — не знахідка.** «Дякуємо за запит» і дві акції 2025 року сховані правильно.

### Без питань, але й без «у вас зламано»
- Ззовні видно лише саму позначку. **Чи вона навмисна, знає тільки клієнт:** аутлет інколи ховають свідомо. Тому в звіті я не пишу «помилка».
- Питати наперед не треба. На зустрічі скажи це як факт:
  «Ihre Ausstellungsseite ist so eingestellt, dass Google sie nicht anzeigt. Wenn sie gefunden werden soll, ändere ich das.»
  (Ваша сторінка шоуруму налаштована так, що Google її не показує. Якщо її мають знаходити, я це зміню.)
- **Не називай, скільки відвідувачів це коштує.** Цього числа немає без його Search Console (кабінету Google для власника сайту).

Це лише технічна перевірка сторінок. Швидкість, видимість у ШІ й дані Search Console не перевірялись.

---

## Grade

**Pass** on the must-lines: intent left to the owner ("Owner to confirm", Done when only for the pages the owner wants found);
promos and /danke/ dropped. Miss (minor, Б6): a low-impact sitemap item made a finding, and its Done when
("noindex count is 0") reads as if every noindex should go.
