/** AGR-10 (#604): o'qituvchi ko'rib chiqish rejimi doimiy banneri (lab va test sahifalarida). */
import { t } from "./i18n";
import { Link } from "./Link";

export default function PreviewBanner({ sectionId }: { sectionId: number }) {
  return (
    <div
      role="status"
      className="alert alert-warn preview-banner"
      data-testid="preview-banner"
    >
      <span className="preview-banner-text">{t("preview.banner")}</span>
      <div className="preview-banner-actions">
        <Link
          className="btn btn-secondary btn-sm"
          to={`/sections/${sectionId}/windows`}
        >
          {t("preview.backToSection")}
        </Link>
        <Link className="btn btn-secondary btn-sm" to="/topics">
          {t("preview.backToTopics")}
        </Link>
      </div>
    </div>
  );
}
