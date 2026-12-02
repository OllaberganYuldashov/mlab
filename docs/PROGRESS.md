# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-02, run 2/2): main CI yashil (`main-guard` qizili — #272/#273/#275 soxta ogohlantirishlar, egasi yopadi). Backend 1139 passed (96,9%), frontend 218 (93,2%), e2e 69.
- Oxirgi yashil nuqta: `good-*` teglaridan eng yangisi (`git tag -l 'good-*' | tail -1`).
- Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167, #214); I4 — AI tutor (#228 → #229–#231), yakuni #233; UI — #245 → #262, #246, #247 → #248.
- Ish tartibi: Claude (tungi, bulut, `agent:claude`) + Gemini (egasining kompyuterida, Docker bilan, `agent:gemini`) — `AGENTS.md`.
- Oxirgi ishlar (2-dekabr): PR #210 (#203 compose) merge, UI-01 qarori, ikki agentli tartib (PR #264), audit soddalashtirishi; run 1/2 — #214 → PR #280 (`needs:owner`); run 2/2 — #276 CHANGELOG avtomatik (`scripts/changelog.py`), #277 → PR #281 (`needs:owner`, CLAUDE.md 13,5 K → 9,8 K).

## Keyingi task
- Claude: **#228** (AI provayder qatlami, effort:high), #278 (effort:high, needs:owner), #233, #211; #230 — #228 dan keyin, #167 — #269 dan keyin.
- Gemini (egasining kompyuterida, Docker bilan): **#269** (I3 uchidan-uchiga, `needs:docker`), **#245** (dizayn tokenlari), so'ng #262, #246, #247, #267, #268.

## Bloklar (egasining javobi yoki harakati kerak)
- `needs:owner` PR'lar: #280 (`ci.yml` — sandbox job), #281 (`CLAUDE.md`, `AGENTS.md`).
- #211 — runner qoldiq xavfi: A (tavsiya; audit ham A) yoki B.
- Server, domen va HTTPS — muddati noma'lum (deploy, smoke, tiklash sinovi shunga bog'liq).
- Sertifikatda universitet logotipi ruxsati (I5 gacha).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
