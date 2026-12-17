# Customer Development Interview Script (Mom Test)

- Issue: #9
- Requirement: 1.3
- Based on Rob Fitzpatrick, *The Mom Test*: talk about the interviewee's life and past behavior, never pitch first, ask for commitment, treat compliments as zero signal.
- Languages: English and Russian. Use the language the interviewee prefers. Kazakh draft of the core questions: [USER-VALIDATION-START-HERE.md](USER-VALIDATION-START-HERE.md#kazakh-interview-questions); a Kazakh speaker on the team must check it before use.
- Results go to `cusdev-log.md`. Kill thresholds are fixed in `kill-criteria.md` (issue #8) before the first interview.

## 0. Rules for the interviewer

1. Do not mention Turaq, an app, or an idea until the last section, and only if asked.
2. Ask about the last specific time, not about "usually" or "would you".
3. When you hear a general statement ("it is always expensive"), ask for the last concrete example.
4. When you hear a number, write it down exactly as said. Do not round.
5. When you hear a compliment ("good idea"), do not record it as a signal. Steer back to past behavior.
6. Silence is fine. Let the person finish.
7. One interviewer asks, a second person (if present) writes notes. Record audio only with explicit consent (see `cusdev-log.md`).

## 1. Screener (ask before the interview; stop if the person does not qualify)

**17 December 2026 · seven-city follow-up (#148).** For new interviews and dated follow-ups, accept Almaty, Astana, Shymkent, Karaganda, Aktobe, Pavlodar and Kaskelen. Record the city of the search or letting. Keep the other criteria unchanged.

For the original hypothesis and its pre-set thresholds, S2 and L2 remain limited to Almaty or Astana. Ask all questions. Record answers in the log even for excluded people, with status "excluded".

### Renter persona

| # | English | Русский | Qualifies if |
|---|---|---|---|
| S1 | In the last 6 months, did you look for a flat or room to rent for a month or longer? | За последние 6 месяцев вы искали квартиру или комнату в аренду на месяц или дольше? | Yes |
| S2 | In which city did you search? | В каком городе вы искали жильё? | One of the seven cities above |
| S3 | Were you the person who searched and decided, or did someone else do it for you? | Вы сами искали и принимали решение, или это делал кто-то другой? | Searched personally (alone or with a co-renter) |
| S4 | Are you a member of our course team, or a close friend or family member of one? | Вы участник нашей команды по курсу, или близкий друг или родственник участника? | No |

### Lister persona

| # | English | Русский | Qualifies if |
|---|---|---|---|
| L1 | In the last 6 months, did you rent out a flat or room for a month or longer, as owner or agent? | За последние 6 месяцев вы сдавали квартиру или комнату на месяц или дольше, как собственник или агент? | Yes |
| L2 | In which city did you rent it out? | В каком городе вы сдавали жильё? | One of the seven cities above |
| L3 | Are you a member of our course team, or a close friend or family member of one? | Вы участник нашей команды по курсу, или близкий друг или родственник участника? | No |

People who fail any screener question are excluded and do not count toward the 15 interviews (requirement 1.3). This removes classmates, friends and family who are not genuine target users. When in doubt, exclude.

## 2. Opening (both personas)

- EN: "Thanks for your time. We are students studying how people rent flats in your city. There are no right answers. We will not sell you anything. Can we take notes? We will remove your name."
- RU: "Спасибо за время. Мы студенты и изучаем, как люди снимают жильё в вашем городе. Правильных ответов нет. Мы ничего не продаём. Можно мы будем делать заметки? Имя мы уберём."

## 3. Renter questions (past behavior only)

| # | English | Русский | Listen for |
|---|---|---|---|
| R1 | Walk me through the last time you looked for a flat. When was it and how did it start? | Расскажите, как вы в последний раз искали квартиру. Когда это было и с чего началось? | Trigger, date, urgency |
| R2 | Where did you look? Which sites, apps, chats or people? | Где вы искали? Какие сайты, приложения, чаты или люди? | Channels, status quo |
| R3 | How many listings did you contact? How many did you go to see? | Сколько объявлений вы обзвонили или написали? Сколько квартир посмотрели вживую? | Count of contacts and viewings |
| R4 | How long did the whole search take, from first look to signing? | Сколько времени занял весь поиск, от первого просмотра объявлений до договора? | Time cost |
| R5 | What did you pay at move-in? Rent, deposit, commission, anything else? | Что вы заплатили при заселении? Аренда, депозит, комиссия, что-то ещё? | Exact amounts in KZT |
| R6 | What do you pay each month now, including utilities? When did you learn that number? | Сколько вы платите каждый месяц сейчас, вместе с коммунальными? Когда вы узнали эту сумму? | Cost surprise, timing |
| R7 | Was there a listing you dropped after you learned more? What made you drop it? | Было ли объявление, от которого вы отказались, когда узнали подробности? Почему? | Hidden cost, bait listings |
| R8 | Tell me about a viewing that went wrong. What happened? | Расскажите про просмотр, который прошёл плохо. Что случилось? | No-shows, already rented, wasted trips |
| R9 | What did you do to avoid that next time? | Что вы сделали, чтобы в следующий раз этого избежать? | Workarounds |
| R10 | Did you spend money to make the search easier? For example an agent or a paid service. How much? | Вы тратили деньги, чтобы облегчить поиск? Например, агент или платный сервис. Сколько? | Willingness to pay, proven by past spend |
| R11 | Who else was involved in the decision? Parents, partner, employer? | Кто ещё участвовал в решении? Родители, партнёр, работодатель? | Payer vs user |

## 4. Lister questions (past behavior only)

| # | English | Русский | Listen for |
|---|---|---|---|
| P1 | Walk me through the last time you rented out a flat. When was it? | Расскажите, как вы в последний раз сдавали квартиру. Когда это было? | Date, context |
| P2 | Where did you post it? Did you pay for posting or promotion? How much? | Где вы разместили объявление? Платили за размещение или продвижение? Сколько? | Channels, spend |
| P3 | How many people contacted you? How many came to see it? | Сколько человек к вам обратились? Сколько пришли смотреть? | Lead volume |
| P4 | What questions did people ask most often before a viewing? | Какие вопросы вам чаще всего задавали до просмотра? | Cost questions (utilities, deposit) |
| P5 | How did you arrange viewing times? What went wrong? | Как вы договаривались о времени просмотров? Что шло не так? | No-shows, scheduling effort |
| P6 | How did you decide the deposit and the commission? | Как вы определили размер депозита и комиссии? | Pricing practice |
| P7 | How long was the flat empty between tenants? What did that cost you? | Сколько квартира стояла пустой между жильцами? Во сколько это вам обошлось? | Vacancy cost |

## 5. Banned questions (never ask)

| Banned | Why | Ask instead |
|---|---|---|
| "Would you use an app that shows the total monthly cost?" / "Вы бы пользовались приложением, которое...?" | Hypothetical; people say yes to be polite | R5, R6, R7 |
| "Would you pay for...?" / "Вы бы заплатили за...?" | Future promise, zero signal | R10 |
| "Do you think this is a good idea?" / "Как вам идея?" | Asks for a compliment | Do not ask |
| "Isn't it annoying when landlords hide the commission?" / "Вас же раздражает, когда скрывают комиссию?" | Leading; puts the answer in their mouth | R7 |
| "How much would you pay?" / "Сколько бы вы заплатили?" | Hypothetical pricing | R5, R10 (what they did pay) |
| "What features do you want?" / "Какие функции вам нужны?" | Users are bad at designing products | R8, R9 (what they actually did) |
| Any sentence that starts with "Imagine..." / "Представьте..." | Hypothetical | Ask about the last time |

## 6. Asking for a commitment (end of interview)

Only after all past-behavior questions. Ask for one concrete next step. Record exactly what was agreed in the log column "Commitment obtained".

| Commitment level | English | Русский |
|---|---|---|
| Time | "Can we have a 15-minute follow-up call next week to show you something and watch you use it?" | "Можно созвониться на 15 минут на следующей неделе, чтобы показать вам кое-что и посмотреть, как вы этим пользуетесь?" |
| Introduction | "Do you know someone who is looking for a flat right now, or who rents out a flat? Could you introduce us?" | "Вы знаете кого-то, кто сейчас ищет квартиру или сдаёт квартиру? Можете нас познакомить?" |
| Pilot (renter) | "We are testing a manual service in Telegram for 5 people: you send us listings, we find out the full monthly cost. Do you want to join this week?" | "Мы тестируем ручной сервис в Telegram для 5 человек: вы присылаете объявления, мы выясняем полную ежемесячную стоимость. Хотите участвовать на этой неделе?" |
| Pilot (lister) | "Will you list one real flat with all costs filled in during our pilot this month, and sign a short letter of intent today?" | "Готовы в этом месяце разместить одну реальную квартиру с заполненными расходами в нашем пилоте и подписать короткое письмо о намерениях?" |

"Sounds interesting, keep me posted" is not a commitment. Record it as "none".

## 7. Closing

- EN: "Thank you. Is there anything about renting that we should have asked and did not?"
- RU: "Спасибо. Есть ли что-то про аренду, о чём мы должны были спросить, но не спросили?"
