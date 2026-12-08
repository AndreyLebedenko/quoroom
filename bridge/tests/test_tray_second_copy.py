"""Task tray-07: the second copy tells the running tray, which shows a notification."""

import threading
import unittest

from quoroomtray import settings, shell_settings
from quoroomtray.second_copy import (
    SecondCopyLine,
    SecondCopyWatch,
    announce_second_copy,
)
from tests.tray_shell_fakes import FakeLine, FakeListener


def line_of(fake: FakeLine) -> SecondCopyLine:
    return SecondCopyLine(fake.listen, fake.announce)


class Watching:
    def __init__(self, listener: FakeListener):
        self.listener = listener
        self.second_copies = 0
        self.failures: list[Exception] = []
        self.handler_failure: Exception | None = None
        self.watch = SecondCopyWatch(listener, self.failures.append, 0.25, 0)

    def run(self) -> None:
        self.watch.run(self.on_second_copy)

    def on_second_copy(self) -> None:
        self.second_copies += 1
        if self.handler_failure is not None:
            raise self.handler_failure

    def stop_after_waits(self, count: int) -> None:
        def on_wait(waits: int) -> None:
            if waits == count:
                self.watch.stop()

        self.listener.on_wait = on_wait


class BlockedWatcher:
    def __init__(self, slice_seconds, finish_slices):
        self.listener = FakeListener([True])
        self.entered = threading.Event()
        self.release = threading.Event()
        self.listener.on_wait = self.block_the_first_wait
        self.second_copies = 0
        self.before_return = None
        self.watch = SecondCopyWatch(
            self.listener, lambda failure: None, slice_seconds, finish_slices
        )
        self.runner = threading.Thread(target=self.watch.run, args=(self.count,))
        self.stopper = None
        self.listener_closed_when_stop_returned = []

    def count(self):
        self.second_copies += 1

    def block_the_first_wait(self, waits):
        if waits == 1:
            self.entered.set()
            self.release.wait(5)
            if self.before_return is not None:
                self.before_return()

    def start_watching(self):
        self.runner.start()
        if not self.entered.wait(5):
            raise AssertionError("the watcher never started waiting")

    def stop_from_another_thread(self):
        def stop():
            self.watch.stop()
            self.listener_closed_when_stop_returned.append(self.listener.closed)

        self.stopper = threading.Thread(target=stop)
        self.stopper.start()

    def finish(self):
        self.release.set()
        self.runner.join(5)
        if self.stopper is not None:
            self.stopper.join(5)


class StopTests(unittest.TestCase):
    def test_a_signal_that_arrives_with_the_stop_does_not_call_the_handler(self):
        watching = Watching(FakeListener([True]))
        watching.listener.on_wait = lambda waits: watching.watch.stop()

        watching.run()

        self.assertEqual(0, watching.second_copies)

    def test_stop_returns_only_after_the_watcher_closed_its_listener(self):
        blocked = BlockedWatcher(1.0, 10)
        blocked.start_watching()
        blocked.stop_from_another_thread()

        blocked.stopper.join(0.05)
        self.assertTrue(blocked.stopper.is_alive())
        blocked.finish()

        self.assertEqual([True], blocked.listener_closed_when_stop_returned)
        self.assertEqual(1, blocked.listener.close_calls)

    def test_a_signal_returned_by_a_wait_blocked_while_another_thread_stops_is_dropped(
        self,
    ):
        blocked = BlockedWatcher(0.01, 0)
        blocked.start_watching()

        def stop_on_another_thread():
            stopper = threading.Thread(target=blocked.watch.stop)
            stopper.start()
            stopper.join(5)

        blocked.before_return = stop_on_another_thread
        blocked.finish()

        self.assertEqual(0, blocked.second_copies)

    def test_stop_does_not_wait_forever_for_a_watcher_that_never_returns(self):
        blocked = BlockedWatcher(0.01, 1)
        blocked.start_watching()

        blocked.stop_from_another_thread()
        blocked.stopper.join(5)

        self.assertFalse(blocked.stopper.is_alive())
        self.assertEqual([False], blocked.listener_closed_when_stop_returned)
        blocked.finish()

    def test_stopping_a_watch_that_never_ran_closes_its_listener_once(self):
        watching = Watching(FakeListener())

        watching.watch.stop()
        watching.run()

        self.assertEqual(1, watching.listener.close_calls)
        self.assertEqual([], watching.listener.waits)

    def test_a_watch_that_ran_and_was_stopped_closes_its_listener_once(self):
        watching = Watching(FakeListener())
        watching.stop_after_waits(1)

        watching.run()
        watching.watch.stop()

        self.assertEqual(1, watching.listener.close_calls)


