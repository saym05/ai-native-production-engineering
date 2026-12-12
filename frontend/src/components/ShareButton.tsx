import { useState } from "react";
import type { Listing } from "../api/client";
import { formatKzt } from "../format";
import { shareLink, track } from "../funnel";
import { useI18n } from "../i18n/i18n";

/** Sends someone the full monthly cost of a flat, not just the rent. */
export function ShareButton({ listing }: { listing: Listing }) {
  const { t } = useI18n();
  const [state, setState] = useState<"idle" | "copied" | "manual">("idle");
  const cost = listing.cost;
  const message = t("share.text", {
    title: listing.title,
    total:
      formatKzt(cost.monthly_total_kzt) +
      (cost.monthly_total_complete ? "" : t("cost.plusUtilities")),
    moveIn: formatKzt(cost.move_in_kzt),
  });
  const telegram = new URL("https://t.me/share/url");
  telegram.searchParams.set("url", shareLink(listing.id, "telegram"));
  telegram.searchParams.set("text", message);

  async function share() {
    const native = typeof navigator.share === "function";
    const url = shareLink(listing.id, native ? "native" : "copy");
    try {
      if (native) {
        await navigator.share({ title: listing.title, text: message, url });
      } else {
        await navigator.clipboard.writeText(`${message}\n${url}`);
        setState("copied");
      }
      track("share");
    } catch (error) {
      // Closing the native share sheet is not a failure; anything else shows the link to copy.
      if (!(error instanceof DOMException && error.name === "AbortError")) setState("manual");
    }
  }

  return (
    <div className="share">
      <div className="actions">
        <button type="button" className="secondary" onClick={() => void share()}>
          {t("share.button")}
        </button>
        <a
          className="button-link"
          href={telegram.toString()}
          target="_blank"
          rel="noopener noreferrer"
          onClick={() => {
            track("share");
          }}
        >
          {t("share.telegram")}
        </a>
      </div>
      {state === "copied" ? (
        <p className="success" role="status">
          {t("share.copied")}
        </p>
      ) : null}
      {state === "manual" ? (
        <label>
          {t("share.manual")}
          <input readOnly value={shareLink(listing.id, "copy")} />
        </label>
      ) : null}
    </div>
  );
}
