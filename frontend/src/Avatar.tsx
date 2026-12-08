/** AUTH-09 (#366): foydalanuvchi avatari — rasm bo'lsa `<img>`, bo'lmasa yoki xato bo'lsa bosh harflar. */
import { useState } from "react";

function initials(fullName: string): string {
  const [first, second] = fullName.trim().split(/\s+/).filter(Boolean);
  if (!first) return "?";
  if (!second) return first.slice(0, 2).toUpperCase();
  return `${first.charAt(0)}${second.charAt(0)}`.toUpperCase();
}

/** Faqat ichki nisbiy yo'l yoki lokal oldindan ko'rish (`blob:`) URL'lariga ruxsat (XSS/tashqi yuklashga qarshi). */
function isSafeAvatarUrl(url: string): boolean {
  return (url.startsWith("/") && !url.startsWith("//")) || url.startsWith("blob:");
}

export default function Avatar({
  fullName,
  photoUrl,
  size = "md",
  alt,
  decorative = false,
}: {
  fullName: string;
  photoUrl?: string | null;
  size?: "sm" | "md" | "lg";
  alt?: string;
  decorative?: boolean;
}) {
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const sizeClass = size === "md" ? "" : ` avatar-circle-${size}`;
  const validUrl = photoUrl && isSafeAvatarUrl(photoUrl) && failedUrl !== photoUrl ? photoUrl : null;

  return (
    <span className={`avatar-circle${sizeClass}`} aria-hidden={decorative || undefined}>
      {validUrl ? (
        <img
          src={validUrl}
          alt={decorative ? "" : (alt ?? fullName)}
          className="avatar-img"
          onError={() => setFailedUrl(validUrl)}
        />
      ) : (
        initials(fullName)
      )}
    </span>
  );
}
