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
    HPA target and the CPU policy stays flat while the queue grows. Instead:

      * one ready worker clears `capacity * DECIDE_EVERY` tasks per decision interval,
        so keeping the queue empty needs about `backlog / per_worker` ready workers —
        counting `running` (work served this second) keeps in-flight tasks in the tally
        and gives a little headroom while new workers are still cold;
      * the controller already compares against `ready + starting`, so returning the
        TOTAL target counts starting workers once — never zero, never twice;
      * scale-down waits for the recommendation to stay low for 15 s: shorter than the
        shortest cold start, long enough that a jitter dip does not make us pay the
        cold start twice. Only new starts are cancelled eagerly; Ready workers go after
        the window.
    """
    per_worker = max(1.0, obs.capacity * DECIDE_EVERY)
    needed = max(MIN_WORKERS, math.ceil((obs.waiting + obs.running) / per_worker))

    if needed < obs.ready + obs.starting:
        hist = mem.setdefault("recs", [])
        hist.append((obs.t, needed))
        hist[:] = [(t, d) for t, d in hist if obs.t - t <= 15]
        needed = max(d for _, d in hist)
    return needed


POLICIES = {"cpu": policy_cpu, "queue": policy_queue}
