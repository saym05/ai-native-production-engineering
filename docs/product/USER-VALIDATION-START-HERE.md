# User validation: start here

For the team. You need a phone, a shared spreadsheet and about two evenings. No technical knowledge is needed.

**17 December.** See the [product index](README.md) for the 15 interviews and three written weekly commitments. The [external pilot](pilot-2026-12-17.md) had 19 verified participants at 18:43 Almaty time. Collect follow-up evidence with consent.

## What the course asks for

| Requirement | Target | Where the result goes |
|---|---|---|
| Mom Test interviews (1.3) | 15 real target users: at least 10 renters, 5 listers | [cusdev-log.md](cusdev-log.md), then [cusdev-synthesis.md](cusdev-synthesis.md) |
| Demand proof (1.4) | 3 methods | [validation/](validation/), [anti-wrapper.md](anti-wrapper.md) |
| Real external users (1.5) | 20 people outside the course | usage events in the app, your log |
| Feedback-to-ship cycles (1.5) | 3, each within 24 hours | [CHANGELOG.md](../../CHANGELOG.md) |

Classmates, friends and family who are not looking for a flat or renting one out do not count.

## The six steps

1. **Recruit** with the messages below. Ask for 15 minutes about their last flat search. Do not mention the app.
2. **Interview** using [cusdev-script.md](cusdev-script.md) (English and Russian; Kazakh below). Read the consent line first.
3. **Log** each interview the same day in [cusdev-log.md](cusdev-log.md). No names, phones or addresses.
4. **Ask for one commitment** at the end (section 6 of the script).
5. **Decide** after 15 interviews using [kill-criteria.md](kill-criteria.md). Do not change the thresholds.
6. **Invite** people who committed to try the app, watch them use it without helping, and write down where they stop.

Every change to the repository still goes through a labelled GitHub Issue. Add interview rows in one Issue per batch.

## Recruitment messages

Post only in chats whose rules allow it. Send from your own account.

**Russian**

> Здравствуйте! Мы студенты и изучаем, как люди снимают жильё в Алматы. Если вы за последние 6 месяцев искали или сдавали квартиру, расскажите об этом: 15 минут, звонок или встреча. Ничего не продаём, имя не записываем. Напишите мне, если готовы.

**Kazakh (needs review by a native speaker before sending)**

> Сәлеметсіз бе! Біз студентпіз, Алматыда адамдар пәтерді қалай жалдайтынын зерттеп жатырмыз. Соңғы 6 айда пәтер іздеген немесе жалға берген болсаңыз, 15 минут сөйлесе аламыз ба? Ештеңе сатпаймыз, атыңызды жазбаймыз.

**English**

> Hi! We are students studying how people rent flats in Almaty. If you searched for a flat or rented one out in the last 6 months, could we talk for 15 minutes? We are not selling anything and we do not record your name.

## Kazakh interview questions

Draft translation of the core questions. **A Kazakh speaker on the team must check it before use.** The numbering matches the script.

| # | Сұрақ |
|---|---|
| Opening | Уақытыңызға рақмет. Біз студентпіз, адамдардың Алматыда пәтерді қалай жалдайтынын зерттеп жатырмыз. Дұрыс не бұрыс жауап жоқ. Ештеңе сатпаймыз. Жазып алуға бола ма? Атыңызды өшіреміз. |
| R1 | Соңғы рет пәтерді қалай іздегеніңізді айтып беріңізші. Ол қашан болды, неден басталды? |
| R2 | Қайдан іздедіңіз? Қандай сайттар, қосымшалар, чаттар немесе адамдар? |
| R3 | Қанша хабарландыру бойынша хабарластыңыз? Нешеуін барып көрдіңіз? |
| R4 | Бүкіл іздеу қанша уақытқа созылды? |
| R5 | Кіргенде не төледіңіз? Жалдау ақысы, депозит, комиссия, тағы басқа? |
| R6 | Қазір ай сайын коммуналдық қызметтерді қосқанда қанша төлейсіз? Бұл соманы қашан білдіңіз? |
| R7 | Толығырақ білгеннен кейін бас тартқан хабарландыру болды ма? Неге? |
| R8 | Сәтсіз өткен пәтер көру туралы айтып беріңізші. Не болды? |
| R9 | Келесі жолы ондай болмас үшін не істедіңіз? |
| R10 | Іздеуді жеңілдету үшін ақша жұмсадыңыз ба? Қанша? |
| P1 | Соңғы рет пәтерді жалға қалай бергеніңізді айтып беріңізші. |
| P2 | Хабарландыруды қайда жарияладыңыз? Ақы төледіңіз бе? Қанша? |
| P3 | Қанша адам хабарласты? Нешеуі келіп көрді? |
| P4 | Көруге дейін адамдар қандай сұрақтарды жиі қояды? |
| P5 | Көру уақытын қалай келістіңіздер? Не дұрыс болмады? |

## Survey (Google Forms-ready)

A survey supports the interviews; it does not replace them. Create a form, paste these, do not collect emails.

1. In the last 6 months did you search for a flat or room for a month or longer? (Yes / No; "No" ends the form)
2. City (Almaty / Astana / Other)
3. Where did you search? (checkboxes: Krisha.kz, OLX, Telegram chats, agent, friends, other)
4. How many listings did you contact? (number)
5. How much did you pay at move-in in total, in KZT? (number)
6. Was any cost higher than you expected, or unknown until you contacted the lister? (No / Utilities / Deposit / Commission / Other)
7. Describe the last time that happened. (long text)
8. Did you ever travel to a viewing for a flat that was already rented or where nobody came? (Yes / No)
9. May we contact you for a 15-minute call? If yes, leave a Telegram handle. (optional, short text)

Keep handles only in a private team file. Never copy them into GitHub.

## Product test (watch, do not help)

Ask the person to think aloud:

1. Find a flat you could afford with a total monthly cost under your budget.
2. What would you pay on the day you move in?
3. Book a time to view it.

Write down: finished or not, seconds taken, where they stopped, their words. Then ask: "What did you expect to happen here?"

**Feedback form:** What were you trying to do? What happened? What did you expect? May we message you when it is fixed?

The session protocol, source links and the activation and iteration logs are in
[product-testing.md](product-testing.md). To get the form without pasting questions by hand, run
[validation/feedback-form.gs](validation/feedback-form.gs) at script.google.com.

## Other experiments

| Experiment | File | Needs from you |
|---|---|---|
| Concierge pilot with 5 people | [validation/concierge-pilot.md](validation/concierge-pilot.md) | answer their listings by hand for a week |
| Fake-door page | [validation/fake-door.md](validation/fake-door.md) | a public URL and a place to share it |
| Letters of intent | [validation/loi-template.md](validation/loi-template.md) | 3 signatures from listers or agencies |
| Willingness to pay | interview R10 and P2 (past spend only) | nothing extra |

The [three written commitments](validation/design-partners.md) document weekly testing. The experiments above are options for further evidence.

## Feedback-to-ship in under 24 hours

1. Open an Issue labelled `product` with the anonymised feedback and the time you received it.
2. Fix it on a branch, merge the PR.
3. Add a line to `CHANGELOG.md` with both times.
4. Tell the person it shipped.
