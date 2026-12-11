# Anti-Wrapper ("Kill-the-Prompt") Test

- Date: 2026-12-11
- Issue: #8
- Requirement: 1.4, method 1

## The test

Could a renter get the core value of Turaq by pasting a prompt into ChatGPT or Claude in 30 seconds? We split the product into parts and answer honestly for each.

## What an LLM can do (we do not claim these as our moat)

| Part | Can a chat LLM do it? | Notes |
|---|---|---|
| Add rent + utilities + deposit + commission into a total | Yes | Arithmetic on numbers the user already has |
| Explain typical lease terms, draft questions to ask a landlord | Yes | General knowledge; may be outdated or wrong for Kazakhstan, and must not be presented as legal advice |
| Summarize a listing text the user pastes | Yes | Only if the user already found the listing and the text contains the cost fields |
| Translate a listing between Russian, Kazakh and English | Yes | |

If interviews show that renters' main pain is one of the rows above, Turaq has no reason to exist, and we will say so (see `kill-criteria.md`).

## What a prompt cannot do

| Part | Why a prompt cannot replicate it |
|---|---|
| Listing data entered by landlords and agents | The cost fields (utilities, deposit, commission) are often not in public listing text (OLX search cards showed none of them on 2026-12-11, see `competitors.md`). The value comes from listers typing structured data into our form. A chat session has no supply side |
| Search over many listings by total monthly cost and map area | Needs a persistent, current database of listings with geometry and computed totals. A chat model does not hold today's inventory |
| Viewing-slot booking with no double booking | Requires shared state across many users: when renter A books Saturday 14:00, renter B must see it as taken. This is a database transaction with a unique constraint, not text generation |
| Booking state over time | A viewing moves through requested, confirmed, completed or cancelled. Listers and renters both act on it on different days |
| Price-change alerts | Requires watching listing prices over days and firing an event when the total drops. A chat session does nothing when the user is not in it |
| Telegram notifications to both sides | An external system action (Telegram Bot API) triggered by another user's action. A renter's chat window cannot notify a landlord |

## Honest limits of this argument

- Persistent state and coordination are engineering facts, but they only matter if the pain exists. This file proves the product is not a wrapper; it does not prove anyone wants it. Demand evidence comes from interviews (#9).
- Krisha.kz and OLX already hold persistent listing state and offer alerts and chat (see `competitors.md`). Against them, our difference is structured cost fields and long-term viewing slots, not persistence as such.
- A future LLM agent with browsing could read listing pages and ask listers for missing costs by message. That would compete with the concierge version of our product. It still could not lock a viewing slot shared across renters unless the lister uses a shared calendar, which is what we build.

## Where AI is used inside the product (optional, not the moat)

Possible later use, not in V1: parsing a lister's free-text description to pre-fill cost fields, with the lister confirming each value. Not in V1 scope.
