from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine, get_session
from app.models import FunnelCount, PilotMember, Role, User
from app.pilot import pilot
from app.routers.events import router
from app.security import issue_token


def test_private_analytics(monkeypatch):
    engine = get_engine()
    app = FastAPI()
    app.include_router(router)
    url = "/api/v1/admin/analytics"
    with Session(engine) as db, TestClient(app) as client:
        app.dependency_overrides[get_session] = lambda: db
        now = datetime.now(UTC)
        users = [
            User(
                email=f"test{i}@example.org",
                password_hash="unused",
                display_name="test",
                role=Role.renter,
                created_at=now - timedelta(days=i * 20),
            )
            for i in range(2)
        ]
        db.add_all(users)
        db.add_all(
            [
                FunnelCount(
                    day=now.date() - timedelta(days=20),
                    event=event,
                    source="telegram",
                    medium="telegram",
                    campaign="listing_cost",
                    count=count,
                )
                for event, count in [("visit", 4), ("first_visit", 2), ("return_d7", 1)]
            ]
        )
        db.commit()
        headers = {"Authorization": "Bearer " + issue_token(users[0])[0]}
        assert client.get(url).status_code == 401
        for allowed in (None, users[1].id):
            monkeypatch.setattr(get_settings(), "analytics_user_id", allowed)
            assert client.get(url, headers=headers).status_code == 403
        monkeypatch.setattr(get_settings(), "analytics_user_id", users[0].id)
        res = client.get(url, headers=headers)
        assert res.status_code == 200
        assert "no-store" in res.headers["cache-control"]
        assert "example.org" not in res.text
        assert res.json()["accounts_created"] == 2
        summary = res.json()["funnel"]
        assert summary["steps"]["telegram"]["visit"] == 4
        assert summary["returned_d7"] == 1
        assert summary["first_visits_in_mature_cohorts"] == 2
        week = client.get(url + "?days=7", headers=headers).json()
        assert week["accounts_created"] == 1
        assert week["funnel"]["steps"] == {}
        assert client.get(url + "?days=999", headers=headers).status_code == 422
        assert len(res.json()["daily"]) == 30
        assert sum(d["visits"] for d in res.json()["daily"]) == 4
        assert res.json()["external"]["member_ids"] == []
        path = url + "/member"
        member = users[1]
        other = {"Authorization": "Bearer " + issue_token(member)[0]}
        body = {"account_id": member.id, "confirmed": True}
        assert client.put(path, json=body, headers=other).status_code == 403
        assert (
            client.put(path, json={**body, "account_id": users[0].id}, headers=headers).status_code
            == 404
        )
        for _ in range(2):
            assert client.put(path, json=body, headers=headers).status_code == 200
        assert client.get(url, headers=headers).json()["external"]["member_ids"] == [member.id]
        assert client.post("/api/v1/pilot/return", headers=other).status_code == 204
        row = db.get(PilotMember, member.id)
        assert row and not row.returned
        row.verified_day = now.date() - timedelta(days=5)
        member.created_at = now - timedelta(days=7)
        db.commit()
        for _ in range(2):
            assert client.post("/api/v1/pilot/return", headers=other).status_code == 204
        assert row.returned
        assert pilot(db, now.date(), users[0].id).eligible == 0
        complete = pilot(db, now.date() + timedelta(days=1), users[0].id)
        assert complete.returned == complete.eligible == 1
        assert (
            client.put(path, json={**body, "confirmed": False}, headers=headers).status_code == 200
        )
        assert client.get(url, headers=headers).json()["external"]["member_ids"] == []
        assert db.get(User, member.id) is not None
