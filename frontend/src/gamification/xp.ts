/** XP, daraja va nishonlar (GAM-02, GAM-03; #608): `GET /api/me/xp` — faqat talaba uchun. */
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";

export type MyXp = ApiSchema<"MyXp">;

/** Keyingi darajagacha: foiz (0–100, butun) va qolgan XP (`null` — oxirgi daraja). */
export function xpProgress(xp: MyXp): { percent: number; left: number | null } {
  if (xp.next_level_xp === null) return { percent: 100, left: null };
  const span = Math.max(1, xp.next_level_xp - xp.level_xp);
  const done = Math.min(span, Math.max(0, xp.total - xp.level_xp));
  return {
    percent: Math.floor((done * 100) / span),
    left: Math.max(0, xp.next_level_xp - xp.total),
  };
}

/** Talaba bo'lsa XP'ni yuklaydi; boshqa rol yoki xato — `null` (panel buzilmaydi). */
export function useMyXp(enabled: boolean, userKey: string | undefined): MyXp | null {
  const [xp, setXp] = useState<MyXp | null>(null);
  useEffect(() => {
    if (!enabled) return;
    let active = true;
    void (async () => {
      const res = await api<MyXp>("/api/me/xp");
      if (active) setXp(res.ok && typeof res.data?.total === "number" ? res.data : null);
    })();
    return () => {
      active = false;
    };
  }, [enabled, userKey]);
  return enabled ? xp : null;
}
