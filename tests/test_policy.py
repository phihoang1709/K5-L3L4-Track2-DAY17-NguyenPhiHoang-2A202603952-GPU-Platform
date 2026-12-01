"""Self-check: queue policy must beat the CPU reference on replayed traces.

Run:  python -m tests.test_policy
"""
from lab.s2 import policy as P
from lab.s2.sim import replay

COMBOS = [(11, 10.0), (12, 20.0), (13, 40.0), (1064, 30.0)]


def test_queue_policy_beats_cpu():
    for seed, cold in COMBOS:
        cpu = replay(P.policy_cpu, seed, cold)
        queue = replay(P.policy_queue, seed, cold)
        assert queue["cost"] < cpu["cost"], f"seed {seed} cold {cold}: queue {queue['cost']} >= cpu {cpu['cost']}"


def test_queue_policy_is_not_trivial():
    # a policy that always says MIN_WORKERS would also be "cheap" — make sure it reacts
    r = replay(P.policy_queue, 11, 10.0)
    peak_ready = max(x["ready"] for x in r["timeline"])
    assert peak_ready > P.MIN_WORKERS, "policy never scaled up"


if __name__ == "__main__":
    test_queue_policy_beats_cpu()
    test_queue_policy_is_not_trivial()
    print("queue policy self-checks OK")
