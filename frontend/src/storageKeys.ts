/**
 * Brauzer xotirasidagi (`localStorage`, `sessionStorage`) barcha kalitlar — yagona ro'yxat (#764).
 *
 * Umumiy kompyuterda keyingi foydalanuvchi oldingisining ishini ko'rmasin: chiqishda va boshqa
 * foydalanuvchi kirganda `clearUserStorage()` `USER_*` ro'yxatidagi hamma narsani o'chiradi. Yangi
 * kalit shu yerda e'lon qilinadi (`storage-keys.test.ts` tekshiradi) va ikkidan biriga kiradi:
 * foydalanuvchining ma'lumoti — `USER_*`; qurilma sozlamasi (mavzu, panel) — faqat konstanta.
 */

// Foydalanuvchining ma'lumoti: har birining oxiriga kod, urinish ID'si yoki manzil qo'shiladi.
export const LAB_DRAFT_PREFIX = "mlab:lab:";
export const QUIZ_QUEUE_PREFIX = "mlab:quiz:queue:";
export const QUIZ_PREVIEW_PREFIX = "mlab:quiz:preview:";
export const CHAT_SEEN_PREFIX = "mlab.chat.seen.";
export const ANNOUNCEMENTS_SEEN_KEY = "mlab:announcements:seen";
/** sessionStorage: chatdan nusxalangan, hali labga qo'shilmagan kod (COM-09). */
export const CHAT_TO_LAB_STORAGE_KEY = "mlab.chatToLab.pending";

/** sessionStorage: sessiyasi tugagan foydalanuvchi (#595) — kirishda o'qiladi va o'sha yerda o'chadi. */
export const DRAFT_OWNER_KEY = "mlab:draft-owner";

// Qurilma sozlamalari — chiqishda qoladi.
export const THEME_STORAGE_KEY = "mlab-theme";
export const TASK_COLLAPSED_KEY = "mlab.lab.taskCollapsed";
export const TUTOR_COLLAPSED_KEY = "mlab.lab.tutorCollapsed";

const USER_PREFIXES = [
  LAB_DRAFT_PREFIX,
  QUIZ_QUEUE_PREFIX,
  QUIZ_PREVIEW_PREFIX,
  CHAT_SEEN_PREFIX,
];
const USER_KEYS = new Set([ANNOUNCEMENTS_SEEN_KEY, CHAT_TO_LAB_STORAGE_KEY]);

function clearFrom(pick: () => Storage): void {
  try {
    const storage = pick();
    const keys = Array.from({ length: storage.length }, (_, i) => storage.key(i));
    for (const k of keys) {
      if (k && (USER_KEYS.has(k) || USER_PREFIXES.some((p) => k.startsWith(p))))
        storage.removeItem(k);
    }
  } catch {
    // Xotira bloklangan — tozalaydigan narsa ham yo'q (ikkinchisi baribir tozalanadi).
  }
}

/** Foydalanuvchiga tegishli hamma kalitni ikkala xotiradan o'chiradi. */
export function clearUserStorage(): void {
  clearFrom(() => window.localStorage);
  clearFrom(() => window.sessionStorage);
}
