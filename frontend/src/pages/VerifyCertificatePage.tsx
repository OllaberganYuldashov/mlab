/**
 * GRD-06 (I5-09, #308): ochiq sertifikat tekshirish sahifasi — QR havolasi `/verify/<token>`.
 * Kirish talab qilinmaydi. `GET /api/certificates/verify/{token}`: haqiqiy / bekor qilingan /
 * topilmadi. Noto'g'ri shakldagi kalit serverga yuborilmaydi (backend ham shunday rad etadi).
 */
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { Link } from "../Link";

export type CertificateVerifyOut = ApiSchema<"CertificateVerifyOut">;

export const VERIFY_TOKEN_RE = /^[A-Za-z0-9_-]{32,64}$/;

type State =
  | { kind: "loading" }
  | { kind: "found"; data: CertificateVerifyOut }
  | { kind: "not_found" }
  | { kind: "too_many" }
  | { kind: "error" };

async function load(token: string): Promise<State> {
  if (!VERIFY_TOKEN_RE.test(token)) return { kind: "not_found" };
  const res = await api<CertificateVerifyOut>(
    `/api/certificates/verify/${encodeURIComponent(token)}`,
  );
  if (res.ok && res.data && (res.data.status === "valid" || res.data.status === "revoked")) {
    return { kind: "found", data: res.data };
  }
  if (res.status === 404) return { kind: "not_found" };
  if (res.status === 429) return { kind: "too_many" };
  return { kind: "error" };
}

export default function VerifyCertificatePage({ token }: { token: string }) {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let active = true;
    void load(token).then((next) => {
      if (active) setState(next);
    });
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <main id="main" tabIndex={-1} className="app">
      <div className="card cert-verify-card">
        <h1>{t("cert.verify.title")}</h1>
        {state.kind === "loading" && <p role="status">{t("common.loading")}</p>}
        {state.kind === "found" && <Result data={state.data} />}
        {state.kind === "not_found" && (
          <p role="alert" className="alert alert-error">
            {t("cert.verify.notFound")}
          </p>
        )}
        {state.kind === "too_many" && (
          <p role="alert" className="alert alert-error">
            {t("cert.verify.tooMany")}
          </p>
        )}
        {state.kind === "error" && (
          <p role="alert" className="alert alert-error">
            {t("cert.verify.error")}
          </p>
        )}
        <p className="links">
          <Link className="btn btn-secondary" to="/">
            {t("notFound.back")}
          </Link>
        </p>
      </div>
    </main>
  );
}

function Result({ data }: { data: CertificateVerifyOut }) {
  const valid = data.status === "valid";
  return (
    <>
      <p
        role="status"
        className={`alert ${valid ? "alert-success" : "alert-error"}`}
        data-status={data.status}
      >
        {valid
          ? t("cert.verify.valid")
          : t("cert.verify.revoked", { time: showTime(data.revoked_at) })}
      </p>
      <dl className="cert-verify-kv">
        <div>
          <dt>{t("cert.verify.name")}</dt>
          <dd>{data.full_name}</dd>
        </div>
        <div>
          <dt>{t("cert.verify.course")}</dt>
          <dd>{data.course}</dd>
        </div>
        <div>
          <dt>{t("cert.verify.instructor")}</dt>
          <dd>{data.instructor}</dd>
        </div>
        <div>
          <dt>{t("cert.verify.number")}</dt>
          <dd className="cert-mono">{data.number}</dd>
        </div>
        <div>
          <dt>{t("cert.verify.issued")}</dt>
          <dd>{showTime(data.issued_at)}</dd>
        </div>
      </dl>
    </>
  );
}