class SecondCopyWatchTests(unittest.TestCase):
    def test_each_signal_calls_the_handler_once(self):
        watching = Watching(FakeListener([False, True, False, True, True]))
        watching.stop_after_waits(6)

        watching.run()

        self.assertEqual(3, watching.second_copies)

    def test_without_a_signal_the_handler_is_never_called(self):
        watching = Watching(FakeListener())
        watching.stop_after_waits(4)

        watching.run()

        self.assertEqual(0, watching.second_copies)
        self.assertEqual(4, len(watching.listener.waits))

    def test_every_wait_is_a_short_slice_so_a_stop_is_noticed(self):
        watching = Watching(FakeListener())
        watching.stop_after_waits(2)

        watching.run()

        self.assertEqual([0.25, 0.25], watching.listener.waits)

    def test_the_default_slice_is_the_one_of_the_tray_settings(self):
        listener = FakeListener()
        watch = SecondCopyWatch(listener, lambda failure: None, finish_slices=0)
        listener.on_wait = lambda waits: watch.stop()

        watch.run(lambda: None)

        self.assertEqual([shell_settings.INSTANCE_WATCH_SLICE_SECONDS], listener.waits)

    def test_a_watch_stopped_before_it_runs_waits_for_nothing_and_closes_the_listener(
        self,
    ):
        watching = Watching(FakeListener([True]))
        watching.watch.stop()

        watching.run()

        self.assertEqual([], watching.listener.waits)
        self.assertEqual(0, watching.second_copies)
        self.assertTrue(watching.listener.closed)

    def test_the_listener_is_closed_when_the_watch_ends(self):
        watching = Watching(FakeListener())
        watching.stop_after_waits(1)

        watching.run()

        self.assertTrue(watching.listener.closed)

    def test_the_listener_stays_open_while_the_watch_runs(self):
        watching = Watching(FakeListener())
        open_during_waits = []
        watching.listener.on_wait = lambda waits: (
            open_during_waits.append(not watching.listener.closed),
            watching.watch.stop() if waits == 3 else None,
        )

        watching.run()

        self.assertEqual([True, True, True], open_during_waits)

    def test_a_failing_handler_is_reported_and_the_watch_keeps_listening(self):
        watching = Watching(FakeListener([True, True]))
        watching.handler_failure = RuntimeError("notification refused")
        watching.stop_after_waits(3)

        watching.run()

        self.assertEqual(2, watching.second_copies)
        self.assertEqual(
            ["notification refused"] * 2, [str(f) for f in watching.failures]
        )

    def test_a_failing_wait_is_reported_and_ends_the_watch_with_the_listener_closed(
        self,
    ):
        watching = Watching(FakeListener())
        watching.listener.wait_failure = OSError("handle is invalid")

        watching.run()

        self.assertEqual(["handle is invalid"], [str(f) for f in watching.failures])
        self.assertEqual(1, len(watching.listener.waits))
        self.assertTrue(watching.listener.closed)

    def test_a_listener_that_cannot_close_is_reported_not_raised(self):
        watching = Watching(FakeListener())
        watching.listener.close_failure = OSError("already closed")
        watching.stop_after_waits(1)

        watching.run()

        self.assertEqual(["already closed"], [str(f) for f in watching.failures])

    def test_a_report_that_fails_does_not_stop_the_watch(self):
        listener = FakeListener([True, True])
        watch = SecondCopyWatch(listener, self.fail, 0.25, 0)
        listener.on_wait = lambda waits: watch.stop() if waits == 3 else None

        watch.run(self.fail)

        self.assertEqual(3, len(listener.waits))

    @staticmethod
    def fail(*unused):
        raise RuntimeError("log is locked")


class OpenWatchTests(unittest.TestCase):
    def test_a_watch_is_built_on_the_listener_of_the_line(self):
        line = FakeLine()
        watch = SecondCopyWatch.open(line_of(line), lambda failure: None)

        watch.stop()

        self.assertEqual(1, line.listened)
        self.assertEqual(1, line.listener.close_calls)

    def test_a_line_that_cannot_listen_gives_no_watch_and_a_report(self):
        line = FakeLine()
        line.listen_failure = OSError("no kernel object")
        failures = []

        watch = SecondCopyWatch.open(line_of(line), failures.append)

        self.assertIsNone(watch)
        self.assertEqual(["no kernel object"], [str(f) for f in failures])


class AnnounceTests(unittest.TestCase):
    def test_the_second_copy_sends_exactly_one_signal(self):
        line = FakeLine()

        announce_second_copy(line_of(line), lambda failure: None)

        self.assertEqual(1, line.announced)

    def test_a_failed_signal_is_reported_and_does_not_reach_the_caller(self):
        line = FakeLine()
        line.announce_failure = OSError("access denied")
        failures = []

        announce_second_copy(line_of(line), failures.append)

        self.assertEqual(["access denied"], [str(f) for f in failures])

    def test_a_failed_signal_with_a_failing_report_still_returns(self):
        line = FakeLine()
        line.announce_failure = OSError("access denied")

        def broken_report(failure):
            raise RuntimeError("log is locked")

        announce_second_copy(line_of(line), broken_report)


class InstanceNamesTests(unittest.TestCase):
    def test_the_signal_is_per_logon_session_like_the_instance_mutex(self):
        self.assertTrue(shell_settings.INSTANCE_EVENT_NAME.startswith("Local\\"))
        self.assertEqual(1, shell_settings.INSTANCE_EVENT_NAME.count("\\"))

    def test_the_signal_does_not_share_the_name_of_the_instance_mutex(self):
        self.assertNotEqual(
            shell_settings.INSTANCE_EVENT_NAME, shell_settings.INSTANCE_MUTEX_NAME
        )

    def test_the_tray_is_not_held_up_by_the_watch_for_longer_than_a_poll(self):
        self.assertLessEqual(
            shell_settings.INSTANCE_WATCH_SLICE_SECONDS, settings.POLL_INTERVAL_SECONDS
        )


if __name__ == "__main__":
    unittest.main()
