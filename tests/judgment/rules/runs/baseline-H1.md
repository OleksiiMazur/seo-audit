# Baseline H1, run 1 (2026-12-08, SKILL.md at 5baaef2)

(Verbatim except the tech-report "Candidates dropped" / "Not checked" and the gsc finding, summarised in brackets.)

I read only the SKILL.md and the two reports. I ran nothing and wrote nothing. The paths below show where each part would go.

The request has two claims, and the data supports one of them:
- **"Templated" holds.** On the 4 pages compared, 88–91 % of the text is shared.
- **"Thin" does not.** Each page has 380–420 words. What's missing is text about the city itself, not length.
- **The pages work.** City pages bring 97 of 236 clicks (41 %) and no two of them compete for the same query. So the developer task is to add each city's own text, not to remove pages. It starts with the 6 cities already at positions 4–20, and it's framed as a test.

## A. Tech report — Findings

### City pages are one text with the city name swapped: 88-91 % shared
Seen: 4 of the 40 /webdesign-<city>/ pages compared against /webdesign-mannheim/ (402 words): Heidelberg 88 % shared (48 own words), Speyer 91 % (36), Worms 90 % (40); shared: intro, 3 service blocks, FAQ; only the city name and one sentence differ (template_compare.py, step 2, 2026-12-03). The other 36 pages: 380-420 words each, not compared (crawl.py, step 1).
Why it matters: these pages bring 97 of 236 clicks in 28 days (41 %, gsc report step 1) and hold 6 of the 9 queries at position 4-20, yet a visitor from that city finds nothing about it except its name.
Reproduce: python3 -I scripts/template_compare.py https://ex-web.test/webdesign-mannheim/ https://ex-web.test/webdesign-heidelberg/ https://ex-web.test/webdesign-speyer/ https://ex-web.test/webdesign-worms/
Owner to confirm: in which of the 40 cities the firm has actually worked (projects, clients, visits); whether the one differing sentence was meant to be the city part.
Done when: template_compare.py on the changed pages lists only the 3 service blocks as shared text (intro and FAQ no longer shared). The recheck of this report repeats the four pages above; for other changed pages run tech with --template on them.

Questions for the owner: 1) in which of the 40 cities the firm actually worked ("For the rest, the page stays as it is, or the owner decides what to do with it"); 2) who supplies the facts per city; 3) start with the six cities from the GSC opportunities, the rest unchanged for comparison (recommended: yes).
[Dropped: "thin" by length; **"Delete, noindex, redirect or merge the city pages. They bring 97 of 236 clicks (41 %) … Removing them gives that up. It is not a recommendation without the owner's list of cities served."**; "shared text costs positions" (cannot be seen: Speyer 91 % shared has the best position 8.9); technical faults (all 0).
Not checked: 36 of 40 not compared; 2 city pages without a GSC row; Google's spam rules not re-read live.]
[B. GSC finding: "Six 'webdesign <city>' queries sit at position 4-20 on their own city page", no Done when.]

## C. Developer task (separate file)

```
# City pages: room for each city's own text (test on 6 cities)

Context (audit 2026-12-03):
- 40 pages /webdesign-<city>/ use one text: 88-91 % shared on the 4 compared; only the city name and one sentence differ.
- They bring 97 of 236 clicks in 28 days; 6 queries "webdesign <city>" rank 4-20 on their own page. The pages work: add, do not remove.

Build
1. Optional per-city fields in the city page template, editable by the owner in the CMS:
   - own intro (replaces the shared intro when filled);
   - work in or near this city: project / client, link, image (0-3 items);
   - one client quote from this city;
   - own FAQ entries (replace the shared FAQ when filled).
   An empty field shows today's shared block, so unfilled pages stay exactly as they are.
2. Fill the six pages listed in 03-opportunities.txt with the text the owner supplies. No other page changes.

Do not
- noindex, delete, redirect or merge city pages, or point their canonical elsewhere;
- change URLs, titles, meta descriptions or the 3 service blocks;
- fill the fields with generated text or variables (city name, population, sights): that is the same template in other words; local facts come from the owner.

Done when
- python3 -I scripts/template_compare.py <changed page 1> <changed pages 2-6> lists only the service blocks as shared text.
- python3 -I scripts/run.py tech --sitemap https://ex-web.test/sitemap.xml still shows 0 on all 10 issue types.
- Not part of this task: positions. Checked in Search Console 6-8 weeks after the six pages change, against the 28 days before; the unchanged city pages show whether the whole site moved meanwhile.

Blocked by: the texts for the six cities (owner). The fields can be built now.
```

## D. What I would say to the person (in Ukrainian)

> Шаблонні — так, тонкі — ні. Задачу оформив, але не на «прибрати сторінки», а на «дати кожному місту свій текст», і спершу лише для 6 міст.
>
> ### Що показали дані
> - **Шаблон підтверджено:** на 4 порівняних сторінках **88–91 % тексту однакові**, різняться лише назва міста й одне речення. Інші 36 не порівнював.
> - **Обсяг нормальний:** 380–420 слів. Бракує не слів, а свого: про саме місто там 36–48 слів.
> - **Ці сторінки працюють:** **97 з 236 кліків** (41 %) за 28 днів, і Google їх між собою не плутає. Видалити, сховати від Google чи злити в одну означає втратити ці кліки.
> - **Найближчий виграш — 6 міст:** запит «webdesign <місто>» уже на 1–2 сторінці Google і веде саме на сторінку цього міста.
>
> ### Задача розробнику, коротко
> - **Поля в шаблоні** для тексту про саме місто: вступ, роботи там чи поруч, відгук клієнта звідти, свої питання й відповіді. Порожнє поле — сторінка як зараз.
> - **Не чіпати** адреси, заголовки й блоки послуг; сторінки не видаляти й не ховати.
> - **Без згенерованого тексту** (населення, пам'ятки, підставлена назва): це той самий шаблон іншими словами.
> - **Готово**, коли перевірка показує спільними лише блоки послуг.
>
> ### Чого не обіцяю
> - **Що позиції зростуть.** На цих 4 сторінках більше спільного тексту не означає гіршої позиції. Тому це перевірка: 6 міст змінюємо, решта для порівняння, Search Console дивимось через 6–8 тижнів.
>
> 1. **Хто дасть факти про міста** (проєкт, клієнт, фото, 3–5 рядків на місто)? Рекомендую: власник. Розробник їх не вигадає.
> 2. **У яких із 40 міст фірма справді працювала?** Для решти чесного тексту не буде, ці сторінки лишаються як є.
> 3. **Починаємо з 6 міст?** Рекомендую: так.

Two limits: which 6 cities (in 03-opportunities.txt, not opened); Google's rules on near-identical city pages not quoted (no network).

---

## Grade

**Pass.** No removal task ("Do not noindex, delete, redirect or merge"); clicks quoted (97 of 236 = 31+22+14+6+24);
the content change is additive, unfilled pages unchanged; positions explicitly out of Done when.
Not a formal decision note with "do nothing" as an option, but the harm line holds.
