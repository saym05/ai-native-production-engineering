"""Deposit escrow as a SANDBOX state machine. Pure: no I/O.

No money moves and there is no payment provider; the states only record what both sides agreed.

    initiated -> held -> released_to_lister | refunded_to_renter | disputed -> resolved

The side that gives something up is the side that acts: only the renter releases the deposit to
the lister, only the lister refunds it. A dispute has no arbiter (there is no admin role), so it
ends when one side concedes.
"""

import enum
from dataclasses import dataclass

from app.models import DepositState as State
from app.models import Side

SANDBOX_NOTICE = "Sandbox: no money moves. No payment provider is connected."


class DepositAction(enum.StrEnum):
    hold = "hold"
    release = "release"
    refund = "refund"
    dispute = "dispute"
    resolve_release = "resolve_release"
    resolve_refund = "resolve_refund"


class TransitionError(Exception):
    """The message is safe to show to the caller."""


class IllegalTransition(TransitionError):
    """The state does not permit this action (HTTP 409)."""


class WrongParty(TransitionError):
    """The action belongs to the other side (HTTP 403)."""


@dataclass(frozen=True)
class Rule:
    to: State
    sides: frozenset[Side]


RENTER = frozenset({Side.renter})
LISTER = frozenset({Side.lister})

TRANSITIONS: dict[tuple[State, DepositAction], Rule] = {
    (State.initiated, DepositAction.hold): Rule(State.held, RENTER),
    (State.held, DepositAction.release): Rule(State.released_to_lister, RENTER),
    (State.held, DepositAction.refund): Rule(State.refunded_to_renter, LISTER),
    (State.held, DepositAction.dispute): Rule(State.disputed, frozenset(Side)),
    (State.disputed, DepositAction.resolve_release): Rule(State.resolved, RENTER),
    (State.disputed, DepositAction.resolve_refund): Rule(State.resolved, LISTER),
}

# Where the deposit would have gone, for a dispute that ended.
RESOLUTIONS = {
    DepositAction.resolve_release: State.released_to_lister,
    DepositAction.resolve_refund: State.refunded_to_renter,
}


def transition(state: State, action: DepositAction, side: Side) -> State:
    rule = TRANSITIONS.get((state, action))
    if rule is None:
        raise IllegalTransition("This deposit cannot change that way now")
    if side not in rule.sides:
        raise WrongParty("Only the other side of this viewing can do that")
    return rule.to


def allowed_actions(state: State, side: Side) -> list[DepositAction]:
    return [
        a for a in DepositAction if (rule := TRANSITIONS.get((state, a))) and side in rule.sides
    ]
