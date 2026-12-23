"""Measure how long the proof of work takes at each difficulty.

Run:  python benchmark_pow.py
"""
import statistics
import time

from pow import ProofOfWork, solve

RUNS = {1: 50, 2: 50, 3: 20, 4: 10, 5: 3}

checker = ProofOfWork()
print(f"{'difficulty':>10} {'expected hashes':>16} {'avg hashes':>12} {'avg seconds':>12}")
for difficulty, runs in RUNS.items():
    hashes, seconds = [], []
    for _ in range(runs):
        challenge = checker.create_challenge(difficulty)
        start = time.perf_counter()
        nonce = solve(challenge)
        seconds.append(time.perf_counter() - start)
        hashes.append(nonce + 1)
    print(f"{difficulty:>10} {16 ** difficulty:>16,} {statistics.mean(hashes):>12,.0f} {statistics.mean(seconds):>12.3f}")
