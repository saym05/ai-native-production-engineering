import { useI18n } from "../i18n/i18n";

/** Said quietly, but always: what is invented and what the photographs are not. */
export function Disclosure({ photos }: { photos: string }) {
  const { t } = useI18n();
  return (
    <p className="disclosure">
      {import.meta.env.VITE_DEMO_DATA === "1" ? `${t("app.demo")} ` : null}
      {photos}
    </p>
  );
}
