"""Proof-of-work challenges to slow down bots.

The server hands out a challenge (a random salt plus a difficulty). The client
must find a number `nonce` such that SHA-256(salt + nonce) starts with
`difficulty` zero hex digits. On average that takes 16 ** difficulty attempts,
which is quick for one real user but expensive for a bot sending thousands of
requests. Checking an answer costs the server a single hash.
"""
import hashlib
import hmac
import secrets
import time


def hash_of(salt, nonce):
    return hashlib.sha256(f"{salt}{nonce}".encode()).hexdigest()


def solve(challenge):
    """Brute-force a challenge (used by the tests and the benchmark)."""
    target = "0" * challenge["difficulty"]
    nonce = 0
    while not hash_of(challenge["salt"], nonce).startswith(target):
        nonce += 1
    return nonce


class ProofOfWork:
    def __init__(self, secret=None, ttl_seconds=300):
        self.secret = secret or secrets.token_bytes(32)
        self.ttl = ttl_seconds
        self.used = {}  # salts already redeemed, so a solution can't be replayed

    def _sign(self, salt, difficulty, expires):
        # An HMAC lets the server recognise its own challenges without storing them,
        # and stops a client from lowering the difficulty or extending the expiry.
        message = f"{salt}:{difficulty}:{expires}".encode()
        return hmac.new(self.secret, message, hashlib.sha256).hexdigest()

    def create_challenge(self, difficulty):
        salt = secrets.token_hex(16)
        expires = int(time.time()) + self.ttl
        return {
            "salt": salt,
            "difficulty": difficulty,
            "expires": expires,
            "signature": self._sign(salt, difficulty, expires),
        }

    def _remove_expired(self):
        self.used = {key: value for key, value in self.used.items() if time.time() <= value}

    def verify(self, solution, min_difficulty):
        """Return (ok, reason)."""
        self._remove_expired()
        try:
            salt = str(solution["salt"])
            difficulty = int(solution["difficulty"])
            expires = int(solution["expires"])
            signature = str(solution["signature"])
            nonce = int(solution["nonce"])
        except (KeyError, TypeError, ValueError):
            return False, "missing or malformed proof of work"

        if not hmac.compare_digest(signature, self._sign(salt, difficulty, expires)):
            return False, "challenge was not issued by this server"
        if difficulty < min_difficulty:
            return False, f"difficulty must be at least {min_difficulty}"
        if time.time() > expires:
            return False, "challenge has expired"
        if salt in self.used:
            return False, "challenge has already been used"
        if not hash_of(salt, nonce).startswith("0" * difficulty):
            return False, "incorrect solution"

        self.used[salt] = expires
        return True, "ok"
