import { LANGS, useI18n, type Lang } from "../i18n/i18n";

// Each language is named in itself and marked with `lang`, so screen readers pronounce it right.
const NAMES: Record<Lang, string> = { ru: "Русский", kk: "Қазақша", en: "English" };

export function LanguageSwitcher() {
  const { lang, setLang, t } = useI18n();
  return (
    <div className="lang-switcher" role="group" aria-label={t("lang.label")}>
      {LANGS.map((code) => (
        <button
          key={code}
          type="button"
          lang={code}
          aria-pressed={code === lang}
          onClick={() => {
            setLang(code);
          }}
        >
          {NAMES[code]}
        </button>
      ))}
    </div>
  );
}
