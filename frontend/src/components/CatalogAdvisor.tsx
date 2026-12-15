import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link } from "react-router-dom";
import { api, type Listing } from "../api/client";
import { useAuth } from "../auth";
import { formatKzt } from "../format";
import { useI18n } from "../i18n/i18n";
import type { Key } from "../i18n/messages";

const SUGGESTIONS = ["best", "movein", "unknown"] as const;

export type Filters = {
  city?: string | null;
  district?: string | null;
  rooms?: number | null;
  max_total?: number | null;
  complete_only?: boolean;
};

type Reply =
  | { state: "idle" }
  | { state: "asking" }
  | { state: "answer"; text: string | null; listings: Listing[]; total: number; demo: boolean }
  | { state: "error"; key: Key };

/**
 * Questions about the listings that match the search. The server looks them up in the database,
 * gives the model only those rows and returns them, so every flat named can be opened and checked.
 */
export function CatalogAdvisor({ filters }: { filters: Filters }) {
  const { user } = useAuth();
  const { lang, t } = useI18n();
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [question, setQuestion] = useState("");
  const [reply, setReply] = useState<Reply>({ state: "idle" });

  useEffect(() => {
    let active = true;
    void api
      .GET("/api/v1/advisor")
      .then(({ data }) => {
        if (active && data) setEnabled(data.enabled);
      })
      .catch(() => {
        // Search works without the advisor, so the panel is simply left out.
      });
    return () => {
      active = false;
    };
  }, []);

  async function ask(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    setReply({ state: "asking" });
    try {
      const { data, response } = await api.POST("/api/v1/advisor/search", {
        body: {
          ...filters,
          complete_only: filters.complete_only ?? false,
          question: question.trim(),
          language: lang,
        },
      });
      if (data) {
        const { answer, listings, total, demo } = data;
        setReply({ state: "answer", text: answer, listings, total, demo });
      } else if (response.status === 401) setReply({ state: "error", key: "error.session" });
      else if (response.status === 429) setReply({ state: "error", key: "advisor.limit" });
      else setReply({ state: "error", key: "advisor.failed" });
    } catch {
      setReply({ state: "error", key: "error.server" });
    }
  }

  // Switched off, it would be a dead block under every search; the listing page still says so.
  if (!enabled) return null;
  let body;
  if (!user) {
    body = (
      <p className="muted">
        <Link to="/login">{t("nav.login")}</Link> {t("catalog.loginRest")}
      </p>
    );
  } else {
    body = (
      <>
        <p>{t("catalog.lead")}</p>
        <ul className="suggestions">
          {SUGGESTIONS.map((key) => (
            <li key={key}>
              <button
                type="button"
                className="secondary"
                onClick={() => {
                  setQuestion(t(`catalog.q.${key}`));
                }}
              >
                {t(`catalog.q.${key}`)}
              </button>
            </li>
          ))}
        </ul>
        <form onSubmit={(e) => void ask(e)}>
          <label>
            {t("advisor.question")}
            <textarea
              rows={2}
              minLength={3}
              maxLength={500}
              required
              value={question}
              onChange={(e) => {
                setQuestion(e.target.value);
              }}
            />
          </label>
          <button type="submit" disabled={reply.state === "asking"}>
            {t(reply.state === "asking" ? "advisor.asking" : "advisor.ask")}
          </button>
        </form>
        <div aria-live="polite">
          {reply.state === "asking" ? (
            <span className="thinking" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
          ) : null}
          {reply.state === "answer" && reply.listings.length === 0 ? (
            <p className="notice">{t("catalog.none")}</p>
          ) : null}
          {reply.state === "answer" && reply.listings.length > 0 ? (
            <div className="advisor-answer">
              <p className="pre-line">{reply.text}</p>
              <p className="muted">
                {t("catalog.sent", { n: reply.listings.length, total: reply.total })}
                {reply.demo ? ` ${t("catalog.demo")}` : ""}
              </p>
              <ul className="advisor-found">
                {reply.listings.map((item) => (
                  <li key={item.id}>
                    <Link to={`/listings/${String(item.id)}`}>{item.title}</Link>
                    <span>
                      {formatKzt(item.cost.monthly_total_kzt)}
                      {item.cost.monthly_total_complete ? "" : ` ${t("cost.plusUtilities")}`}
                      {" · "}
                      {t("catalog.moveIn", { sum: formatKzt(item.cost.move_in_kzt) })}
                    </span>
                  </li>
                ))}
              </ul>
              <p className="muted">{t("advisor.generated")}</p>
            </div>
          ) : null}
          {reply.state === "error" ? <p className="error">{t(reply.key)}</p> : null}
        </div>
        <p className="muted advisor-privacy">{t("catalog.privacy")}</p>
      </>
    );
  }
  return (
    <section className="panel advisor" aria-labelledby="catalog-advisor-title">
      <h2 id="catalog-advisor-title">{t("catalog.title")}</h2>
      {body}
    </section>
  );
}
