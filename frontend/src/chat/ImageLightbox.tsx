/** COM-04 (#368): chatdagi rasmni kattalashtirib ko'rish oynasi (Escape va WCAG AA). */
import { useEffect } from "react";
import { t } from "../i18n";

export default function ImageLightbox({
  src,
  alt,
  onClose,
}: {
  src: string;
  alt: string;
  onClose: () => void;
}) {
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div
      className="confirm-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={t("chat.lightboxTitle")}
        className="card chat-lightbox"
      >
        <div className="chat-lightbox-head">
          <span>{alt}</span>
          <button type="button" className="btn-secondary btn-sm" onClick={onClose}>
            {t("chat.lightboxClose")}
          </button>
        </div>
        <img src={src} alt={alt} className="chat-lightbox-img" />
      </div>
    </div>
  );
}
