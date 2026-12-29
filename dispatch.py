"""Redis orders work. SQLite records the reservation and fences duplicate claims."""

import os
import time

from redis import Redis, RedisError

from store import claim, db, log

url = os.getenv("REDIS_URL")
broker = (
    Redis.from_url(
        url, decode_responses=True, socket_timeout=1, socket_connect_timeout=1
    )
    if url
    else None
)
next_sync = 0.0


def publish(job):
    if not broker or not job:
        return
    try:
        broker.zadd("renders", {job: time.time()}, nx=True)
    except RedisError:
        log("dispatch_deferred", job=job)


def take():
    global next_sync
    if not broker:
        return claim()
    try:
        # Repair a crash between SQL commit and publish, or between pop and lease.
        if time.monotonic() >= next_sync:
            with db() as c:
                waiting = dict(
                    c.execute(
                        """SELECT id,created FROM jobs
                    WHERE state='queued' OR (state='running' AND lease < ?)""",
                        (time.time(),),
                    )
                )
            if waiting:
                broker.zadd("renders", waiting)
            next_sync = time.monotonic() + 5
        while items := broker.zpopmin("renders"):
            job = claim(items[0][0])
            if job:
                return job
    except RedisError:
        log("dispatch_fallback")
        return claim()
    return None
