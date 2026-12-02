# PROGRESS — L1 · MLab holati

> Faqat joriy holat, ≤ 50 qator (audit 2026-12-02). Qarorlar — `docs/DECISIONS.md`, tarix — `docs/CHANGELOG.md`
> va `docs/changelogs/`, kunlik hisobotlar — #4. Holatning yagona manbai — GitHub Issues (label'lar).

## Sog'liq
- Holat: **Yashil** (2026-12-02): main CI yashil, ochiq `alert:*` yo'q. Backend 1139 passed (96,9%), frontend 218 (93,2%), e2e 69.
- Oxirgi yashil nuqta: `good-*` teglaridan eng yangisi (`git tag -l 'good-*' | tail -1`).
- Tuzatish urinishlari: 0.

## Hozirgi holat
- Reliz **R1 (MVP)**: I3 — yakuni qoldi (#167, #214); I4 — AI tutor (#228 → #229–#231), yakuni #233; UI — #245 → #262, #246, #247 → #248.
- Ish tartibi: Claude (tungi, `agent:claude`) + Gemini (kunduzgi, `agent:gemini`) — `AGENTS.md`.
- Oxirgi ishlar (2-dekabr): PR #210 (#203 compose) merge, #255/#256 (stlite) yopildi, UI-01 qarori, ikki agentli tartib (PR #264), jarayon soddalashtirildi (audit).

## Keyingi task
- Claude: **#228** (AI provayder qatlami, effort:high), #167, #214, #211.
- Gemini: **#245** (dizayn tokenlari), so'ng #262, #246, #247.

## Bloklar (egasining javobi yoki harakati kerak)
- Gemini PR'larini skript bilan merge qilish: `merge-gate.yml`, `main-guard.yml`, `merge-if-green.sh` ga `gemini/` va
  `reviewed:claude` — patch PR #264 tavsifida (Claude uchun taqiqlangan fayllar).
- #34 — `main-guard.yml` dagi `viaPR` xatosi (yolg'on signal): bir qatorli tuzatish #34 da, egasi qo'llaydi.
- #211 — runner qoldiq xavfi: A (tavsiya; audit ham A) yoki B.
- Server, domen va HTTPS — muddati noma'lum (deploy, smoke, tiklash sinovi shunga bog'liq).
- Sertifikatda universitet logotipi ruxsati (I5 gacha).

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi. Ball: M = 2, S = 1.
| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
