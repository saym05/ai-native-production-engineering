# Product
<!-- impeccable:product-schema 1 -->

## Platform
web

## Users
Assumption from the product brief (`docs/specs/PRD.md`), not from interviews: students and newcomers
looking for a long-term rental in Almaty or Astana, usually on a phone, comparing flats they have not
seen. Second audience: people who list flats.

## Product Purpose
Show the full cost of a rental before anyone calls: rent, utilities, deposit, commission and the cash
needed on the first day, in KZT. Then let the renter book a viewing slot that cannot be double booked.

## Positioning
Every price is the monthly total. A listing with unknown utilities is flagged, never shown as cheap.

## Capabilities and Constraints
Search and filters, listing details, viewing slots, reviews, sandbox deposit (no money moves), price
comparison, saved alerts, lister management, and an AI rental advisor that is off until an OpenAI key
is set. Three languages: Russian, Kazakh, English. React and TypeScript with plain CSS; the API
contract, database and booking logic do not change.

## Brand Commitments
Name: Turaq. Visual direction fixed by the team's reference image (a furniture studio site): adapt its
visual language; never copy that brand's name, wording or content.

## Evidence on Hand
Demo listings only, titled DEMO, created by `scripts/seed_demo.py`. Photographs are licensed stock and
never show the listed flat. No users, testimonials, ratings or usage figures exist; show none.

## Product Principles
- Cost first: the monthly total is the loudest figure on a listing.
- Say what is unknown.
- Label demo data and illustrative photographs.

## Accessibility & Inclusion
WCAG 2.2 AA contrast and keyboard use; honour reduced motion; Russian and Kazakh strings must fit.
