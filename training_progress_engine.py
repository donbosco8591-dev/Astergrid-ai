from threading import Lock
from time import monotonic
from uuid import uuid4


class TrainingProgress:

    def __init__(self, dataset_id, job_id=None):
        self._lock = Lock()
        self._started = monotonic()

        self._state = {
            "job_id": job_id or uuid4().hex,
            "dataset_id": dataset_id,
            "status": "running",
            "stage": "Preparing dataset",
            "current_model": None,
            "completed_models": 0,
            "total_models": 0,
            "completed_folds": 0,
            "total_folds": 0,
            "elapsed_seconds": 0,
            "cancel_requested": False,
            "cancellable": True
        }

    def update(self, **values):
        with self._lock:
            if self._state["status"] == "running":
                self._state.update(values)

    def snapshot(self):
        with self._lock:
            result = self._state.copy()

            if result["status"] == "running":
                result["elapsed_seconds"] = round(
                    monotonic() - self._started, 2
                )

            return result

    def request_cancel(self):
        with self._lock:
            if self._state["status"] != "running":
                return False

            if not self._state["cancellable"]:
                return False

            self._state["cancel_requested"] = True
            return True

    def begin_saving(self):
        with self._lock:
            if self._state["status"] != "running":
                return False

            if self._state["cancel_requested"]:
                return False

            self._state["cancellable"] = False
            self._state["stage"] = "Saving model"
            return True

    def is_cancel_requested(self):
        with self._lock:
            return self._state["cancel_requested"]

    def finish(self, status="completed"):
        if status not in (
            "completed", "failed", "cancelled"
        ):
            raise ValueError("Invalid training status.")

        with self._lock:
            if self._state["status"] != "running":
                return

            self._state["status"] = status
            self._state["cancellable"] = False
            self._state["elapsed_seconds"] = round(
                monotonic() - self._started, 2
            )


class TrainingCancelled(Exception):
    pass
