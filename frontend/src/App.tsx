import {
  Suspense,
  lazy,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { api, SESSION_EXPIRED, type Me } from "./api";
import { t } from "./i18n";
import type { SectionTab } from "./pages/SectionPage";
import { isPublicPath, loginUrl, nextParam } from "./nav";
import { Link } from "./Link";
import ErrorBoundary from "./ErrorBoundary";
import SiteHeader from "./SiteHeader";
import {
  clearLabDrafts,
  clearLabDraftsUnlessOwner,
  keepDraftsFor,
} from "./lab/autosave";
import { usePageView } from "./activity/usePageView";
import { navigate, usePath } from "./router";
import { usePageTitle } from "./usePageTitle";
import { EmptyState, Skeleton } from "./ui";
import "./styles/tokens.css";
import "./styles/base.css";
import "./styles/layout.css";
import "./styles/pages/auth.css";
import "./styles/pages/home.css";
import "./styles/pages/sections.css";
import "./styles/pages/gradebook.css";
import "./styles/pages/datasets.css";
import "./styles/pages/scores.css";
import "./styles/pages/profile.css";
import "./styles/pages/reports.css";
import "./styles/pages/mydata.css";
import "./styles/pages/certificates.css";
import "./styles/pages/student-card.css";
import "./styles/pages/status.css";
import "./styles/content.css";
import "./styles/lab.css";
import "./styles/monitor.css";

const ChangePasswordPage = lazy(() => import("./pages/ChangePasswordPage"));
const LoginPage = lazy(() => import("./pages/LoginPage"));
const PolicyPage = lazy(() => import("./pages/PolicyPage"));
const ProfilePage = lazy(() => import("./pages/ProfilePage"));
const RegisterPage = lazy(() => import("./pages/RegisterPage"));
const DatasetLabPage = lazy(() => import("./pages/DatasetLabPage"));
const DatasetsPage = lazy(() => import("./pages/DatasetsPage"));
const GlossaryPage = lazy(() => import("./pages/GlossaryPage"));
const JoinPage = lazy(() => import("./pages/JoinPage"));
const LabPage = lazy(() => import("./pages/LabPage"));
const LabsPage = lazy(() => import("./pages/LabsPage"));
const IndependentPage = lazy(() => import("./pages/IndependentPage"));
const LecturePage = lazy(() => import("./pages/LecturePage"));
const QuizPage = lazy(() => import("./pages/QuizPage"));
const TopicsPage = lazy(() => import("./pages/TopicsPage"));
const SectionPage = lazy(() => import("./pages/SectionPage"));
const StudentCardPage = lazy(() => import("./pages/StudentCardPage"));
const MonitorPage = lazy(() => import("./pages/MonitorPage"));
const MyDataPage = lazy(() => import("./pages/MyDataPage"));
const MyScoresPage = lazy(() => import("./pages/MyScoresPage"));
const ChatPage = lazy(() => import("./pages/ChatPage"));
const RatingPage = lazy(() => import("./pages/RatingPage"));
const StudentHome = lazy(() => import("./pages/StudentHome"));
const SystemStatusPage = lazy(() => import("./pages/SystemStatusPage"));
const TeacherHome = lazy(() => import("./pages/TeacherHome"));
const SectionsPage = lazy(() => import("./pages/SectionsPage"));
const ReportsPage = lazy(() => import("./pages/ReportsPage"));
const VerifyCertificatePage = lazy(
  () => import("./pages/VerifyCertificatePage"),
);

function isStaffRole(role: Me["role"] | undefined): boolean {
  return role === "instructor" || role === "admin" || role === "super_admin";
}

/**
 * #596 (NFR-12): kirish talab qilmaydigan ommaviy sahifalarda birinchi yuklanishda
 * `/api/auth/me` chaqirilmaydi (mehmonga konsolda 403 shovqini bo'lmaydi).
 * Boshqa yo'lga o'tilganda sessiya avtomatik tekshiriladi.
 */
function isGuestOnlyAuthPath(path: string): boolean {
  return (
    path === "/login" ||
    path === "/register" ||
    path === "/policy" ||
    /^\/verify\/[^/]{1,128}$/.test(path)
  );
}

function Home({ me }: { me: Me | null }) {
  if (me?.role === "student") {
    return (
      <main id="main" tabIndex={-1} className="app">
        <StudentHome me={me} />
      </main>
    );
  }
  return (
    <main id="main" tabIndex={-1} className="app">
      <div className="card home-hero">
        <h1>{t("app.title")}</h1>
        <p className="tagline">{t("app.tagline")}</p>
        {me ? (
          <>
            <p className="home-greeting">
              {t("app.greeting", { name: me.full_name })}
            </p>
            <div className="links">
              <Link className="btn btn-primary" to="/topics">
                {t("nav.topics")}
              </Link>
              {isStaffRole(me.role) && (
                <Link className="btn btn-secondary" to="/sections">
                  {t("nav.sections")}
                </Link>
              )}
              {me.role === "super_admin" && (
                <Link className="btn btn-secondary" to="/system-status">
                  {t("system.title")}
                </Link>
              )}
            </div>
          </>
        ) : (
          <>
            <p className="status">{t("app.status")}</p>
            <p className="links">
              <Link className="btn btn-primary" to="/login">
                {t("nav.login")}
              </Link>
              <Link className="btn btn-secondary" to="/register">
                {t("nav.register")}
              </Link>
            </p>
          </>
        )}
      </div>
      {isStaffRole(me?.role) && (
        <TeacherHome canCreate={me?.role === "instructor"} />
      )}
    </main>
  );
}

export default function App() {
  const path = usePath();
  const [me, setMe] = useState<Me | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [logoutFailed, setLogoutFailed] = useState(false);
  const [sessionExpired, setSessionExpired] = useState(false);
  const meRef = useRef<Me | null>(null);
  useEffect(() => {
    meRef.current = me;
  }, [me]);

  const skipAuthCheck = !authChecked && !me && isGuestOnlyAuthPath(path);
  const ready = authChecked || skipAuthCheck;

  usePageView(path, Boolean(me));
  usePageTitle(me?.must_change_password ? "/change-password" : path);

  const refresh = useCallback(async () => {
    try {
      const result = await api<Me>("/api/auth/me");
      setMe(result.ok ? result.data : null);
    } catch {
      setMe(null);
    } finally {
      setAuthChecked(true);
    }
  }, []);

  useEffect(() => {
    if (authChecked || me || isGuestOnlyAuthPath(path)) return;
    let active = true;
    void (async () => {
      let user: Me | null = null;
      try {
        const result = await api<Me>("/api/auth/me");
        if (result.ok) user = result.data;
      } catch {
        user = null;
      }
      if (active) {
        setMe(user);
        setAuthChecked(true);
      }
    })();
    return () => {
      active = false;
    };
  }, [authChecked, me, path]);

  // Vaqtinchalik parol bilan kirgan foydalanuvchi parolni almashtirmaguncha boshqa sahifaga o'tmaydi (AUTH-04).
  useEffect(() => {
    if (ready && me?.must_change_password && path !== "/change-password") {
      navigate("/change-password", true);
    }
  }, [ready, me, path]);

  // #595: mehmon himoyalangan yo'lda — login'ga `?next=` bilan (ro'yxat teskari: `isPublicPath`).
  useEffect(() => {
    if (ready && !me && !isPublicPath(path)) navigate(loginUrl(path), true);
  }, [ready, me, path]);

  // #595: kirgan foydalanuvchining so'rovi `not_authenticated` oldi — sessiya tugagan.
  useEffect(() => {
    function onExpired() {
      const current = meRef.current;
      if (!current) return; // mehmon — bu oddiy holat
      keepDraftsFor(current.hemis_id); // lab qoralamasi lokal qoladi, o'sha odam qayta kirsa tiklanadi
      setMe(null);
      setSessionExpired(true);
      navigate(loginUrl(window.location.pathname), true);
    }
    window.addEventListener(SESSION_EXPIRED, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED, onExpired);
  }, []);

  async function logout() {
    try {
      const result = await api("/api/auth/logout", { method: "POST" });
      if (!result.ok) {
        setLogoutFailed(true);
        return;
      }
    } catch {
      setLogoutFailed(true);
      return;
    }
    setLogoutFailed(false);
    setSessionExpired(false);
    clearLabDrafts();
    setMe(null);
    setAuthChecked(true);
    navigate("/login");
  }

  function renderPage() {
    if (!ready) {
      return (
        <main id="main" tabIndex={-1} className="app">
          <Skeleton variant="card" lines={4} />
        </main>
      );
    }

    // GRD-06 (#308): QR havolasi — ochiq sahifa, kirish yoki parol almashtirish talab qilinmaydi.
    const verifyMatch = /^\/verify\/([^/]{1,128})$/.exec(path);
    if (verifyMatch?.[1]) {
      return (
        <VerifyCertificatePage key={verifyMatch[1]} token={verifyMatch[1]} />
      );
    }
    if (!me && !isPublicPath(path)) return null; // effekt login'ga yo'naltiradi (#595)
    const forcedPath = me?.must_change_password ? "/change-password" : path;
    const joinMatch = /^\/join\/([A-Za-z0-9_-]{1,64})$/.exec(forcedPath);
    if (joinMatch?.[1])
      return <JoinPage key={joinMatch[1]} token={joinMatch[1]} me={me} />;
    const datasetLabMatch = /^\/datasets\/([a-z0-9_]{1,64})\/lab$/.exec(
      forcedPath,
    );
    if (datasetLabMatch?.[1] && me?.role === "student") {
      return (
        <DatasetLabPage key={datasetLabMatch[1]} name={datasetLabMatch[1]} />
      );
    }
    const labMatch = /^\/labs\/([A-Z][0-9]{2})$/.exec(forcedPath);
    if (labMatch?.[1] && me?.role === "student") {
      return <LabPage key={labMatch[1]} code={labMatch[1]} />;
    }
    const independentMatch = /^\/labs\/([A-Z][0-9]{2})\/independent$/.exec(forcedPath);
    if (independentMatch?.[1] && me?.role === "student") {
      return <IndependentPage key={independentMatch[1]} code={independentMatch[1]} />;
    }
    const quizMatch = /^\/topics\/([A-Z][0-9]{2})\/quiz$/.exec(forcedPath);
    if (quizMatch?.[1] && me?.role === "student") {
      return <QuizPage key={quizMatch[1]} code={quizMatch[1]} />;
    }
    const topicMatch = /^\/topics\/([A-Z][0-9]{2})$/.exec(forcedPath);
    if (topicMatch?.[1] && me) {
      return (
        <LecturePage
          key={topicMatch[1]}
          code={topicMatch[1]}
          isStudent={me.role === "student"}
        />
      );
    }
    const previewLabMatch = /^\/sections\/(\d+)\/preview\/labs\/([A-Z][0-9]{2})$/.exec(
      forcedPath,
    );
    if (previewLabMatch?.[1] && previewLabMatch?.[2] && isStaffRole(me?.role)) {
      return (
        <LabPage
          key={`preview-${previewLabMatch[1]}-${previewLabMatch[2]}`}
          code={previewLabMatch[2]}
          previewSectionId={Number(previewLabMatch[1])}
        />
      );
    }
    const previewQuizMatch = /^\/sections\/(\d+)\/preview\/topics\/([A-Z][0-9]{2})\/quiz$/.exec(
      forcedPath,
    );
    if (previewQuizMatch?.[1] && previewQuizMatch?.[2] && isStaffRole(me?.role)) {
      return (
        <QuizPage
          key={`preview-${previewQuizMatch[1]}-${previewQuizMatch[2]}`}
          code={previewQuizMatch[2]}
          previewSectionId={Number(previewQuizMatch[1])}
        />
      );
    }
    const monitorMatch = /^\/sections\/(\d+)\/monitor$/.exec(forcedPath);
    if (monitorMatch && isStaffRole(me?.role)) {
      return (
        <MonitorPage
          key={monitorMatch[1]}
          sectionId={Number(monitorMatch[1])}
        />
      );
    }
    const cardMatch = /^\/sections\/(\d+)\/students\/(\d+)$/.exec(forcedPath);
    if (cardMatch && isStaffRole(me?.role)) {
      return (
        <StudentCardPage
          key={`${cardMatch[1]}-${cardMatch[2]}`}
          sectionId={Number(cardMatch[1])}
          studentId={Number(cardMatch[2])}
        />
      );
    }
    const sectionMatch =
      /^\/sections\/(\d+)(?:\/(members|settings|windows|chat|gradebook|integrity))?$/.exec(
        forcedPath,
      );
    if (sectionMatch && isStaffRole(me?.role)) {
      return (
        <SectionPage
          key={sectionMatch[1]}
          sectionId={Number(sectionMatch[1])}
          tab={(sectionMatch[2] as SectionTab | undefined) ?? "members"}
        />
      );
    }
    switch (forcedPath) {
      case "/":
        return <Home me={me} />;
      case "/login":
        return (
          <>
            {sessionExpired && (
              <p role="alert" className="app alert alert-error">
                {t("auth.sessionExpired")}
              </p>
            )}
            {new URLSearchParams(window.location.search).has("registered") && (
              <p role="status" className="app alert alert-success">
                {t("register.success")}
              </p>
            )}
            <LoginPage
              onLogin={(user) => {
                clearLabDraftsUnlessOwner(user.hemis_id);
                setSessionExpired(false);
                setMe(user);
                setAuthChecked(true);
                navigate(
                  user.must_change_password
                    ? "/change-password"
                    : (nextParam() ?? "/"),
                );
              }}
            />
          </>
        );
      case "/policy":
        return <PolicyPage />;
      case "/register":
        return <RegisterPage />;
      case "/change-password":
        if (!me) return null;
        return (
          <ChangePasswordPage
            forced={me.must_change_password}
            onChanged={() => {
              void refresh().then(() => navigate("/"));
            }}
          />
        );
      case "/my-data":
        if (!me) return null;
        return <MyDataPage />;
      case "/profile":
        if (!me) return null;
        return (
          <ProfilePage
            me={me}
            onProfileUpdated={(photoUrl) =>
              setMe((prev) => (prev ? { ...prev, photo_url: photoUrl } : prev))
            }
          />
        );
      case "/datasets":
        if (me) return <DatasetsPage isStudent={me.role === "student"} />;
        return <NotFound />;
      case "/glossary":
        if (me) return <GlossaryPage />;
        return <NotFound />;
      case "/topics":
        if (me) return <TopicsPage isStudent={me.role === "student"} />;
        return <NotFound />;
      case "/labs":
        if (me) return <LabsPage isStudent={me.role === "student"} />;
        return <NotFound />;
      case "/my-scores":
        if (!me) return null;
        if (me.role === "student") return <MyScoresPage />;
        return <NotFound />;
      case "/rating":
        if (!me) return null;
        if (me.role === "student") return <RatingPage staff={false} />;
        if (isStaffRole(me.role)) return <RatingPage staff />;
        return <NotFound />;
      case "/chat":
        if (!me) return null;
        if (me.role === "student") return <ChatPage />;
        return <NotFound />;
      case "/sections":
        if (isStaffRole(me?.role))
          return <SectionsPage canCreate={me?.role === "instructor"} />;
        return <NotFound />;
      case "/reports":
        if (isStaffRole(me?.role)) return <ReportsPage />;
        return <NotFound />;
      case "/system-status":
        if (me?.role === "super_admin") return <SystemStatusPage />;
        return <NotFound />;
      default:
        return <NotFound />;
    }
  }

  return (
    <>
      <SiteHeader
        key={me?.hemis_id ?? "anon"}
        me={me}
        path={path}
        onLogout={logout}
      />
      {logoutFailed && (
        <div className="app">
          <p role="alert" className="alert alert-error">
            {t("common.unexpectedError")}
          </p>
        </div>
      )}
      <ErrorBoundary resetKey={path}>
        <Suspense
          fallback={
            <main id="main" tabIndex={-1} className="app">
              <Skeleton variant="card" lines={4} />
            </main>
          }
        >
          {renderPage()}
        </Suspense>
      </ErrorBoundary>
    </>
  );
}

function NotFound() {
  return (
    <main id="main" tabIndex={-1} className="app">
      <EmptyState
        headingLevel={1}
        className="not-found-card"
        title={t("notFound.title")}
        description={t("notFound.hint")}
        action={{ label: t("notFound.backToTopics"), to: "/topics" }}
      />
    </main>
  );
}
