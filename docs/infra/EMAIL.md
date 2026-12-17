# Password-reset mail: what real delivery needs

Issue #141.

## Why nothing arrived

The stack sent every message to **Mailpit**, a local test inbox (`http://localhost:8025`). That is the
default in `docker-compose.yml` so that nothing leaves a developer machine by accident. With no real
mail server named, no message can reach Gmail, Mail.ru or Yandex. In addition the sender was
`no-reply@turaq.invalid` (a domain that cannot exist) and the link base defaulted to a local address.
The route answers "202" whether or not mail was sent, on purpose: it must not reveal which addresses have
accounts. A failure is only written to the API log (`reset mail for user N not sent`).

## What has to be provided

Turaq speaks SMTP, so any provider works (Brevo, Mailgun, Postmark, Amazon SES, Resend, a company
mail server). Choosing and paying for one is the client's decision; Turaq stores nothing but the
settings below.

| Setting | Example | Where it comes from |
|---|---|---|
| `TURAQ_SMTP_HOST` | `smtp.provider.example` | provider's SMTP page |
| `TURAQ_SMTP_PORT` | `587` (or `465`) | provider's SMTP page |
| `TURAQ_SMTP_SECURITY` | `starttls` for 587, `tls` for 465 | provider's SMTP page |
| `TURAQ_SMTP_USERNAME` | account or API user | provider |
| `TURAQ_SMTP_PASSWORD` | SMTP key or password. **Secret** | provider |
| `TURAQ_MAIL_FROM` | `Turaq <no-reply@your-domain>` | a sender the provider has verified, on a domain the client owns |
| `TURAQ_PUBLIC_URL` | `https://your-domain` | the public address of the site, with `https` |

And in the domain's DNS, the records the provider lists: **SPF**, **DKIM** and a **DMARC** record.
Without them the big mail services put the message in spam or reject it, even if the provider accepts it.

## Where the values go

- Local or single server: the `.env` file next to `docker-compose.yml` (see `.env.example`; the file is
  git-ignored). Then `docker compose --profile web up -d`.
- Kubernetes: the optional keys `smtp-host`, `smtp-port`, `smtp-security`, `smtp-username`,
  `smtp-password`, `mail-from` and `public-url` of the Secret `turaq-secrets`, then restart the API.
  Never put the password in a manifest or in git ([secrets.md](secrets.md)).

## Proving that it works

1. On the server, with the settings in place:
   `docker compose exec api python -m scripts.send_test_mail you@your-domain.example ru`
   It prints the settings without the password, names every problem it sees, and then either
   `ACCEPTED` (the provider took the message) or the exact error.
2. Open the inbox. Check the **spam folder**, the sender name and that the button opens the right site.
3. Use "Forgot password?" on the site for a real account, open the link, set a password, log in.
4. Send step 1 to a Gmail address and a Mail.ru or Yandex address too: they filter differently.

On start the API logs a `mail setup:` warning for every problem it can see in a deployed environment
(not `local` or `compose`): no host, a local test host, a sender on a made-up domain, an `http` or
local public URL, or `starttls`/`tls` turned off.

## What was tested here, and what was not

Tested: the whole flow against a real SMTP server speaking the protocol (Mailpit, caught locally):
request, message in all three languages as HTML and text, link, new password, old link dead, old
sessions ended. Unit tests cover the settings checks, the multipart message and the failure paths.
**Not tested: delivery to a real inbox**, because no provider credentials exist in this project.
Until step 1 above prints `ACCEPTED` and the message is seen in an inbox, do not say that mail works.

The Russian and Kazakh wording has not been read by a native speaker.

## Troubleshooting

| What you see | Cause |
|---|---|
| nothing in any inbox, API log says `not sent: smtp: not configured` | `TURAQ_SMTP_HOST` is empty |
| `smtp: SMTPAuthenticationError` | wrong username or key, or the provider wants an app password |
| `smtp: SMTPSenderRefused` or `SMTPRecipientsRefused` | the sender is not verified at the provider, or a sandbox account may only send to verified addresses |
| `smtp: TimeoutError` or `ConnectionRefusedError` | wrong port or security mode, or the host blocks outgoing port 587/465 |
| accepted but in spam | SPF, DKIM or DMARC missing for the sender domain |
| link opens `localhost` | `TURAQ_PUBLIC_URL` is not set to the public address |
| "link is invalid or has expired" | older than 30 minutes, already used, or the password was already changed with another link (asking for a new link alone does not cancel earlier ones) |
