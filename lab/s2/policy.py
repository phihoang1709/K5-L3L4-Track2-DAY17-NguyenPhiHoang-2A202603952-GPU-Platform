"""Section 2 · autoscaling policies.  YOU EDIT THIS FILE (policy_queue).

A policy is called every DECIDE_EVERY seconds with an observation and a dict it may use
as memory. It returns the number of workers it wants (the controller clamps to [MIN, MAX]).

    Obs fields:
      t            seconds since start
      waiting      tasks in the queue, not started
      running      tasks being served right now
      ready        workers that finished cold start and take work
      starting     workers still in cold start (they cost money, serve nothing)
      cpu          mean CPU utilisation of ready workers, 0..1
      cold_s       cold start of one worker, seconds (from your Section 1 result)
      capacity     tasks/s one ready worker can serve
"""
from __future__ import annotations

import math
from dataclasses import dataclass

MIN_WORKERS, MAX_WORKERS = 1, 16
DECIDE_EVERY = 5


@dataclass
class Obs:
    t: float
    waiting: int
    running: int
    ready: int
    starting: int
    cpu: float
    cold_s: float
    capacity: float


def policy_cpu(obs: Obs, mem: dict) -> int:
    """Baseline, shaped like the Kubernetes HPA: desired = ceil(current * metric / target),
    tolerance 10 %, scale-down only after the recommendation has stayed lower for 30 s."""
    target, tol, window = 0.60, 0.10, 30
    current = obs.ready + obs.starting
    ratio = obs.cpu / target
    desired = current if abs(ratio - 1) <= tol else math.ceil(current * ratio)
    hist = mem.setdefault("recs", [])
    hist.append((obs.t, desired))
    mem["recs"] = hist = [(t, d) for t, d in hist if obs.t - t <= window]
    if desired < current:
        desired = max(d for _, d in hist)
    return desired


def policy_queue(obs: Obs, mem: dict) -> int:
    """Scale on the work that is waiting, not on CPU.

    IO-bound workers sit at ~15 % CPU even when 100 % busy, so `cpu` never crosses the
    HPA target and the CPU policy stays flat while the queue grows. Instead, decide on
    the queue itself, from two terms:

      * sustain — arrivals per second, estimated from how fast the queue moved plus the
        work served since the last decision; `⌈rate / capacity⌉` workers stop the queue
        from growing at all;
      * drain — workers to clear the CURRENT backlog over a horizon of max(10 s, 2×cold_s).
        No worker ordered now can be Ready before cold_s, so draining faster than that
        just over-orders; a horizon of two cold starts is fast enough for the SLO yet
        cheap enough that a burst shorter than one cold start does not leave a fleet
        of idle workers behind.

    `running` counts work in flight, the controller compares our answer against
    `ready + starting` so starting workers are counted exactly once, and scale-down
    waits 15 s of continuously-low recommendations — shorter than the shortest cold
    start, long enough not to pay the cold start twice on a jitter dip.
    """
    last_t, last_waiting, _ = mem.setdefault("last", (obs.t, obs.waiting, obs.running))
    rate = (obs.waiting - last_waiting) / (obs.t - last_t) + obs.running if obs.t > last_t else 0.0
    mem["last"] = (obs.t, obs.waiting, obs.running)

    sustain = math.ceil(rate / obs.capacity) if rate > 0 else 0
    horizon = max(10.0, 2.0 * obs.cold_s)
    drain = math.ceil(obs.waiting / (obs.capacity * horizon))
    needed = max(MIN_WORKERS, sustain + drain)

    if needed < obs.ready + obs.starting:
        hist = mem.setdefault("recs", [])
        hist.append((obs.t, needed))
        hist[:] = [(t, d) for t, d in hist if obs.t - t <= 15]
        needed = max(d for _, d in hist)
    return needed


POLICIES = {"cpu": policy_cpu, "queue": policy_queue}
