import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth";
import { useI18n } from "../i18n/i18n";
import type { Key } from "../i18n/messages";
import { at } from "../motion/reveal";

const SUGGESTIONS = ["cost", "ask", "compare"] as const;

type Reply =
  | { state: "idle" }
  | { state: "asking" }
  | { state: "answer"; text: string }
  | { state: "error"; key: Key };

/** Questions about one listing, answered by a language model on the server. */
export function Advisor({ listingId }: { listingId: number }) {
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
        // Without an answer the panel is left out; the listing does not depend on it.
      });
    return () => {
      active = false;
    };
  }, []);

  async function ask(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    setReply({ state: "asking" });
    try {
      const { data, response } = await api.POST(
        "/api/v1/listings/{listing_id}/advisor",
        {
          params: { path: { listing_id: listingId } },
          body: { question: question.trim(), language: lang },
        },
      );
      if (data) setReply({ state: "answer", text: data.answer });
      else if (response.status === 401)
        setReply({ state: "error", key: "error.session" });
      else if (response.status === 429)
        setReply({ state: "error", key: "advisor.limit" });
      else setReply({ state: "error", key: "advisor.failed" });
    } catch {
      setReply({ state: "error", key: "error.server" });
    }
  }

  if (enabled === null) return null;
  if (!enabled) {
    return (
      <section className="panel" aria-labelledby="advisor-title">
        <h2 id="advisor-title">{t("advisor.title")}</h2>
        <p className="muted">{t("advisor.off")}</p>
      </section>
    );
  }
  return (
    <section className="panel advisor" aria-labelledby="advisor-title">
      <h2 id="advisor-title">{t("advisor.title")}</h2>
      {!user ? (
        <p className="muted">
          <Link to="/login">{t("nav.login")}</Link> {t("advisor.loginRest")}
        </p>
      ) : (
        <>
          <p>{t("advisor.lead")}</p>
          <ul className="suggestions">
            {SUGGESTIONS.map((key) => (
              <li key={key}>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => {
                    setQuestion(t(`advisor.q.${key}`));
                  }}
                >
                  {t(`advisor.q.${key}`)}
                </button>
              </li>
            ))}
          </ul>
          <form onSubmit={(e) => void ask(e)}>
            <label>
              {t("advisor.question")}
              <textarea
                rows={3}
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
            {reply.state === "answer" ? (
              <div className="advisor-answer">
                {reply.text.split(/\n{2,}/).map((paragraph, i) => (
                  <p key={i} className="pre-line" style={at(i)}>
                    {paragraph}
                  </p>
                ))}
                <p className="muted">{t("advisor.generated")}</p>
              </div>
            ) : null}
            {reply.state === "error" ? (
              <p className="error">{t(reply.key)}</p>
            ) : null}
          </div>
          <p className="muted advisor-privacy">{t("advisor.privacy")}</p>
        </>
      )}
    </section>
  );
}
