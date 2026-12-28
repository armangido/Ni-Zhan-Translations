"""Run independent per-package jobs on several CPU cores, keeping their order.

Processes, not threads: the work is Python code, so threads would take turns on one core.  Every job reads one
package and returns the new bytes; only the caller writes to the game, so the output is the same as with one core.
Set NZQQ_JOBS=1 to work on one core.
"""
import concurrent.futures
import os
from concurrent.futures.process import BrokenProcessPool

MAX_JOBS = 8     # each worker holds one large package in memory


def workers():
    try:
        asked = int(os.environ.get("NZQQ_JOBS", ""))
    except ValueError:
        asked = 0
    return max(1, min(asked or os.cpu_count() or 1, MAX_JOBS))


def ordered(job, items, setup, setup_args):
    """Yield job(item) for every item, in order.  setup(*setup_args) runs once in each process first."""
    done = 0
    n = min(workers(), len(items))
    if n > 1:
        try:
            with concurrent.futures.ProcessPoolExecutor(n, initializer=setup, initargs=setup_args) as pool:
                for result in pool.map(job, items):
                    done += 1
                    yield result
            return
        except (OSError, BrokenProcessPool):
            print("  (could not use several processor cores; continuing on one)", flush=True)
    if done < len(items):
        setup(*setup_args)
    for item in items[done:]:
        yield job(item)
