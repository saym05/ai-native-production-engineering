import { useI18n } from "../i18n/i18n";

/** One quiet line, and only while invented listings are on the screen. */
export function Disclosure({ show }: { show: boolean }) {
  const { t } = useI18n();
  if (!show) return null;
  return <p className="disclosure">{t("app.demo")}</p>;
}
