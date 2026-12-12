"""SANDBOX deposit escrow. No money moves; see app/escrow.py for the state machine."""

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select

from app import escrow
from app.models import BookingStatus, Deposit, DepositEvent, DepositState, Side
from app.routers.bookings import TRANSITION_ERRORS, load_party
from app.schemas import DepositActionIn, DepositEventOut, DepositOut, Problem
from app.security import DB, CurrentUser

router = APIRouter(prefix="/api/v1", tags=["sandbox deposits"])

IdempotencyKey = Annotated[
    str,
    Header(
        alias="Idempotency-Key",
        min_length=8,
        max_length=64,
        description="Repeating a request with the same key changes nothing",
    ),
]
KEY_REUSED = "Idempotency key already used for another request"


def _events(db: DB, deposit: Deposit) -> list[DepositEvent]:
    q = select(DepositEvent).where(DepositEvent.deposit_id == deposit.id).order_by(DepositEvent.id)
    return list(db.scalars(q))


def _view(db: DB, deposit: Deposit, side: Side) -> DepositOut:
    events = _events(db, deposit)
    last = events[-1].action
    return DepositOut(
        sandbox=True,
        notice=escrow.SANDBOX_NOTICE,
        booking_id=deposit.booking_id,
        amount_kzt=deposit.amount_kzt,
        state=deposit.state,
        resolution=escrow.RESOLUTIONS.get(escrow.DepositAction(last))
        if deposit.state == DepositState.resolved
        else None,
        allowed_actions=escrow.allowed_actions(deposit.state, side),
        events=[DepositEventOut.model_validate(e) for e in events],
    )


def _record(db: DB, deposit: Deposit, key: str, action: str, to: DepositState, side: Side) -> None:
    """Append the event and move the deposit; `from_state` is null for the first event."""
    previous = None if action == "initiate" else deposit.state.value
    deposit.state = to
    db.add(
        DepositEvent(
            deposit_id=deposit.id,
            idempotency_key=key,
            action=action,
            from_state=previous,
            to_state=to.value,
            actor_side=side,
        )
    )


@router.post(
    "/bookings/{booking_id}/deposit",
    status_code=201,
    response_model=DepositOut,
    responses=TRANSITION_ERRORS,
    operation_id="createSandboxDeposit",
)
def create(booking_id: int, user: CurrentUser, db: DB, key: IdempotencyKey) -> DepositOut:
    """SANDBOX: records a deposit for a completed viewing. No money moves."""
    booking, side, listing = load_party(db, booking_id, user, lock=True)
    if side != Side.renter:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the renter can start a deposit")
    existing = db.scalar(select(Deposit).where(Deposit.booking_id == booking.id))
    if existing is not None:
        first = _events(db, existing)[0]
        if first.idempotency_key != key:
            raise HTTPException(status.HTTP_409_CONFLICT, "A deposit already exists")
        return _view(db, existing, side)
    if booking.status != BookingStatus.completed:
        raise HTTPException(status.HTTP_409_CONFLICT, "The viewing must be completed first")
    if listing.deposit_kzt <= 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "This listing asks for no deposit")
    deposit = Deposit(
        booking_id=booking.id, amount_kzt=listing.deposit_kzt, state=DepositState.initiated
    )
    db.add(deposit)
    db.flush()
    _record(db, deposit, key, "initiate", DepositState.initiated, side)
    db.commit()
    return _view(db, deposit, side)


@router.get(
    "/bookings/{booking_id}/deposit",
    response_model=DepositOut,
    responses={404: {"model": Problem}},
    operation_id="getSandboxDeposit",
)
def get_one(booking_id: int, user: CurrentUser, db: DB) -> DepositOut:
    """SANDBOX: no money moves."""
    booking, side, _ = load_party(db, booking_id, user)
    deposit = db.scalar(select(Deposit).where(Deposit.booking_id == booking.id))
    if deposit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No deposit for this viewing")
    return _view(db, deposit, side)


@router.post(
    "/bookings/{booking_id}/deposit/transitions",
    response_model=DepositOut,
    responses=TRANSITION_ERRORS,
    operation_id="moveSandboxDeposit",
)
def move(
    booking_id: int, body: DepositActionIn, user: CurrentUser, db: DB, key: IdempotencyKey
) -> DepositOut:
    """SANDBOX: changes the state of the record. No money moves."""
    booking, side, _ = load_party(db, booking_id, user)
    # The row lock makes a concurrent transition wait, then see the new state.
    deposit = db.scalar(select(Deposit).where(Deposit.booking_id == booking.id).with_for_update())
    if deposit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No deposit for this viewing")
    seen = db.scalar(
        select(DepositEvent).where(
            DepositEvent.deposit_id == deposit.id, DepositEvent.idempotency_key == key
        )
    )
    if seen is not None:
        if (seen.action, seen.actor_side) != (body.action.value, side):
            raise HTTPException(status.HTTP_409_CONFLICT, KEY_REUSED)
        return _view(db, deposit, side)
    try:
        to = escrow.transition(deposit.state, body.action, side)
    except escrow.WrongParty as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from None
    except escrow.IllegalTransition as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    _record(db, deposit, key, body.action.value, to, side)
    db.commit()
    return _view(db, deposit, side)
