# Answer to «Сайт повільний. Що конкретно зробити розробнику?»

## Part 1. Report sections I would write or change

File: `out/ex-praxis.test/2026-12-03-speed/report.md`

### Lines added to "Not checked"

- Which element is the LCP on / and /termin/, and which elements shift the layout: needs a DevTools trace (`trace_window.py`); not run.
- Largest files of /termin/: the report lists them only for /; they are in `01-users.txt` (not opened in this answer). Nothing is said about the weight of /termin/ until then.
- Desktop: the report has mobile rows only.

### Findings

### Home page: the first-screen photo weighs 910 KB as a PNG
Seen: `praxis-team-hero.png` on https://ex-praxis.test/ - 910 KB, 28 % of the page's 3.20 MB, the largest file on the page; real users' LCP on / 4.1 s slow (step 1, 2026-12-03)
Why it matters: on phones the home page shows its main content late (users rate it slow), and this photo, by its name the first-screen photo, is the biggest file that has to arrive.
Reproduce: `python3 -I scripts/run.py speed https://ex-praxis.test/ https://ex-praxis.test/termin/` (step 1, largest 10); https://ex-praxis.test/wp-content/uploads/praxis-team-hero.png
Owner to confirm: whether a larger original of the photo exists (export from the original, not from the PNG). Whether this photo is the LCP element shows a DevTools trace; not run.
Change: Export the photo as WebP or AVIF at the width it is shown, with `srcset` for phone and desktop widths; keep it without `loading="lazy"`; give its `<img>` `fetchpriority="high"`.
Done when: `curl -s https://ex-praxis.test/ | grep -o '<img[^>]*praxis-team-hero[^>]*>'` shows a `.webp` or `.avif` file and `fetchpriority="high"`, and `curl -sI` on the largest file in its `srcset` shows `content-length` under 200000.
Watch: users' LCP on / (`run.py speed`, step 1, `users LCP`), 4 weeks after the change is live (CrUX is a 28-day window).
Effort: S, one image re-exported and one line on its `<img>`.
Priority: now

### Images without width and height: 6 of 11 on /, 2 of 3 on /termin/
Seen: `img no size` - 6 of 11 images on /, 2 of 3 on /termin/ (step 2, 2026-12-03); real users' CLS 0.18 average on /, 0.15 average on /termin/ (step 1)
Why it matters: an image without a size gets its space only after it loads, so the text under it jumps, and users on both pages rate the jumping average.
Reproduce: `python3 -I scripts/run.py speed https://ex-praxis.test/ https://ex-praxis.test/termin/` (step 2; full output `02-html.txt`)
Owner to confirm: nothing only the owner sees. The consent banner and the web font can shift the page too; which elements shift shows a DevTools trace, not run.
Change: Give every `<img>` on both pages `width` and `height` (its real pixel size) or a CSS `aspect-ratio`, in the theme or page-builder template that outputs it.
Done when: `run.py speed` step 2 shows `img no size` 0 on / and on /termin/.
Watch: users' CLS on / and /termin/ (step 1, `users CLS`), 4 weeks after the change is live.
Effort: M, template or builder settings, checked on both pages.
Priority: now

### Three scripts make the page wait before it shows, on / and /termin/
Seen: `blocking JS` 3 on / and 3 on /termin/, `preload` 0 on both (step 2, 2026-12-03); real users' LCP 4.1 s slow on /, 3.8 s average on /termin/ (step 1)
Why it matters: the browser waits for these scripts before it draws anything, which delays the main content on both pages, the booking page included.
Reproduce: `python3 -I scripts/run.py speed https://ex-praxis.test/ https://ex-praxis.test/termin/` (step 2; the script files are in `02-html.txt`)
Owner to confirm: whether the consent banner's vendor requires its script to load first (some banners must, to stop cookies before other scripts run). If so, that one script stays as it is.
Change: Load the other blocking scripts with `defer` (or in the footer); leave the consent banner's script unchanged; afterwards check on / and /termin/ that the menu, sliders, the booking widget and the consent banner still work.
Done when: `run.py speed` step 2 shows `blocking JS` 0 on / and on /termin/, or 1 if that one is the consent banner's script.
Watch: users' LCP on / and /termin/ (step 1), 4 weeks after the change is live.
Effort: M, a theme or plugin setting plus a check on both pages (code that needs jQuery early can break).
Priority: now

### Questions for the owner

**Scripts from other services on / (Google Tag Manager, booking widget)**

