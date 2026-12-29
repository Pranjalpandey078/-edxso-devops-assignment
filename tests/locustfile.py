import os
import uuid
import gevent
from locust import HttpUser, task, events
from locust.exception import StopUser

gate = gevent.event.Event()


@events.spawning_complete.add_listener
def ready(user_count, **kwargs):
    if user_count == 50:
        gate.set()


class Creator(HttpUser):
    @task
    def once(self):
        gate.wait(timeout=5)
        response = self.client.post(
            "/api/generate",
            headers={
                "Authorization": "Bearer " + os.environ["ALICE"],
                "Idempotency-Key": uuid.uuid4().hex,
            },
        )
        print(
            "CREATE", response.status_code, response.elapsed.total_seconds(), flush=True
        )
        raise StopUser()
