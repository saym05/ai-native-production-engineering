import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../auth";
import { usePageTitle } from "../components/states";
import { apiError } from "../i18n/errors";
import { useI18n } from "../i18n/i18n";

function field(form: FormData, name: string): string {
  const v = form.get(name);
  return typeof v === "string" ? v : "";
}

export function ForgotPasswordPage() {
  const { t, lang } = useI18n();
  const [sent, setSent] = useState(false);
  const [failure, setFailure] = useState<{ error: unknown } | "offline" | null>(null);
  const [busy, setBusy] = useState(false);
  usePageTitle(t("forgot.title"));

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const email = field(new FormData(e.currentTarget), "email");
    setBusy(true);
    setFailure(null);
    try {
      const { error, response } = await api.POST("/api/v1/auth/password-reset/request", {
        body: { email, lang },
      });
      if (response.ok) setSent(true);
      else setFailure({ error });
    } catch {
      setFailure("offline");
    }
    setBusy(false);
  }

  return (
    <section className="narrow">
      <h1>{t("forgot.title")}</h1>
      {sent ? (
        <p className="notice notice-ok" role="status">
          {t("forgot.sent")}
        </p>
      ) : (
        <form onSubmit={(e) => void onSubmit(e)} className="panel stack">
          <p>{t("forgot.lead")}</p>
          <label>
            {t("auth.email")}
            <input name="email" type="email" autoComplete="email" required />
          </label>
          {failure !== null ? (
            <p className="notice notice-error" role="alert">
              {failure === "offline"
                ? t("error.server")
                : apiError(t, failure.error, "error.generic", {
                    email: "auth.email",
                  })}
            </p>
          ) : null}
          <button type="submit" disabled={busy}>
            {t("forgot.submit")}
          </button>
        </form>
      )}
      <p>
        <Link to="/login">{t("forgot.back")}</Link>
      </p>
    </section>
  );
}

export function ResetPasswordPage() {
  const { t } = useI18n();
  const { logout } = useAuth();
  // The token is read once and then removed from the address bar and the history.
  const [token] = useState(
    () => new URLSearchParams(window.location.hash.slice(1)).get("token") ?? "",
  );
  const [done, setDone] = useState(false);
  const [mismatch, setMismatch] = useState(false);
  const [failure, setFailure] = useState<{ error: unknown } | "offline" | null>(null);
  const [busy, setBusy] = useState(false);
  usePageTitle(t("reset.title"));

  useEffect(() => {
    if (window.location.hash) {
      window.history.replaceState(window.history.state, "", window.location.pathname);
    }
  }, []);

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const password = field(form, "password");
    const different = password !== field(form, "confirm");
    setMismatch(different);
    setFailure(null);
    if (different) return;
    setBusy(true);
    try {
      const { error, response } = await api.POST("/api/v1/auth/password-reset/confirm", {
        body: { token, password },
      });
      if (response.ok) {
        logout(); // any session of this browser has just ended on the server
        setDone(true);
      } else setFailure({ error });
    } catch {
      setFailure("offline");
    }
    setBusy(false);
  }

  let body;
  if (done) {
    body = (
      <>
        <p className="notice notice-ok" role="status">
          {t("reset.done")}
        </p>
        <p>
          <Link to="/login">{t("nav.login")}</Link>
        </p>
      </>
    );
  } else if (token === "") {
    body = (
      <>
        <p className="notice notice-error" role="alert">
          {t("reset.invalid")}
        </p>
        <p>
          <Link to="/forgot-password">{t("reset.again")}</Link>
        </p>
      </>
    );
  } else {
    body = (
      <>
        <form onSubmit={(e) => void onSubmit(e)} className="panel stack">
          {(["password", "confirm"] as const).map((name) => (
            <label key={name}>
              {t(`reset.${name}`)}
              <input
                name={name}
                type="password"
                autoComplete="new-password"
                required
                minLength={10}
                maxLength={128}
              />
            </label>
          ))}
          {mismatch || failure !== null ? (
            <p className="notice notice-error" role="alert">
              {mismatch
                ? t("reset.mismatch")
                : failure === "offline"
                  ? t("error.server")
                  : apiError(t, failure?.error, "error.generic", {
                      password: "auth.password",
                    })}
            </p>
          ) : null}
          <button type="submit" disabled={busy}>
            {t("reset.submit")}
          </button>
        </form>
        <p>
          <Link to="/forgot-password">{t("reset.again")}</Link>
        </p>
      </>
    );
  }

  return (
    <section className="narrow">
      <h1>{t("reset.title")}</h1>
      {body}
    </section>
  );
}
