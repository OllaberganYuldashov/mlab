/** CNT-02 (#357): glossariy sahifasi — alifbo bo'yicha guruhlangan atamalar va qidiruv. */
import { useEffect, useId, useMemo, useState } from "react";
import Breadcrumbs from "../Breadcrumbs";
import { fetchGlossary, type GlossaryTerm } from "../glossary";
import { t } from "../i18n";
import { Link } from "../Link";
import { Skeleton } from "../ui";

function groupLetter(term: string): string {
  const first = term.trim().charAt(0).toUpperCase();
  return /[A-ZА-ЯЁЎҚҒҲ]/.test(first) ? first : "#";
}

export default function GlossaryPage() {
  const [terms, setTerms] = useState<GlossaryTerm[] | null>(null);
  const [error, setError] = useState(false);
  const [reload, setReload] = useState(0);
  const [query, setQuery] = useState("");
  const searchId = useId();

  useEffect(() => {
    let active = true;
    void (async () => {
      const loaded = await fetchGlossary();
      if (!active) return;
      if (loaded) {
        setTerms(loaded);
        setError(false);
      } else {
        setTerms(null);
        setError(true);
      }
    })();
    return () => {
      active = false;
    };
  }, [reload]);

  const filtered = useMemo(() => {
    if (!terms) return [];
    const q = query.trim().toLowerCase();
    if (!q) return terms;
    return terms.filter(
      (item) =>
        item.term.toLowerCase().includes(q) ||
        item.definition.toLowerCase().includes(q) ||
        item.example.toLowerCase().includes(q) ||
        item.topics.some((code) => code.toLowerCase().includes(q)),
    );
  }, [terms, query]);

  const groups = useMemo(() => {
    const byLetter = new Map<string, GlossaryTerm[]>();
    for (const item of filtered) {
      const letter = groupLetter(item.term);
      const list = byLetter.get(letter);
      if (list) list.push(item);
      else byLetter.set(letter, [item]);
    }
    return Array.from(byLetter.entries()).sort(([a], [b]) => a.localeCompare(b));
  }, [filtered]);

  const crumbs = [
    { label: t("nav.home"), to: "/" },
    { label: t("glossary.title") },
  ];

  return (
    <main id="main" tabIndex={-1} className="app glossary-page">
      <Breadcrumbs items={crumbs} />
      <h1>{t("glossary.title")}</h1>
      <p className="muted-line">{t("glossary.subtitle")}</p>

      {error ? (
        <div role="alert" className="alert alert-error error">
          <p>{t("glossary.loadError")}</p>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => {
              setError(false);
              setReload((n) => n + 1);
            }}
          >
            {t("common.retry")}
          </button>
        </div>
      ) : terms === null ? (
        <Skeleton variant="lines" lines={6} />
      ) : (
        <>
          <div className="glossary-toolbar">
            <label htmlFor={searchId} className="glossary-search-label">
              {t("glossary.searchLabel")}
            </label>
            <div className="glossary-search-row">
              <input
                id={searchId}
                type="search"
                className="glossary-search-input"
                value={query}
                placeholder={t("glossary.searchPlaceholder")}
                onChange={(e) => setQuery(e.target.value)}
              />
              <span className="badge badge-info" aria-live="polite">
                {t("glossary.count", { n: filtered.length })}
              </span>
            </div>
          </div>

          {groups.length > 0 && (
            <nav className="glossary-letters" aria-label={t("glossary.lettersNav")}>
              {groups.map(([letter]) => (
                <a key={letter} href={`#glossary-${letter}`} className="glossary-letter-link">
                  {letter}
                </a>
              ))}
            </nav>
          )}

          {terms.length === 0 ? (
            <p className="card muted-line">{t("glossary.empty")}</p>
          ) : groups.length === 0 ? (
            <p className="card muted-line">{t("glossary.noResults")}</p>
          ) : (
            <div className="glossary-groups">
              {groups.map(([letter, items]) => (
                <section
                  key={letter}
                  id={`glossary-${letter}`}
                  aria-labelledby={`glossary-heading-${letter}`}
                  className="card glossary-group"
                >
                  <h2 id={`glossary-heading-${letter}`} className="glossary-letter-heading">
                    {letter}
                  </h2>
                  <dl className="glossary-list">
                    {items.map((item) => (
                      <div key={item.slug} id={`term-${item.slug}`} className="glossary-entry">
                        <dt className="glossary-term">{item.term}</dt>
                        <dd className="glossary-def">
                          <p>{item.definition}</p>
                          {item.example && (
                            <p className="glossary-example">
                              <strong>{t("glossary.example")}:</strong> {item.example}
                            </p>
                          )}
                          {item.topics.length > 0 && (
                            <p className="glossary-topics">
                              <span className="muted-label">{t("glossary.relatedTopics")}:</span>{" "}
                              {item.topics.map((code) => (
                                <Link
                                  key={code}
                                  to={`/topics/${code}`}
                                  className="glossary-topic-chip"
                                >
                                  {code}
                                </Link>
                              ))}
                            </p>
                          )}
                        </dd>
                      </div>
                    ))}
                  </dl>
                </section>
              ))}
            </div>
          )}
        </>
      )}
    </main>
  );
}
