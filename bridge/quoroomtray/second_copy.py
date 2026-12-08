import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from . import shell_settings
from .guard import FailureReport, guarded, report_quietly


class SignalListener(Protocol):
    def wait(self, seconds: float) -> bool: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class SecondCopyLine:
    listen: Callable[[], SignalListener]
    announce: Callable[[], object]


class SecondCopyWatch:
    def __init__(
        self,
        listener: SignalListener,
        report: FailureReport,
        slice_seconds: float = shell_settings.INSTANCE_WATCH_SLICE_SECONDS,
        finish_slices: int = shell_settings.INSTANCE_WATCH_FINISH_SLICES,
    ):
        self._listener = listener
        self._report = report
        self._slice_seconds = slice_seconds
        self._finish_slices = finish_slices
        self._lock = threading.Lock()
        self._stop_requested = threading.Event()
        self._started = False
        self._closed = False
        self._finished = threading.Event()

    @classmethod
    def open(
        cls,
        line: SecondCopyLine,
        report: FailureReport,
    ) -> "SecondCopyWatch | None":
        try:
            listener = line.listen()
        except Exception as failure:
            report_quietly(report, failure)
            return None
        return cls(listener, report)

    def stop(self) -> None:
        with self._lock:
            self._stop_requested.set()
            started = self._started
        if started:
            self._finished.wait(self._slice_seconds * self._finish_slices)
        else:
            self._close()

    def run(self, on_second_copy: Callable[[], None]) -> None:
        with self._lock:
            runnable = not self._stop_requested.is_set()
            self._started = runnable
        if not runnable:
            self._close()
            return
        notify = guarded(on_second_copy, self._report)
        try:
            while not self._stop_requested.is_set():
                signalled = self._listener.wait(self._slice_seconds)
                if signalled and not self._stop_requested.is_set():
                    notify()
        except Exception as failure:
            report_quietly(self._report, failure)
        finally:
            self._close()
            self._finished.set()

    def _close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
        guarded(self._listener.close, self._report)()


def announce_second_copy(line: SecondCopyLine, report: FailureReport) -> None:
    guarded(line.announce, report)()
