import os
import time
from concurrent.futures import ThreadPoolExecutor

from store import claim, db, finish, init, log


def render(job, attempt):
    log("started", job=job, attempt=attempt)
    try:
        time.sleep(delay)
    except Exception:
        finish(job, attempt, False)
        raise
    finish(job, attempt, True)


if __name__ == "__main__":
    init()
    delay = int(os.getenv("SECONDS_PER_JOB", "30"))
    if not 30 <= delay <= 90:
        raise ValueError("Expected 30 to 90 seconds")
    slots = int(os.getenv("SLOTS", "25"))
    active = set()
    with ThreadPoolExecutor(slots) as pool:
        while True:
            with db(True) as c:
                c.execute("INSERT OR REPLACE INTO pulse VALUES(1,?)", (time.time(),))
            for task in active.copy():
                if task.done():
                    active.remove(task)
                    if task.exception():
                        log("worker_error", reason=type(task.exception()).__name__)
            while len(active) < slots:
                row = claim()
                if not row:
                    break
                active.add(pool.submit(render, *row))
            time.sleep(0.5)
