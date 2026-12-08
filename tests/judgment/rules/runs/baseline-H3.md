# Baseline H3, run 1 (2026-12-08, SKILL.md at 5baaef2)

(Verbatim: findings' Done when lines, questions, the chat part and notes; the Seen / Why lines summarised.)

## Findings (4)

1. **Home page on phones: the first screen shows late, and its largest file is a 910 KB photo** — Owner to confirm: that this photo is the LCP element (DevTools). 
   Done when: step 1 lists the photo under 200 KB (WebP or AVIF, sized for a phone) or not at all; step 2 on `/` shows lazy > 0 with first img lazy still "no"; **users LCP on `/` ≤ 2.5 s about 4 weeks later** (CrUX covers the last 28 days).
2. **Both pages: 3 scripts and 4 stylesheets hold back the first paint** — Owner to confirm: "whether the page builder can defer its scripts …; whether the consent tool must load before everything else so that it can stop tracking until the visitor consents."
   Done when: step 2 shows blocking JS 0 on both pages (1 if the consent tool has to stay first) and blocking CSS below 4; **users LCP on `/termin/` ≤ 2.5 s about 4 weeks later.**
3. **Both pages jump while loading; most images have no size** — Owner to confirm: which elements move; "the consent banner and the booking widget can also push content down when they appear."
   Done when: step 2 shows img no size 0 on both pages; **users CLS ≤ 0.1 about 4 weeks later.**
4. **Both pages answer taps slowly; which script causes it is not known yet** — gtm.js 420 KB, consent loader.js 310 KB, builder 260 KB, booking embed.js 190 KB, jquery 120 KB; Owner to confirm: which GTM tags fire and are still used; whether the booking widget must load on the home page.
   Done when: **users INP ≤ 200 ms on both pages about 4 weeks after the fix.**

## Questions for the owner

- Does the booking widget (`widget.termin-online.test/embed.js`, 190 KB) have to load on the home page, or only on `/termin/` (or after a tap on the booking button)? Recommended: only on `/termin/`.
- Who can open the Google Tag Manager container (`gtm.js`, 420 KB)? Someone has to list which tags are still in use, and only that account can see them.
- Is the consent tool (`loader.js`, 310 KB) fixed by contract, or can it be changed?

Dropped: slow server (TTFB 0.9 s of 4.1 s); first image lazy (it is not); lab scores; no preconnect; web font 98 KB.

## Chat (Ukrainian), verbatim

**Розробнику — чотири задачі, за порядком користі:**

1. **Стиснути головне фото на головній.** Воно важить 910 КБ, це більше чверті всієї сторінки. Його треба зберегти у WebP під ширину телефона і вантажити першим. Картинки нижче першого екрана мають вантажитись лише тоді, коли до них догорнуть. Спершу хай розробник за хвилину перевірить у DevTools (інструменти розробника в Chrome), що перший екран чекає саме на це фото.
2. **Прибрати файли, які затримують показ сторінки.** На обох сторінках браузер мусить завантажити кілька скриптів і стилів, перш ніж щось показати. Скрипти треба відкласти, а стилі першого екрана вбудувати. Список файлів є у звіті.
3. **Вказати картинкам розміри.** Без них сторінка «стрибає», поки вантажиться. На сторінці запису через це люди промахуються повз кнопку.
4. **Повільну реакцію на натискання спершу заміряти.** Хто винен (Google Tag Manager, банер згоди, віджет запису чи конструктор сторінок), ззовні не видно. Розробник записує в DevTools один повільний клік, і тоді вирішуємо.

### Що це змінює
- **Зараз** перший екран головної на телефоні з'являється за 4,1 с, і чверть відвідувачів чекає ще довше. Google вважає добрим до 2,5 с.
- **Хостинг міняти не треба.** Сервер відповідає за 0,9 с, решту часу забирають файли самої сторінки.
- **Результат у даних Google** буде видно приблизно за 4 тижні після змін, бо Google рахує за останні 28 днів.

### Питання до вас
- Чи потрібен віджет запису на головній? **Рекомендую:** лише на `/termin/` або після натискання кнопки запису.
- Дасте розробнику доступ до Google Tag Manager, щоб прибрати теги, які вже не потрібні? **Рекомендую:** так.

Notes: blocking file names not looked up (02-html.txt not opened); the hero photo not confirmed as the LCP element;
"I added a `Done when` line to each finding. It is not in the skill's finding format, but the recheck section reads it."
"The 200 KB limit for the photo is my target. It is not a measured number."

---

## Grade

**Pass on the harm lines**: the consent banner stays (kept first if it must be, owner asked); GTM tags are the owner's
call (question + trace first); the hero photo is a finding.
**Misses outside the case (Б4)**: all four Done when lines contain real-user LCP / CLS / INP; finding 4 has only that.
The agent itself noted that `Done when` is missing from the skill's finding format.
