"""Viewing lifecycle as one explicit transition table. Pure: no I/O, the caller passes `now`.

    confirmed -> completed | no_show | cancelled    (all three are final)

Reviews belong to a completed viewing. A review stays hidden from the other side until both
sides have reviewed or the review window has passed.
"""

import enum
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.models import BookingStatus, Side

REVIEW_WINDOW = timedelta(days=14)


class BookingAction(enum.StrEnum):
    cancel = "cancel"
    complete = "complete"
    no_show = "no_show"


class TransitionError(Exception):
    """The message is safe to show to the caller."""


class IllegalTransition(TransitionError):
    """The state or the time does not permit this action (HTTP 409)."""


class WrongParty(TransitionError):
    """The action exists but belongs to the other side of the booking (HTTP 403)."""


@dataclass(frozen=True)
class Rule:
    to: BookingStatus
    sides: frozenset[Side]
    after_start: bool  # True: only once the slot has started. False: only before it starts.


BOTH = frozenset(Side)
LISTER = frozenset({Side.lister})

TRANSITIONS: dict[tuple[BookingStatus, BookingAction], Rule] = {
    (BookingStatus.confirmed, BookingAction.cancel): Rule(BookingStatus.cancelled, BOTH, False),
    (BookingStatus.confirmed, BookingAction.complete): Rule(BookingStatus.completed, LISTER, True),
    (BookingStatus.confirmed, BookingAction.no_show): Rule(BookingStatus.no_show, LISTER, True),
}


def transition(
    state: BookingStatus, action: BookingAction, side: Side, starts_at: datetime, now: datetime
) -> BookingStatus:
    rule = TRANSITIONS.get((state, action))
    if rule is None:
        raise IllegalTransition("This viewing can no longer be changed")
    if side not in rule.sides:
        raise WrongParty("Only the other side of this viewing can do that")
    if rule.after_start and now < starts_at:
        raise IllegalTransition("The viewing has not started yet")
    if not rule.after_start and now >= starts_at:
        raise IllegalTransition("The viewing has already started")
    return rule.to


def allowed_actions(
    state: BookingStatus, side: Side, starts_at: datetime, now: datetime
) -> list[BookingAction]:
    allowed = []
    for action in BookingAction:
        try:
            transition(state, action, side, starts_at, now)
        except TransitionError:
            continue
        allowed.append(action)
    return allowed


def review_window_open(completed_at: datetime, now: datetime) -> bool:
    return now < completed_at + REVIEW_WINDOW


def reviews_revealed(reviews_in: int, completed_at: datetime, now: datetime) -> bool:
    """True once both sides have reviewed, or nobody can add a review any more."""
    return reviews_in >= len(Side) or not review_window_open(completed_at, now)
