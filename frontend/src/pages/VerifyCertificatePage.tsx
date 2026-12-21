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
import { ErrorState, Skeleton } from "../ui";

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
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    void load(token).then((next) => {
      if (active) setState(next);
    });
    return () => {
      active = false;
    };
  }, [token, reload]);

  function retry() {
    setState({ kind: "loading" });
    setReload((n) => n + 1);
  }

  return (
    <main id="main" tabIndex={-1} className="app">
      <div className="cert-verify-card">
        <h1>{t("cert.verify.title")}</h1>
        {state.kind === "loading" && <Skeleton variant="card" lines={4} />}
        {state.kind === "found" && (
          <div className="card">
            <Result data={state.data} />
            <p className="links">
              <Link className="btn btn-secondary" to="/">
                {t("notFound.back")}
              </Link>
            </p>
          </div>
        )}
        {state.kind === "not_found" && (
          <ErrorState
            title={t("cert.verify.notFoundTitle")}
            description={t("cert.verify.notFound")}
            action={{ label: t("notFound.back"), to: "/" }}
          />
        )}
        {state.kind === "too_many" && (
          <ErrorState
            title={t("cert.verify.errorTitle")}
            description={t("cert.verify.tooMany")}
            action={{ label: t("common.retry"), onClick: retry }}
          />
        )}
        {state.kind === "error" && (
          <ErrorState
            title={t("cert.verify.errorTitle")}
            description={t("cert.verify.error")}
            action={{ label: t("common.retry"), onClick: retry }}
          />
        )}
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
