"""Regression for API pods OOMKilled under concurrent registration (Argon2 memory)."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

from argon2 import PasswordHasher

from app import security


def test_argon2_uses_owasp_memory_parameters() -> None:
    encoded = security.hash_password("correct horse battery staple")
    assert "$argon2id$" in encoded
    assert "m=19456,t=2,p=1" in encoded


def test_hashes_made_with_the_old_parameters_still_verify() -> None:
    old = PasswordHasher(memory_cost=65536, time_cost=3, parallelism=4).hash("old password")
    assert security.verify_password(old, "old password")


def test_concurrent_hashing_is_bounded(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    active = 0
    peak = 0
    lock = threading.Lock()

    def slow_hash(password: str) -> str:
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        time.sleep(0.02)
        with lock:
            active -= 1
        return "x"

    class Stub:
        hash = staticmethod(slow_hash)

    monkeypatch.setattr(security, "_hasher", Stub())
    with ThreadPoolExecutor(16) as pool:
        list(pool.map(security.hash_password, ["p"] * 32))
    assert peak <= 2
