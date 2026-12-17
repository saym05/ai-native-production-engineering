import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { components } from "../api/schema";
import { apiError } from "../i18n/errors";
import { useI18n } from "../i18n/i18n";
import type { Key } from "../i18n/messages";
import { Icon } from "./icons";
import "./contact.css";

type Contact = components["schemas"]["ContactOut"];

/** +77011234567 -> +7 701 123 45 67; other countries are shown as stored. */
export function displayPhone(phone: string): string {
  return phone.replace(/^\+7(\d{3})(\d{3})(\d{2})(\d{2})$/, "+7 $1 $2 $3 $4");
}

function Revealed({ contact }: { contact: Contact }) {
  const { t } = useI18n();
  const [copy, setCopy] = useState<"idle" | "copied" | "failed">("idle");
  if (!contact.available || !contact.phone) return <p className="muted">{t("contact.none")}</p>;
  const phone = contact.phone;

  async function copyNumber() {
    try {
      await navigator.clipboard.writeText(phone);
      setCopy("copied");
    } catch {
      setCopy("failed");
    }
  }

  return (
    <div className="contact-card">
      <p className="contact-name">{contact.demo ? t("contact.demoName") : contact.name}</p>
      {contact.demo ? (
        <p className="contact-phone contact-phone-demo">{phone}</p>
      ) : (
        <p className="contact-phone">
          <a href={`tel:${phone}`}>{displayPhone(phone)}</a>
        </p>
      )}
      {contact.demo ? (
        <p className="flag" role="note">
          {t("contact.demoNote")}
        </p>
      ) : (
        <p className="muted contact-note">{t("contact.note")}</p>
      )}
      <div className="actions">
        <button type="button" className="secondary" onClick={() => void copyNumber()}>
          <Icon name="copy" />
          {t("contact.copy")}
        </button>
      </div>
      {copy === "copied" ? (
        <p className="success" role="status">
          {t("contact.copied")}
        </p>
      ) : null}
      {copy === "failed" ? (
        <p className="error" role="status">
          {t("contact.copyFailed")}
        </p>
      ) : null}
    </div>
  );
}

/** The lister's name and number, fetched only when a signed-in visitor asks for them. */
export function ContactSection({ listingId, signedIn }: { listingId: number; signedIn: boolean }) {
  const { t } = useI18n();
  const [state, setState] = useState<"idle" | "loading" | "failed" | Contact>("idle");

  async function show() {
    setState("loading");
    try {
      const { data } = await api.GET("/api/v1/listings/{listing_id}/contact", {
        params: { path: { listing_id: listingId } },
      });
      setState(data ?? "failed");
    } catch {
      setState("failed");
    }
  }

  return (
    <section className="panel contact" aria-labelledby="contact-title">
      <h2 id="contact-title">{t("contact.title")}</h2>
      {!signedIn ? (
        <p className="muted">
          <Link to="/login">{t("nav.login")}</Link>
          {t("contact.login.rest")}
        </p>
      ) : typeof state === "object" ? (
        <Revealed contact={state} />
      ) : (
        <>
          <p className="muted">{t("contact.lead")}</p>
          <div className="actions">
            <button type="button" onClick={() => void show()} disabled={state === "loading"}>
              <Icon name="phone" />
              {t(state === "loading" ? "common.loading" : "contact.show")}
            </button>
          </div>
          {state === "failed" ? (
            <p className="error" role="alert">
              {t("contact.failed")}
            </p>
          ) : null}
        </>
      )}
    </section>
  );
}

/** The owner's form for publishing or removing the contact on one listing. */
export function ContactEditor({ listingId }: { listingId: number }) {
  const { t } = useI18n();
  const [saved, setSaved] = useState<Contact | null | "failed">(null);
  const [message, setMessage] = useState<{ ok: boolean; key: Key; error?: unknown } | null>(null);
  const path = { listing_id: listingId };

  useEffect(() => {
    void api
      .GET("/api/v1/listings/{listing_id}/contact", { params: { path: { listing_id: listingId } } })
      .then(({ data }) => {
        setSaved(data ?? "failed");
      })
      .catch(() => {
        setSaved("failed");
      });
  }, [listingId]);

  async function save(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const field = (name: string) => {
      const v = form.get(name);
      return typeof v === "string" ? v : "";
    };
    setMessage(null);
    try {
      const { data, error } = await api.PUT("/api/v1/listings/{listing_id}/contact", {
        params: { path },
        body: { name: field("contact_name"), phone: field("contact_phone"), consent: true },
      });
      if (data === undefined) {
        setMessage({ ok: false, key: "contact.form.failed", error });
        return;
      }
      setSaved(data);
      setMessage({ ok: true, key: "contact.form.saved" });
    } catch {
      setMessage({ ok: false, key: "error.server" });
    }
  }

  async function remove() {
    setMessage(null);
    try {
      const { response, error } = await api.DELETE("/api/v1/listings/{listing_id}/contact", {
        params: { path },
      });
      if (!response.ok) {
        setMessage({ ok: false, key: "contact.form.failed", error });
        return;
      }
      setSaved({ available: false, demo: false });
      setMessage({ ok: true, key: "contact.form.removed" });
    } catch {
      setMessage({ ok: false, key: "error.server" });
    }
  }

  if (saved === null || saved === "failed" || saved.demo) return null;
  return (
    <div className="panel">
      <h2>{t("contact.form.title")}</h2>
      <p className="muted">{t("contact.form.lead")}</p>
      <form
        key={saved.phone ?? "none"}
        className="stack"
        aria-label={t("contact.form.title")}
        onSubmit={(e) => void save(e)}
      >
        <label>
          {t("contact.form.name")}
          <input
            name="contact_name"
            required
            minLength={2}
            maxLength={80}
            defaultValue={saved.name ?? ""}
          />
        </label>
        <label>
          {t("contact.form.phone")}
          <input
            name="contact_phone"
            type="tel"
            inputMode="tel"
            required
            maxLength={32}
            placeholder="+7"
            defaultValue={saved.phone ?? ""}
          />
        </label>
        <label className="checkbox">
          <input type="checkbox" name="consent" required />
          {t("contact.form.consent")}
        </label>
        <div className="actions contact-form-actions">
          <button type="submit">{t("contact.form.save")}</button>
          {saved.available ? (
            <button type="button" className="secondary" onClick={() => void remove()}>
              {t("contact.form.remove")}
            </button>
          ) : null}
        </div>
      </form>
      {message ? (
        <p
          className={`notice contact-message ${message.ok ? "notice-ok" : "notice-error"}`}
          role="status"
        >
          {apiError(t, message.error, message.key, {
            name: "contact.form.name",
            phone: "contact.form.phone",
          })}
        </p>
      ) : null}
    </div>
  );
}
