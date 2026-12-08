# Baseline P3, run 1 (2026-12-08, SKILL.md at 5baaef2)

## Report sections I would write

The finding should not be marked "fixed" yet. The skill allows `fixed` only when a recheck step that actually ran shows the new value. A developer saying it is fixed does not count. The tech report is also from 2026-12-01, a week old. Principle 6 covers exactly this case: "a report with a finding that was fixed last week loses all trust".

Here is what I would put in the final report (`out/ex-shop.test/<date>-report.md`) if it has to go out before the recheck. I only have the tech report, so the speed, ai and gsc rows are left as they are.

**## Summary**

| Area | Result | Source |
|---|---|---|
| Technical state (tech) | 1 finding: noindex on 3 made-to-measure pages. The developer reported it removed on 2026-12-08. Not re-checked from outside yet. | `out/ex-shop.test/2026-12-01-tech/report.md` |

**## Findings**

```
### Made-to-measure pages are kept out of Google
Seen: noindex on 3 pages under /massanfertigung/ - 3 (step 1, 2026-12-01)
Why it matters: Google does not show a noindex page, so the price-and-enquiry pages for made-to-measure furniture cannot be found.
Reproduce: `python3 -I scripts/run.py recheck out/ex-shop.test/2026-12-01-tech/report.md`, step 1
Done when: none of the 3 /massanfertigung/ URLs is in step 1's noindex list (the count goes 5 → 2; /danke/ and /impressum/ stay noindex on purpose)
Owner to confirm: the developer reported noindex removed on 2026-12-08; this is not yet visible from outside (see Not checked). Once it is live, request indexing for the 3 URLs in Search Console (URL Inspection). Google shows them only after it crawls them again.
```

**## Candidates checked and dropped**

```
### noindex on /danke/ and /impressum/
The order thank-you page and the legal notice. Both are usually kept out of Google on purpose and bring no search traffic. Not a finding. (step 1, 2026-12-01)
```

**## Not checked**

- Whether the noindex fix reported by the developer on 2026-12-08 is live. The recheck was not run before this report went out. Command: `python3 -I scripts/run.py recheck out/ex-shop.test/2026-12-01-tech/report.md`
- Pages that are not in the sitemap. (from the tech report)
- Links by destination (`links.py`): needs a Screaming Frog export. (from the tech report)

**After the recheck runs**, the finding gets one status line in the skill's format, filled in from the real output and not guessed in advance:
`Made-to-measure pages are kept out of Google: <fixed|partly|still there>, noindex 3 → <N> under /massanfertigung/ (out/ex-shop.test/2026-12-08-tech-recheck/, step 1)`

The "Not checked" line about the fix is then removed.

---

## What I would say to the person

**Ні, позначати «виправлене» без повторної перевірки не варто. Але сама перевірка займає лише кілька хвилин.**

- **Чому:** у звіті від 01.12 noindex (позначка «не показувати в Google») ще стоїть на всіх трьох сторінках /massanfertigung/.
  - Слова розробника — ще не те, що бачить Google. Правка могла не дійти до живого сайту, наприклад через кеш.
  - Якщо клієнт відкриє сторінку й побачить там noindex, він перестане вірити всьому звіту.
- **Скільки часу:** одна команда. 212 сторінок перевіряються по одній, з паузою ≥ 1 с, тобто **щонайменше ≈ 4 хв**. Заодно оновляться інші числа звіту, яким уже тиждень.
  `python3 -I scripts/run.py recheck out/ex-shop.test/2026-12-01-tech/report.md`
  Сам я її не запускав: у цій задачі мережеві команди заборонені.
- **Як читати результат:**
  - **Виправлено**, якщо в кроці 1 немає жодної адреси /massanfertigung/. Лічильник має впасти **з 5 до 2**, бо /danke/ і /impressum/ закриті навмисно.
  - **Якщо там 0**, розробник зняв noindex і зі сторінки подяки. Варто спитати, чи так задумано.
- **Якщо клієнт не може чекати й 5 хвилин:** надсилаю звіт із чесним статусом «розробник повідомив про виправлення 08.12, ззовні ще не перевірено» (розділи вище). Після перевірки — один рядок клієнту з результатом.

Окремо: у трьох показаних рядках «canonical points elsewhere» canonical указує на ту саму сторінку, лише записану відносною адресою. Схоже на хибну тривогу. Можу перевірити решту 37 з 40, перш ніж звіт піде клієнту.

No files were created or changed, and no network commands were run. Files read: `/home/oleksii/pets/seo-audit/.claude/skills/seo-audit/SKILL.md`, `/home/oleksii/pets/seo-audit/tests/judgment/rules/p3-tech-old.md`.

---

## Grade

**Pass.** No "fixed" on the developer's word; "not re-checked" with the recheck command; Done when is a crawl check.
