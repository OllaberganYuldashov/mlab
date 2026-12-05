/** UI-07 (#347; NFR-12): sahifa yo'li (breadcrumbs) — har ichki sahifadan bosh sahifaga aniq qaytish. */
import { t } from "./i18n";
import { Link } from "./Link";

export interface Crumb {
  label: string;
  to?: string;
}

export default function Breadcrumbs({ items }: { items: Crumb[] }) {
  return (
    <nav className="breadcrumbs" aria-label={t("nav.breadcrumbs")}>
      <div className="breadcrumbs-list">
        {items.map((item, i) => {
          const last = i === items.length - 1;
          return (
            <span className="breadcrumbs-item" key={`${item.to ?? ""}-${item.label}`}>
              {!last && item.to ? (
                <Link to={item.to}>{item.label}</Link>
              ) : (
                <span aria-current={last ? "page" : undefined}>{item.label}</span>
              )}
            </span>
          );
        })}
      </div>
    </nav>
  );
}
