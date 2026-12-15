import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, type Role } from "../api/client";
import { useAuth } from "../auth";
import { usePageTitle } from "../components/states";
import { track } from "../funnel";
import { googleFailure, startGoogle } from "../google";
import { apiError } from "../i18n/errors";
import { useI18n } from "../i18n/i18n";

function field(form: FormData, name: string): string {
  const v = form.get(name);
  return typeof v === "string" ? v : "";
}

const FIELD_LABELS = {
  email: "auth.email",
  password: "auth.password",
  display_name: "auth.name",
} as const;

function GoogleSignIn() {
  const { t } = useI18n();
  const [available, setAvailable] = useState(false);
  useEffect(() => {
    void api
      .GET("/api/v1/auth/providers")
      .then(({ data }) => {
        setAvailable(data?.google === true);
      })
      .catch(() => {
        setAvailable(false);
      });
  }, []);
  const failed = googleFailure();
  return (
    <>
      {failed !== null ? (
        <p className="notice notice-error" role="alert">
          {t(`auth.google.${failed}`)}
        </p>
      ) : null}
      {available ? (
        <button
          type="button"
          className="secondary wide"
          onClick={() => {
            startGoogle();
          }}
        >
          {t("auth.google.button")}
        </button>
      ) : null}
    </>
  );
}

export function LoginPage() {
  const { login } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [failure, setFailure] = useState<{ error: unknown } | "offline" | null>(null);
  const [busy, setBusy] = useState(false);
  usePageTitle(t("auth.login.title"));

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setFailure(null);
    try {
      const result = await login(field(form, "email"), field(form, "password"));
      if (result === null) void navigate("/");
      else setFailure(result);
    } catch {
      setFailure("offline");
    }
    setBusy(false);
  }

  return (
    <section className="narrow">
      <h1>{t("auth.login.title")}</h1>
      <form onSubmit={(e) => void onSubmit(e)} className="panel stack">
        <label>
          {t("auth.email")}
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          {t("auth.password")}
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        <Link className="forgot" to="/forgot-password">
          {t("auth.forgot")}
        </Link>
        {failure !== null ? (
          <p className="notice notice-error" role="alert">
            {failure === "offline"
              ? t("error.server")
              : apiError(t, failure.error, "auth.login.failed", FIELD_LABELS)}
          </p>
        ) : null}
        <button type="submit" disabled={busy}>
          {t("auth.login.submit")}
        </button>
      </form>
      <GoogleSignIn />
      <p>
        {t("auth.noAccount")} <Link to="/register">{t("auth.createOne")}</Link>
      </p>
    </section>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [failure, setFailure] = useState<{ error: unknown } | "offline" | null>(null);
  const [busy, setBusy] = useState(false);
  usePageTitle(t("auth.register.title"));

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const role: Role = field(form, "role") === "lister" ? "lister" : "renter";
    setBusy(true);
    setFailure(null);
    try {
      const result = await register({
        email: field(form, "email"),
        password: field(form, "password"),
        display_name: field(form, "display_name"),
        role,
      });
      if (result === null) {
        track("signup");
        void navigate(role === "lister" ? "/lister/new" : "/");
      } else setFailure(result);
    } catch {
      setFailure("offline");
    }
    setBusy(false);
  }

  return (
    <section className="narrow">
      <h1>{t("auth.register.title")}</h1>
      <form onSubmit={(e) => void onSubmit(e)} className="panel stack">
        <fieldset>
          <legend>{t("auth.iWant")}</legend>
          <label className="checkbox">
            <input type="radio" name="role" value="renter" defaultChecked />
            {t("auth.roleRenter")}
          </label>
          <label className="checkbox">
            <input type="radio" name="role" value="lister" />
            {t("auth.roleLister")}
          </label>
        </fieldset>
        <label>
          {t("auth.name")}
          <input name="display_name" autoComplete="name" required maxLength={80} />
        </label>
        <label>
          {t("auth.email")}
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          {t("auth.passwordHint")}
          <input
            name="password"
            type="password"
            autoComplete="new-password"
            required
            minLength={10}
            maxLength={128}
          />
        </label>
        {failure !== null ? (
          <p className="notice notice-error" role="alert">
            {failure === "offline"
              ? t("error.server")
              : apiError(t, failure.error, "auth.register.failed", FIELD_LABELS)}
          </p>
        ) : null}
        <button type="submit" disabled={busy}>
          {t("auth.register.submit")}
        </button>
      </form>
      <p>
        {t("auth.haveAccount")} <Link to="/login">{t("nav.login")}</Link>
      </p>
    </section>
  );
}