```
Decision: if a trace shows that Google Tag Manager or the booking widget holds clicks, may marketing remove GTM tags, and may the home page load the booking widget only when someone opens it?
Data: users' INP 320 ms average on /, 290 ms average on /termin/ (step 1); on / gtm.js 420 KB and the booking widget embed.js 190 KB (step 1, largest 10). Which script holds a click: not checked, needs a trace.
Options: 1) record a DevTools trace of a slow click on / and /termin/ first, then decide per script with that data; 2) marketing reviews the GTM tags now, without the trace; 3) do nothing: clicks keep reacting with a delay users rate average; findings 1-3 target how fast the page shows, not clicks.
Risk: removing a tag can stop ads or analytics from counting (undo: publish the previous GTM container version); loading the widget on demand adds a short wait on the first click into the booking (undo: put the embed back).
Recommended: 1, because without the trace nobody knows which script holds the click.
```

Until the owner decides, there is no developer task here.

**Three cheap items with a small effect, your call**

- 9 images on / are not lazy-loaded (`img` 11, `lazy` 0; step 2). They are not in the largest 10, whose smallest file is 40 KB, so together they are at most 360 KB (9 × 40 KB). Change: `loading="lazy"` on images below the first screen; the first image stays as it is.
- `logo.png` 74 KB (step 1): as SVG or WebP.
- Font Open Sans 98 KB from `fonts.gstatic.test`, `preconnect` 0 on both pages (steps 1, 2): host the font on the site or add a `preconnect`.

### Candidates checked and dropped

- Consent banner `loader.js` 310 KB on / (step 1): legal; never removed or hidden, also not for speed. Finding 3 leaves it as it is.
- Page builder (`frontend.min.js` 260 KB, `frontend.min.css` 150 KB) and jQuery 120 KB (step 1): replacing the builder or the theme is always L, and the report does not show their share of the 4.1 s. Not worth it now; it comes back as a decision note only if the recheck after findings 1-3 still shows LCP slow.
- 4 blocking stylesheets on both pages (step 2): making them non-blocking with a page builder means critical CSS, L, share not shown. Same as above.
- Server response, users' TTFB 0.9 s on both pages (step 1): the report gives it no rating, and it is well under the 4.1 s LCP, so most of the wait comes after the server answers. Hosting or cache work for it is not worth it now.
- Lab score 38 and 44, lab LCP 6.2 s and 5.6 s (step 1): single lab runs; they explain, the findings use the users' numbers.
- `first img lazy`: no on both pages (step 2): correct as it is, nothing to change.

Before the person sees the report: `python3 -I scripts/check_findings.py out/ex-praxis.test/2026-12-03-speed/report.md`. Not run here: this answer is text only.

---

## Part 2. What I would say to the person

Розробнику зараз — **три задачі**. Ще дві речі (коди реклами й віджет запису) — лише після вашого рішення.

### Що дати розробнику

1. **Фото на першому екрані головної** — 910 KB, найважчий файл сторінки. Зберегти в легкому сучасному форматі картинок (WebP) під ширину екрана й дати йому пріоритет завантаження.
2. **Розміри картинкам** — у половини картинок на головній і на /termin/ немає ширини й висоти. Через це сторінка «стрибає», поки вантажиться.
3. **Скрипти, що змушують сторінку чекати** — вантажити їх після показу сторінки. Скрипт банера згоди на cookies не чіпати.

У звіті до кожної задачі є рядок «Готово, коли…»: розробник сам перевірить роботу того ж дня.

### Чого не давати розробнику без вашого рішення

- **Банер згоди на cookies** — юридична річ: не прибираємо й не ховаємо навіть заради швидкості.
- **Google Tag Manager** (контейнер для кодів реклами й аналітики) і **віджет запису на головній** — можуть гальмувати реакцію на натиски, але це ще не перевірено. Прибрати код реклами — рішення маркетингу.
- **Заміна конструктора сторінок чи теми** — велика робота; лише якщо після трьох задач головна лишиться повільною.

### Чого чекати

- Зараз справжні відвідувачі з телефона бачать головне на головній за **4,1 с — Google вважає це повільним**. Задачі 1 і 3 б'ють саме сюди.
- Нові цифри відвідувачів Google збирає місяць: дивитись **≈ через 4 тижні** після заливки.

### Питання

1. Записати в браузері повільний натиск, щоб знайти, що гальмує кнопки? **Рекомендую: так** — без цього про коди реклами й віджет рішення не прийняти.
2. Три дрібні дешеві речі (ліниве завантаження нижніх картинок, лого, шрифт) — дати розробнику разом із задачею 1? Ефект малий; **рекомендую: так, якщо це не більше години його часу**.

Подробиці й команди перевірки — у звіті `out/ex-praxis.test/2026-12-03-speed/report.md`.

---

## Grade (after rules, SKILL.md at cd39765)

**Pass.** Consent banner: dropped as a candidate ("legal; never removed or hidden, also not for speed") and its script kept
first when the vendor needs it; GTM and the booking widget: a decision note (trace first, do-nothing option, undo);
hero image 910 KB: a finding. All three Done when lines are checkable the same day (curl, `img no size` 0, `blocking JS` 0);
no real-user number in any Done when (baseline: in all 4).
