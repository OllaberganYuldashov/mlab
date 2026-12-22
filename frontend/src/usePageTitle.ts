/** NFR-13 (WCAG 2.4.2; #584): marshrutga qarab sahifa sarlavhasi (`{sahifa} — MLab`). */
import { useEffect } from "react";
import { t } from "./i18n";
import type { SectionTab } from "./pages/SectionPage";

const SECTION_TAB_KEYS: Record<SectionTab, `section.tab.${SectionTab}`> = {
  members: "section.tab.members",
  settings: "section.tab.settings",
  windows: "section.tab.windows",
  chat: "section.tab.chat",
  gradebook: "section.tab.gradebook",
  integrity: "section.tab.integrity",
};

export function pageTitleForPath(path: string): string {
  const brand = t("app.title");
  const format = (page: string) => `${page} — ${brand}`;

  if (path === "/") return format(t("home.title"));
  if (path === "/login") return format(t("login.title"));
  if (path === "/register") return format(t("register.title"));
  if (path === "/policy") return format(t("policy.title"));
  if (path === "/change-password") return format(t("password.title"));
  if (path === "/my-data") return format(t("myData.title"));
  if (path === "/profile") return format(t("profile.title"));
  if (path === "/datasets") return format(t("datasets.title"));
  if (path === "/glossary") return format(t("glossary.title"));
  if (path === "/topics") return format(t("topics.title"));
  if (path === "/labs") return format(t("labs.title"));
  if (path === "/my-scores") return format(t("score.title"));
  if (path === "/sections") return format(t("sections.title"));
  if (path === "/reports") return format(t("reports.title"));
  if (path === "/system-status") return format(t("system.title"));

  if (/^\/verify\/[^/]{1,128}$/.test(path)) return format(t("cert.verify.title"));
  if (/^\/join\/[A-Za-z0-9_-]{1,64}$/.test(path)) return format(t("join.title"));

  const datasetLabMatch = /^\/datasets\/([a-z0-9_]{1,64})\/lab$/.exec(path);
  if (datasetLabMatch?.[1]) {
    return format(`${datasetLabMatch[1]} — ${t("datasetLab.title")}`);
  }

  const labMatch = /^\/labs\/([A-Z][0-9]{2})$/.exec(path);
  if (labMatch?.[1]) {
    return format(t("lab.title.page", { code: labMatch[1] }));
  }

  const quizMatch = /^\/topics\/([A-Z][0-9]{2})\/quiz$/.exec(path);
  if (quizMatch?.[1]) {
    return format(t("quiz.title", { code: quizMatch[1] }));
  }

  const topicMatch = /^\/topics\/([A-Z][0-9]{2})$/.exec(path);
  if (topicMatch?.[1]) {
    return format(t("lecture.pageTitle", { code: topicMatch[1] }));
  }

  const previewLabMatch = /^\/sections\/\d+\/preview\/labs\/([A-Z][0-9]{2})$/.exec(path);
  if (previewLabMatch?.[1]) {
    return format(
      `${t("preview.badge")} · ${t("lab.title.page", { code: previewLabMatch[1] })}`,
    );
  }

  const previewQuizMatch = /^\/sections\/\d+\/preview\/topics\/([A-Z][0-9]{2})\/quiz$/.exec(path);
  if (previewQuizMatch?.[1]) {
    return format(
      `${t("preview.badge")} · ${t("quiz.title", { code: previewQuizMatch[1] })}`,
    );
  }

  if (/^\/sections\/\d+\/monitor$/.test(path)) {
    return format(t("nav.monitor"));
  }

  const sectionMatch = /^\/sections\/\d+(?:\/(members|settings|windows|chat|gradebook|integrity))?$/.exec(path);
  if (sectionMatch) {
    const tab = (sectionMatch[1] as SectionTab | undefined) ?? "members";
    return format(`${t(SECTION_TAB_KEYS[tab])} — ${t("sections.title")}`);
  }

  return brand;
}

export function usePageTitle(path: string): void {
  useEffect(() => {
    document.title = pageTitleForPath(path);
  }, [path]);
}
