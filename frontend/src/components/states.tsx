import { useEffect } from "react";
import type { ReactNode } from "react";
import { useI18n } from "../i18n/i18n";

/** Unique document title per page (WCAG 2.4.2). */
export function usePageTitle(title: string): void {
  useEffect(() => {
    document.title = title.startsWith("Turaq") ? title : `${title} · Turaq`;
  }, [title]);
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <div className="notice notice-error" role="alert">
      <p>{message}</p>
      {onRetry ? (
        <button type="button" className="secondary" onClick={onRetry}>
          {t("common.retry")}
        </button>
      ) : null}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <p className="empty-title">{title}</p>
      {children}
    </div>
  );
}

/** Placeholder blocks while data loads; the text is what assistive technology reads. */
export function Skeleton({ label, cards = 1 }: { label: string; cards?: number }) {
  return (
    <div className="skeletons">
      <span className="visually-hidden">{label}</span>
      {Array.from({ length: cards }, (_, i) => (
        <div key={i} className="skeleton" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
      ))}
    </div>
  );
}
