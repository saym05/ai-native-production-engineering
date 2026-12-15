"""The password-recovery mail: a branded HTML message with a plain-text twin, in three languages.

Pure functions, no I/O. The HTML uses a table layout and inline styles, which mail programs render
alike, and no pictures: nothing is fetched from a server when the mail is opened, so it looks the
same offline and tells the sender nothing about the reader. Colours come from the site's tokens.

The Russian and Kazakh texts have not been read by a native speaker yet.
"""

from dataclasses import dataclass
from html import escape

# The site's colours (frontend/src/styles.css).
BG = "#ebe6de"
CARD = "#f7f4ef"
INK = "#2c1d14"
MUTED = "#5f5249"
LINE = "#d9cfc2"
ACCENT = "#4a3224"

LANGUAGES = ("ru", "kk", "en")


@dataclass(frozen=True)
class Words:
    subject: str
    preheader: str
    title: str
    intro: str
    button: str
    fallback: str
    expiry: str  # {when} is "30 minutes" in the reader's language
    ignore: str
    footer: str
    tagline: str


WORDS = {
    "ru": Words(
        subject="Turaq: новый пароль",
        preheader="Ссылка для создания нового пароля. Она действует ограниченное время.",
        title="Новый пароль для Turaq",
        intro="Вы попросили сменить пароль. Нажмите кнопку и придумайте новый.",
        button="Задать новый пароль",
        fallback="Если кнопка не открывается, скопируйте эту ссылку в адресную строку браузера:",
        expiry="Ссылка действует {when} и только один раз.",
        ignore=(
            "Если вы не просили менять пароль, ничего делать не нужно: прежний пароль "
            "остаётся в силе."
        ),
        footer="Это письмо отправлено автоматически, отвечать на него не нужно.",
        tagline="Долгосрочная аренда в Казахстане",
    ),
    "kk": Words(
        subject="Turaq: жаңа құпия сөз",
        preheader="Жаңа құпия сөз жасауға арналған сілтеме. Ол шектеулі уақыт жұмыс істейді.",
        title="Turaq үшін жаңа құпия сөз",
        intro="Сіз құпия сөзді ауыстыруды сұрадыңыз. Батырманы басып, жаңасын ойлап табыңыз.",
        button="Жаңа құпия сөз орнату",
        fallback="Батырма ашылмаса, мына сілтемені браузердің мекенжай жолағына көшіріңіз:",
        expiry="Сілтеме {when} бойы және бір рет қана жұмыс істейді.",
        ignore=(
            "Құпия сөзді өзгертуді сұрамаған болсаңыз, ештеңе істеудің қажеті жоқ: бұрынғы "
            "құпия сөз өз күшінде қалады."
        ),
        footer="Бұл хат автоматты түрде жіберілді, оған жауап берудің қажеті жоқ.",
        tagline="Қазақстандағы ұзақ мерзімді жалдау",
    ),
    "en": Words(
        subject="Turaq: a new password",
        preheader="A link to set a new password. It works for a limited time.",
        title="A new password for Turaq",
        intro="You asked to change your password. Press the button and choose a new one.",
        button="Set a new password",
        fallback="If the button does not open, copy this link into your browser's address bar:",
        expiry="The link works once, for {when}.",
        ignore=(
            "If you did not ask for this, you can ignore the message: your current password "
            "stays as it is."
        ),
        footer="This message was sent automatically; there is no need to reply.",
        tagline="Long-term rentals in Kazakhstan",
    ),
}


def minutes(lang: str, n: int) -> str:
    """ "30 минут", "1 минуту", "2 минуты", "30 минут", "1 minute"."""
    if lang == "ru":
        if n % 10 == 1 and n % 100 != 11:
            return f"{n} минуту"
        if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
            return f"{n} минуты"
        return f"{n} минут"
    if lang == "kk":
        return f"{n} минут"
    return f"{n} minute" if n == 1 else f"{n} minutes"


def reset_mail(lang: str, link: str, minutes_valid: int, site: str) -> tuple[str, str, str]:
    """Subject, plain text and HTML of the recovery mail. An unknown language falls back to English."""
    w = WORDS.get(lang, WORDS["en"])
    lang = lang if lang in WORDS else "en"
    expiry = w.expiry.format(when=minutes(lang, minutes_valid))
    text = (
        f"{w.title}\n\n{w.intro}\n\n{link}\n\n{expiry}\n{w.ignore}\n\n"
        f"--\nTuraq. {w.tagline}\n{site}\n{w.footer}\n"
    )
    return w.subject, text, _html(lang, w, link, expiry, site)


def _html(lang: str, w: Words, link: str, expiry: str, site: str) -> str:
    href = escape(link, quote=True)
    font = "Helvetica Neue,Helvetica,Arial,sans-serif"
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>{escape(w.subject)}</title>
</head>
<body style="margin:0;padding:0;background:{BG};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:{BG};">{escape(w.preheader)}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:{BG};">
<tr><td align="center" style="padding:32px 16px;">
<table role="presentation" width="560" cellspacing="0" cellpadding="0" style="width:100%;max-width:560px;">
<tr><td style="padding:0 8px 20px 8px;font-family:{font};font-size:20px;letter-spacing:0.28em;color:{INK};">TURAQ</td></tr>
<tr><td style="background:{CARD};border:1px solid {LINE};border-radius:20px;padding:36px 32px;font-family:{font};color:{INK};">
<h1 style="margin:0 0 14px 0;font-size:26px;line-height:1.2;font-weight:400;color:{INK};">{escape(w.title)}</h1>
<p style="margin:0 0 26px 0;font-size:16px;line-height:1.55;color:{INK};">{escape(w.intro)}</p>
<table role="presentation" cellspacing="0" cellpadding="0"><tr><td style="border-radius:999px;background:{ACCENT};">
<a href="{href}" style="display:inline-block;padding:14px 28px;font-family:{font};font-size:16px;font-weight:600;color:#ffffff;text-decoration:none;border-radius:999px;">{escape(w.button)}</a>
</td></tr></table>
<p style="margin:26px 0 6px 0;font-size:13px;line-height:1.5;color:{MUTED};">{escape(w.fallback)}</p>
<p style="margin:0 0 22px 0;font-size:13px;line-height:1.5;word-break:break-all;"><a href="{href}" style="color:{ACCENT};">{escape(link)}</a></p>
<p style="margin:0 0 8px 0;font-size:14px;line-height:1.5;color:{INK};">{escape(expiry)}</p>
<p style="margin:0;font-size:14px;line-height:1.5;color:{MUTED};">{escape(w.ignore)}</p>
</td></tr>
<tr><td style="padding:20px 8px 0 8px;font-family:{font};font-size:12px;line-height:1.6;color:{MUTED};">
Turaq &middot; {escape(w.tagline)}<br>
<a href="{escape(site, quote=True)}" style="color:{MUTED};">{escape(site)}</a><br>
{escape(w.footer)}
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""
