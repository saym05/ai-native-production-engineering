import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type Listing } from "../api/client";
import { useAuth } from "../auth";
import { EmptyState, ErrorState, Skeleton, usePageTitle } from "../components/states";
import { formatDate, formatKzt } from "../format";
import { useI18n } from "../i18n/i18n";

type Watched = { id: number; listingId: number; since: string; listing: Listing | null };

async function loadAlerts(): Promise<Watched[] | null> {
  try {
    const { data } = await api.GET("/api/v1/me/alerts");
    if (data === undefined) return null;
    return await Promise.all(
      data.map(async (a) => {
        const listing = await api.GET("/api/v1/listings/{listing_id}", {
          params: { path: { listing_id: a.listing_id } },
        });
        return {
          id: a.id,
          listingId: a.listing_id,
          since: a.created_at,
          listing: listing.data ?? null,
        };
      }),
    );
  } catch {
    return null;
  }
}

export function TelegramPanel({ linked }: { linked: boolean }) {
  const { t } = useI18n();
  const [url, setUrl] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [status, setStatus] = useState<"waiting" | "error" | "idle">("idle");
  const connected = linked || confirmed;

  const check = useCallback(async () => {
    try {
      const { data } = await api.GET("/api/v1/me");
      if (data?.telegram_linked) {
        setConfirmed(true);
        setUrl("");
      } else setStatus(data ? "waiting" : "error");
    } catch {
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    if (connected) return;
    function onReturn() {
      if (!document.hidden) void check();
    }
    const initial = window.setTimeout(onReturn, 0);
    window.addEventListener("focus", onReturn);
    document.addEventListener("visibilitychange", onReturn);
    return () => {
      window.clearTimeout(initial);
      window.removeEventListener("focus", onReturn);
      document.removeEventListener("visibilitychange", onReturn);
    };
  }, [connected, check]);

  async function connect() {
    setBusy(true);
    setFailed(false);
    setStatus("idle");
    setUrl("");
    // Reserve the tab during the click. A blocked popup still leaves a usable link.
    const tab = window.open("about:blank", "_blank");
    try {
      if (tab) tab.opener = null;
      const { data } = await api.POST("/api/v1/me/telegram-link");
      if (!data?.code) throw new Error("Missing link code");
      const link = "https://t.me/turaqalertbot?start=" + encodeURIComponent(data.code);
      setUrl(link);
      if (tab && !tab.closed) tab.location.replace(link);
    } catch {
      tab?.close();
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="telegram-title">
      <h2 id="telegram-title">{t("telegram.title")}</h2>
      <p role="status">{t(connected ? "telegram.linked" : "telegram.notLinked")}</p>
      {!connected && <>
        <button type="button" className="secondary" disabled={busy} onClick={() => void connect()}>
          {t(url ? "telegram.retry" : "telegram.getCode")}
        </button>
        {url && <>
          <p><a href={url} target="_blank" rel="noopener noreferrer">@turaqalertbot</a> · {t("telegram.instructions")}</p>
          <button type="button" className="secondary" onClick={() => void check()}>{t("telegram.check")}</button>
          {status !== "idle" && <p role="status">{t(status === "error" ? "telegram.checkFailed" : "telegram.waiting")}</p>}
        </>}
        {failed && <ErrorState message={t("telegram.failed")} />}
      </>}
    </section>
  );
}

export function AlertsPage() {
  const { user } = useAuth();
  const { lang, t } = useI18n();
  const [alerts, setAlerts] = useState<Watched[] | null | "failed">(null);
  usePageTitle(t("alerts.title"));

  const reload = useCallback(
    () =>
      loadAlerts().then((r) => {
        setAlerts(r ?? "failed");
      }),
    [],
  );

  useEffect(() => {
    void reload();
  }, [reload]);

  return (
    <section className="stack">
      <div>
        <h1>{t("alerts.title")}</h1>
        <p className="lead">{t("alerts.lead")}</p>
      </div>
      {alerts === null ? <Skeleton label={t("common.loading")} /> : null}
      {alerts === "failed" ? (
        <ErrorState message={t("alerts.loadFailed")} onRetry={() => void reload()} />
      ) : null}
      {Array.isArray(alerts) && alerts.length === 0 ? (
        <EmptyState title={t("alerts.empty.title")}>
          <p>
            <Link to="/">{t("bookings.empty.link")}</Link>
            {t("alerts.empty.rest")}
          </p>
        </EmptyState>
      ) : null}
      {Array.isArray(alerts) && alerts.length > 0 ? (
        <ul className="watched" data-stagger>
          {alerts.map((a) => (
            <li key={a.id} className="panel">
              <Link to={`/listings/${a.listingId}`}>
                {a.listing?.title ?? t("bookings.listingRef", { id: a.listingId })}
              </Link>
              {a.listing ? (
                <p className="watched-total">
                  {t("cost.total")}: <strong>{formatKzt(a.listing.cost.monthly_total_kzt)}</strong>
                  {a.listing.cost.monthly_total_complete ? "" : t("cost.plusUtilities")}
                </p>
              ) : null}
              <p className="muted">{t("alerts.since", { date: formatDate(a.since, lang) })}</p>
            </li>
          ))}
        </ul>
      ) : null}
      {user ? <TelegramPanel key={user.id} linked={user.telegram_linked} /> : null}
    </section>
  );
}
