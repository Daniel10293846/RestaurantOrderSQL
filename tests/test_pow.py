import pytest
import time

from app import create_app
from pow import ProofOfWork, hash_of, solve


# ---------- The proof-of-work checker on its own ----------

def solved(checker, difficulty=2):
    challenge = checker.create_challenge(difficulty)
    return {**challenge, "nonce": solve(challenge)}


def test_correct_solution_is_accepted():
    checker = ProofOfWork()
    answer = solved(checker)
    assert hash_of(answer["salt"], answer["nonce"]).startswith("00")
    assert checker.verify(answer, min_difficulty=2) == (True, "ok")


def test_wrong_nonce_is_rejected():
    checker = ProofOfWork()
    answer = solved(checker)
    answer["nonce"] += 1
    while hash_of(answer["salt"], answer["nonce"]).startswith("00"):
        answer["nonce"] += 1  # make sure it really is wrong
    assert checker.verify(answer, min_difficulty=2) == (False, "incorrect solution")


def test_lowering_the_difficulty_breaks_the_signature():
    checker = ProofOfWork()
    answer = solved(checker, difficulty=2)
    answer["difficulty"] = 1
    assert checker.verify(answer, min_difficulty=1) == (False, "challenge was not issued by this server")


def test_too_easy_challenge_is_rejected():
    checker = ProofOfWork()
    answer = solved(checker, difficulty=1)
    assert checker.verify(answer, min_difficulty=2) == (False, "difficulty must be at least 2")


def test_expired_challenge_is_rejected():
    checker = ProofOfWork(ttl_seconds=-1)
    assert checker.verify(solved(checker), min_difficulty=2) == (False, "challenge has expired")


def test_solution_cannot_be_reused():
    checker = ProofOfWork()
    answer = solved(checker)
    assert checker.verify(answer, min_difficulty=2)[0] is True
    assert checker.verify(answer, min_difficulty=2) == (False, "challenge has already been used")


def test_missing_proof_is_rejected():
    assert ProofOfWork().verify(None, min_difficulty=2) == (False, "missing or malformed proof of work")


# ---------- The order endpoint with proof of work switched on ----------

ORDER = {"customer_id": 1, "restaurant_id": 2, "items": [{"menu_item_id": 3, "quantity": 1}]}


@pytest.fixture
def pow_client(db_path):
    return create_app(db_path, require_pow=True, pow_difficulty=2).test_client()


def test_order_without_proof_is_refused(pow_client):
    res = pow_client.post("/orders", json=ORDER)
    assert res.status_code == 403


def test_order_with_solved_challenge_is_accepted_once(pow_client):
    challenge = pow_client.get("/pow/challenge").get_json()
    assert challenge["difficulty"] == 2
    body = {**ORDER, "pow": {**challenge, "nonce": solve(challenge)}}

    assert pow_client.post("/orders", json=body).status_code == 201
    assert pow_client.post("/orders", json=body).status_code == 403  # replay blocked


def test_client_cannot_ask_for_an_easier_challenge(pow_client):
    challenge = pow_client.get("/pow/challenge?difficulty=1").get_json()
    body = {**ORDER, "pow": {**challenge, "nonce": solve(challenge)}}
    assert pow_client.post("/orders", json=body).status_code == 403


def test_demo_page_is_served(pow_client):
    res = pow_client.get("/pow-demo")
    assert res.status_code == 200
    assert b"Proof-of-work order demo" in res.data


# ---------- Cleaning up expired challenges ----------

def test_expired_challenges_are_removed_from_used(monkeypatch):
    checker = ProofOfWork(ttl_seconds=60)
    answer = solved(checker)
    assert checker.verify(answer, min_difficulty=2) == (True, "ok")
    assert answer["salt"] in checker.used

    # Pretend two minutes have passed: the challenge has now expired
    later = time.time() + 120
    monkeypatch.setattr(time, "time", lambda: later)

    checker.verify(None, min_difficulty=2)  # any call to verify runs the cleanup
    assert answer["salt"] not in checker.used


def test_unexpired_challenges_are_kept():
    checker = ProofOfWork(ttl_seconds=60)
    first = solved(checker)
    second = solved(checker)
    assert checker.verify(first, min_difficulty=2)[0] is True
    assert checker.verify(second, min_difficulty=2)[0] is True  # cleanup runs here too

    assert first["salt"] in checker.used   # still valid, so it must still be remembered
    assert checker.verify(first, min_difficulty=2) == (False, "challenge has already been used")
