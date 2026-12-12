import { LOCALES, plural, translator, type Lang } from "./i18n/i18n";

const NBSP = String.fromCharCode(0xa0);

/** 250000 -> "250 000 KZT" with non-breaking spaces, identical in every runtime (no ICU dependence). */
export function formatKzt(amount: number): string {
  const sign = amount < 0 ? "-" : "";
  const digits = Math.abs(Math.round(amount)).toString();
  const grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, NBSP);
  return `${sign}${grouped}${NBSP}KZT`;
}

export function formatRooms(rooms: number, lang: Lang = "en"): string {
  return rooms === 0 ? translator(lang)("rooms.studio") : plural(lang, "rooms", rooms);
}

// Chromium has no Kazakh locale data for dates, so Kazakh is formatted here.
const KK_MONTHS = [
  ...["қаңтар", "ақпан", "наурыз", "сәуір", "мамыр", "маусым"],
  ...["шілде", "тамыз", "қыркүйек", "қазан", "қараша", "желтоқсан"],
];
const KK_MONTHS_SHORT = [
  ...["қаң.", "ақп.", "нау.", "сәу.", "мам.", "мау."],
  ...["шіл.", "там.", "қыр.", "қаз.", "қар.", "жел."],
];
const KK_WEEKDAYS = ["жс", "дс", "сс", "ср", "бс", "жм", "сб"];

export function formatDate(iso: string, lang: Lang = "en"): string {
  if (lang === "kk") {
    const d = new Date(iso);
    return `${d.getFullYear()} ж. ${d.getDate()} ${KK_MONTHS[d.getMonth()]}`;
  }
  return new Date(iso).toLocaleDateString(LOCALES[lang], {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

export function formatDateTime(iso: string, lang: Lang = "en"): string {
  if (lang === "kk") {
    const d = new Date(iso);
    const day = `${d.getDate()} ${KK_MONTHS_SHORT[d.getMonth()]}`;
    return `${KK_WEEKDAYS[d.getDay()]}, ${day}, ${formatTime(iso, lang)}`;
  }
  return new Date(iso).toLocaleString(LOCALES[lang], {
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatTime(iso: string, lang: Lang = "en"): string {
  if (lang === "kk") {
    const d = new Date(iso);
    return [d.getHours(), d.getMinutes()].map((n) => String(n).padStart(2, "0")).join(":");
  }
  return new Date(iso).toLocaleTimeString(LOCALES[lang], { hour: "2-digit", minute: "2-digit" });
}

export function formatDistance(meters: number, lang: Lang = "en"): string {
  const t = translator(lang);
  return meters < 1000
    ? t("unit.m", { n: meters })
    : t("unit.km", { n: (meters / 1000).toFixed(1) });
}
