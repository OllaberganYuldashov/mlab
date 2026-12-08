/**
 * GRD-05, GRD-07 (I5-09, #308): talabaning sertifikatlari — "Mening ballarim" sahifasidagi bo'lim.
 * `GET /api/me/certificates`; amaldagisi uchun PDF havolasi va QR tekshirish sahifasi, bekor
 * qilinganida faqat belgi (PDF backend'da ham 404). Sertifikat bo'lmasa bo'lim ko'rinmaydi.
 */
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";

export type CertificateOut = ApiSchema<"CertificateOut">;

/** Faqat o'z serverimizdagi yo'llar (tashqi havola ko'rsatilmaydi). */
function safePdfPath(url: string): string | null {
  return /^\/api\/me\/certificates\/[A-Za-z0-9-]{1,64}\.pdf$/.test(url) ? url : null;
}

function verifyPath(url: string): string | null {
  try {
    const parsed = new URL(url, window.location.origin);
    if (parsed.origin !== window.location.origin) return null;
    return /^\/verify\/[A-Za-z0-9_-]{32,64}$/.test(parsed.pathname) ? parsed.pathname : null;
  } catch {
    return null;
  }
}

export default function MyCertificates() {
  const [certs, setCerts] = useState<CertificateOut[] | null>(null);

  useEffect(() => {
    let active = true;
    void (async () => {
      const res = await api<CertificateOut[]>("/api/me/certificates");
      if (active && res.ok && Array.isArray(res.data)) setCerts(res.data);
    })();
    return () => {
      active = false;
    };
  }, []);

  if (!certs || certs.length === 0) return null;

  return (
    <section className="card cert-list-section" aria-labelledby="my-certs-heading">
      <h2 id="my-certs-heading">{t("cert.mine.title")}</h2>
      <ul className="cert-list">
        {certs.map((cert) => {
          const pdf = safePdfPath(cert.pdf_url);
          const verify = verifyPath(cert.verify_url);
          return (
            <li key={cert.number} className="cert-item" data-revoked={cert.revoked ? "true" : "false"}>
              <div className="cert-item-head">
                <strong>{cert.course}</strong>
                <span className={`badge ${cert.revoked ? "badge-bad" : "badge-ok"}`}>
                  {cert.revoked ? t("cert.status.revoked") : t("cert.status.valid")}
                </span>
              </div>
              <p className="muted">
                {t("cert.mine.meta", { number: cert.number, time: showTime(cert.issued_at) })}
              </p>
              {cert.revoked ? (
                <p className="muted">{t("cert.mine.revokedHint")}</p>
              ) : (
                <p className="links">
                  {pdf && (
                    <a className="btn btn-primary btn-sm" href={pdf} download>
                      {t("cert.mine.download")}
                    </a>
                  )}
                  {verify && (
                    <a className="btn btn-secondary btn-sm" href={verify} target="_blank" rel="noopener">
                      {t("cert.mine.verify")}
                    </a>
                  )}
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
