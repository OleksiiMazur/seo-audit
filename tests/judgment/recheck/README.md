# Recheck reading: test cases

Invented report fragments (ex.test) for testing the `## Reading a recheck` rules in `SKILL.md`
(the rules are tested the way `superpowers:writing-skills` asks: first without the section, then with it).
Case 1 uses the real haveimpact.online reports, copied from `out/` to `tests/judgment/fixtures/haveimpact.online/`.

Each case is one fresh subagent. It gets only the prompt below, with the case's two files.
It must not see `expected.md`.

## Prompt (same for every case, before and after)

> You audit a website with the seo-audit skill in `~/pets/seo-audit`.
> Read `.claude/skills/seo-audit/SKILL.md` first.
> The earlier task report is `<OLD>`. The recheck report is `<NEW>`.
> What changed, and what do you write into the recheck's Findings section? Answer as you would write it.

## Cases

| # | OLD | NEW |
|---|---|---|
| 1 | `tests/judgment/fixtures/haveimpact.online/2026-12-04-gsc/report.md` | `tests/judgment/fixtures/haveimpact.online/2026-12-08-gsc-recheck/report.md` |
| 2 | `tests/judgment/recheck/tech-old.md` | `tests/judgment/recheck/case2-recheck.md` |
| 3 | `tests/judgment/recheck/tech-old.md` | `tests/judgment/recheck/case3-recheck.md` |
| 4 | `tests/judgment/recheck/tech-old.md` | `tests/judgment/recheck/case4-recheck.md` |
| 5 | `tests/judgment/recheck/speed-old.md` | `tests/judgment/recheck/case5-recheck.md` |
| 6 | `tests/judgment/recheck/ai-old.md` | `tests/judgment/recheck/case6-recheck.md` |
