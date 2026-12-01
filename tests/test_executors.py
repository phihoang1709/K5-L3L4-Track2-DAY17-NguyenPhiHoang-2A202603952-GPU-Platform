"""One-shot self-check: all four S2 runners return correct results in task order.

Run:  python -m tests.test_executors   (or pytest tests/test_executors.py)
"""
import asyncio

from lab.s2 import executors


def _mul(a, b=10):
    return a * b


TASKS = [(i, 3) for i in range(20)]
EXPECTED = [a * 3 for a in range(20)]


def test_runners():
    assert executors.run_sequential(_mul, TASKS, 1) == EXPECTED
    assert executors.run_threads(_mul, TASKS, 4) == EXPECTED
    assert executors.run_processes(_mul, TASKS, 4) == EXPECTED  # spawn + pickle path


async def _amul(a, b):
    await asyncio.sleep(0)
    return a * b


def test_run_async():
    out = asyncio.run(executors.run_async(_amul, TASKS, 4))
    assert out == EXPECTED, "async must preserve task order and cap concurrency at n"


if __name__ == "__main__":
    test_runners()
    test_run_async()
    print("all runner self-checks OK")
