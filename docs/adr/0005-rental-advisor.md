# ADR-0005: Rental advisor on the OpenAI Responses API, off by default

Status: accepted, 2026-12-14. Issue #100.

Decision: `POST /api/v1/listings/{id}/advisor` sends one listing's public figures and the renter's question to the OpenAI Responses API (`gpt-6-luna` by default, `store: false`) and returns the text, marked as AI-generated. It is off until the operator sets `TURAQ_OPENAI_API_KEY`; while off, the page says so and no answer is made up.

The amounts in the answer come from `app/costs.py` and the price insight; the model is told to quote them, not to calculate. The listing description is written by a lister, so it is sent as data in the input and never as instructions.

Sent to OpenAI: the question, and the listing's title, city, district, rooms, area, availability, costs, comparison figures and description. Not sent: names, email addresses, ids of people, the street address.

Cost control: an account is required, at most 10 questions per account and 100 per process in an hour, 500 characters per question, 1200 output tokens per call, at most two attempts. The caps live in memory, so they reset on restart and multiply with the number of API processes. A spending limit in the OpenAI account is the backstop.

Not verified: no real call has been made. Tests use a stand-in that follows the documented response shape, so answer quality, latency and the price per question are unmeasured.

Alternative kept: the price insight and rent advice already work without any provider and stay as they are.
