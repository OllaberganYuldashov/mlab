/** #575 (ADM-05): server va brauzer soati farqi shundan oshsa — ogohlantirish (oynalar, test taymeri). */
export const CLOCK_SKEW_WARN_SECONDS = 60;

/** Server vaqti minus brauzer vaqti, soniyada (tarmoq kechikishi ~soniyadan kam — e'tiborsiz). */
export function clockSkewSeconds(serverIso: string, clientMs: number): number {
  return Math.round((Date.parse(serverIso) - clientMs) / 1000);
}
