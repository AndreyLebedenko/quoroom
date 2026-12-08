"""Task tray-03: the start-up sequence and the single-instance guard."""

import threading
import unittest

from quoroomtray import settings
from quoroomtray.app import TraySeams, run_tray
from quoroomtray.process import ScriptOutcome
from quoroomtray.second_copy import SecondCopyLine, SecondCopyWatch
from quoroomtray.texts import TrayTexts
from tests.tray_fakes import (
    GREEN_PROBES,
    GREY_PROBES,
    ONLY_BROKER_PROBES,
    ONLY_STACK_PROBES,
    ManualSpawn,
    ScriptedLauncher,
)
from tests.tray_shell_fakes import (
    FakeClaim,
    FakeLine,
    FakeView,
    entry_with_text,
)

TEXTS = TrayTexts("en")
POLL_SECONDS = 5.0


class Start:
    def __init__(self, claim=None, view=None, probes=GREEN_PROBES, line=None):
        self.claim = claim
        self.claim_failure = None
        self.line = line or FakeLine()
        if claim is not None:
            claim.events = self.line.events
        self.view = view or FakeView()
        self.probes = probes if isinstance(probes, list) else [probes]
        self.launcher = ScriptedLauncher(ScriptOutcome(0, "Done."))
        self.views_built = 0
        self.observations = 0
        self.spawn = ManualSpawn()
        self.failures = []
        self.on_observe = None
        self.clock_calls = 0
        self.failing_clock_call = None

    def build_view(self):
        self.views_built += 1
        return self.view

    def observe(self):
        self.observations += 1
        if self.on_observe is not None:
            self.on_observe(self.observations)
        return self.probes[min(self.observations, len(self.probes)) - 1]

    def clock(self):
        self.clock_calls += 1
        if self.clock_calls == self.failing_clock_call:
            raise RuntimeError("clock blew up")
        return self.observations * POLL_SECONDS

    def run_pending_work_except_the_watch(self):
        for _ in range(2):
            work_items = [
                work for work in self.spawn.pending if not self.is_the_watch(work)
            ]
            for work in work_items:
                self.spawn.pending.remove(work)
                work()

    @staticmethod
    def is_the_watch(work):
        owner = getattr(getattr(work, "func", None), "__self__", None)
        return isinstance(owner, SecondCopyWatch)

    def press_exit(self):
        entry_with_text(self.view.first, TEXTS.text("tray.exit")).on_select()

    def claim_instance(self):
        self.line.events.append("claim")
        if self.claim_failure is not None:
            raise self.claim_failure
        return self.claim

    def run(self):
        return run_tray(
            self.claim_instance,
            SecondCopyLine(self.line.listen, self.line.announce),
            self.build_view,
            self.observe,
            TEXTS,
            lambda url: None,
            lambda path: None,
            self.failures.append,
            TraySeams(self.spawn, self.launcher, self.clock, 0),
        )


class SingleInstanceTests(unittest.TestCase):
    def test_a_second_copy_exits_without_building_the_icon(self):
        start = Start(claim=None)

        exit_code = start.run()

        self.assertEqual(0, exit_code)
        self.assertEqual(0, start.views_built)

    def test_a_second_copy_does_not_probe_the_stand_or_start_polling(self):
        start = Start(claim=None)

        start.run()

        self.assertEqual(0, start.observations)
        self.assertEqual([], start.spawn.pending)

    def test_the_first_copy_builds_the_icon_and_runs_it(self):
        start = Start(claim=FakeClaim())

        start.run()

        self.assertEqual(1, start.views_built)
        self.assertIsNotNone(start.view.first)

    def test_the_claim_is_held_while_the_icon_runs_and_released_when_it_ends(self):
        claim = FakeClaim()
        held_while_running = []
        start = Start(
            claim=claim,
            view=FakeView(lambda view: held_while_running.append(claim.closed)),
        )

        start.run()

        self.assertEqual([False], held_while_running)
        self.assertTrue(claim.closed)

    def test_the_claim_is_released_even_when_the_icon_fails(self):
        claim = FakeClaim()

        def failing(view):
            raise RuntimeError("shell crashed")

        start = Start(claim=claim, view=FakeView(failing))

        with self.assertRaises(RuntimeError):
            start.run()

        self.assertTrue(claim.closed)


class StartUpSequenceTests(unittest.TestCase):
    def test_the_icon_opens_with_a_snapshot_probed_before_it_appears(self):
        start = Start(claim=FakeClaim())

        start.run()

        self.assertEqual(1, start.observations)

    def test_the_poll_loop_and_the_watch_are_started_only_when_the_icon_is_ready(self):
        pending_when_ready = []
        pending_when_built = []
        start = Start(
            claim=FakeClaim(),
            view=FakeView(
                lambda view: pending_when_ready.append(len(start.spawn.pending))
            ),
        )
        build_view = start.build_view
        start.build_view = lambda: (
            pending_when_built.append(len(start.spawn.pending)),
            build_view(),
        )[1]

        start.run()

        self.assertEqual([0], pending_when_built)
        self.assertEqual([2], pending_when_ready)

    def test_exit_from_the_menu_stops_the_icon_and_ends_the_queued_poll_loop(self):
        def choose_exit(view):
            entry_with_text(view.first, TEXTS.text("tray.exit")).on_select()

        start = Start(claim=FakeClaim(), view=FakeView(choose_exit))

        start.run()
        start.spawn.run_all()

        self.assertTrue(start.view.stopped)
        self.assertEqual(1, start.observations)
        self.assertEqual([], start.view.shown)


class SecondCopyTests(unittest.TestCase):
    def test_a_second_copy_signals_the_running_tray_exactly_once(self):
        start = Start(claim=None)

        start.run()

        self.assertEqual(1, start.line.announced)

    def test_a_second_copy_closes_its_own_listener_before_it_signals(self):
        start = Start(claim=None)

        start.run()

        self.assertEqual(["listen", "claim", "close", "announce"], start.line.events)
        self.assertEqual(1, start.line.listener.close_calls)

    def test_a_second_copy_whose_claim_fails_closes_its_listener_and_raises(self):
        start = Start(claim=None)
        start.claim_failure = OSError("no mutex")

        with self.assertRaises(OSError):
            start.run()

        self.assertEqual(1, start.line.listener.close_calls)
        self.assertEqual(0, start.line.announced)

    def test_the_event_is_opened_before_the_mutex_is_claimed(self):
        start = Start(claim=FakeClaim())

        start.run()

        self.assertEqual(["listen", "claim"], start.line.events[:2])

    def test_a_second_copy_whose_signal_fails_still_exits_with_zero(self):
        start = Start(claim=None)
        start.line.announce_failure = OSError("access denied")

        exit_code = start.run()

        self.assertEqual(0, exit_code)
        self.assertEqual(["access denied"], [str(f) for f in start.failures])

    def test_the_first_copy_never_signals(self):
        start = Start(claim=FakeClaim())

        start.run()

        self.assertEqual(0, start.line.announced)

    def test_the_first_copy_listens_before_the_icon_is_built(self):
        start = Start(claim=FakeClaim())
        build_view = start.build_view
        start.build_view = lambda: (
            start.line.events.append("build_view"),
            build_view(),
        )[1]

        start.run()

        self.assertEqual(["listen", "claim", "build_view"], start.line.events[:3])

    def test_the_first_copy_listens_once(self):
        start = Start(claim=FakeClaim())

        start.run()

        self.assertEqual(1, start.line.listened)

    def test_the_listener_is_closed_exactly_once_and_before_the_claim_is_released(
        self,
    ):
        start = Start(claim=FakeClaim())

        start.run()

        self.assertEqual(1, start.line.listener.close_calls)
        self.assertEqual(["close", "release"], start.line.events[-2:])

    def test_a_running_watcher_is_finished_and_its_listener_closed_before_release(
        self,
    ):
        start = Start(claim=FakeClaim())

        self.run_with_signals(start, [True])

        self.assertEqual(1, start.line.listener.close_calls)
        self.assertEqual(["close", "release"], start.line.events[-2:])

    def test_a_watcher_that_does_not_return_in_time_is_left_to_close_after_the_release(
        self,
    ):
        start = Start(claim=FakeClaim())
        listener = start.line.listener
        entered = threading.Event()
        unblocked = threading.Event()
        threads = []

        def block_the_first_wait(waits):
            if waits == 1:
                entered.set()
                unblocked.wait(5)

        listener.on_wait = block_the_first_wait

        def while_running(view):
            thread = threading.Thread(target=start.spawn.pending[1])
            thread.start()
            threads.append(thread)
            self.assertTrue(entered.wait(5))
            start.press_exit()

        start.view.while_running = while_running

        start.run()

        self.assertEqual("release", start.line.events[-1])
        self.assertEqual(0, listener.close_calls)
        unblocked.set()
        threads[0].join(5)
        self.assertFalse(threads[0].is_alive())
        self.assertEqual(1, listener.close_calls)
        self.assertEqual(["release", "close"], start.line.events[-2:])

    def test_a_view_that_cannot_be_built_closes_the_listener_and_the_claim(self):
        claim = FakeClaim()
        start = Start(claim=claim)

        def broken():
            raise RuntimeError("no icon")

        start.build_view = broken

        with self.assertRaises(RuntimeError):
            start.run()

        self.assertEqual(1, start.line.listener.close_calls)
        self.assertEqual(["close", "release"], start.line.events[-2:])

    def run_with_signals(self, start, signals):
        listener = start.line.listener
        listener.signals = list(signals)
        consumed = threading.Event()
        listener.on_wait = lambda waits: (
            consumed.set() if waits > len(signals) else None
        )
        threads = []

        def while_running(view):
            thread = threading.Thread(target=start.spawn.pending[1])
            thread.start()
            threads.append(thread)
            self.assertTrue(consumed.wait(5))
            start.press_exit()

        start.view.while_running = while_running
        start.run()
        threads[0].join(5)
        self.assertFalse(threads[0].is_alive())

    def test_a_signal_makes_the_running_icon_show_the_already_running_notice(self):
        start = Start(claim=FakeClaim())

        self.run_with_signals(start, [True])

        self.assertEqual([TEXTS.text("tray.already_running")], start.view.notifications)

    def test_every_signal_shows_the_notice_again(self):
        start = Start(claim=FakeClaim())

        self.run_with_signals(start, [True, False, True])

        self.assertEqual(2, len(start.view.notifications))

    def test_the_notice_is_english_and_russian(self):
        for language, expected in (
            ("en", "Quoroom is already running"),
            ("ru", "Quoroom уже запущен"),
        ):
            with self.subTest(language=language):
                self.assertEqual(
                    expected, TrayTexts(language).text("tray.already_running")
                )

    def test_a_signal_leaves_the_state_polling_and_menu_of_the_running_tray_alone(
        self,
    ):
        start = Start(claim=FakeClaim())

        self.run_with_signals(start, [True, True])

        self.assertEqual(1, start.observations)
        self.assertEqual([], start.view.shown)
        self.assertEqual([], start.launcher.scripts)

    def test_a_failing_notification_is_reported_and_the_tray_keeps_running(self):
        start = Start(claim=FakeClaim())

        def refuse(text):
            raise RuntimeError("notification refused")

        start.view.notify = refuse

        self.run_with_signals(start, [True])

        self.assertEqual(["notification refused"], [str(f) for f in start.failures])
        self.assertTrue(start.view.stopped)

    def test_the_watch_ends_and_closes_its_listener_when_the_tray_ends(self):
        start = Start(claim=FakeClaim())
        start.view.while_running = lambda view: start.press_exit()

        start.run()
        start.spawn.run_all()

        self.assertEqual([], start.line.listener.waits)
        self.assertTrue(start.line.listener.closed)

    def test_the_listener_is_not_closed_while_the_icon_runs(self):
        start = Start(claim=FakeClaim())
        closed_while_running = []
        start.view.while_running = lambda view: closed_while_running.append(
            start.line.listener.closed
        )

        start.run()

        self.assertEqual([False], closed_while_running)

    def test_a_line_that_cannot_listen_leaves_the_tray_running_and_reported(self):
        start = Start(claim=FakeClaim())
        start.line.listen_failure = OSError("no kernel object")

        exit_code = start.run()

        self.assertEqual(0, exit_code)
        self.assertIsNotNone(start.view.first)
        self.assertEqual(["no kernel object"], [str(f) for f in start.failures])
        self.assertEqual(1, len(start.spawn.pending))

    def test_a_watch_that_cannot_be_spawned_leaves_the_tray_running_and_reported(self):
        start = Start(claim=FakeClaim())
        spawned = []

        def spawn(work):
            if spawned:
                raise RuntimeError("cannot start thread")
            spawned.append(work)

        start.spawn = spawn

        exit_code = start.run()

        self.assertEqual(0, exit_code)
        self.assertEqual(["cannot start thread"], [str(f) for f in start.failures])
        self.assertEqual(1, len(spawned))
        self.assertEqual(1, start.line.listener.close_calls)

    def test_the_claim_is_released_after_the_watch_is_stopped(self):
        claim = FakeClaim()
        start = Start(claim=claim)
        start.view.while_running = lambda view: start.press_exit()

        start.run()

        self.assertTrue(claim.closed)


def run_polls_until(start, last_observation):
    def work(view):
        previous = start.on_observe

        def on_observe(count):
            if previous is not None:
                previous(count)
            if count == last_observation:
                start.press_exit()

        start.on_observe = on_observe
        start.run_pending_work_except_the_watch()

    start.view.while_running = work
    return start


REBOOT_SEQUENCE = [
    GREY_PROBES,
    GREY_PROBES,
    ONLY_STACK_PROBES,
    ONLY_STACK_PROBES,
]


class LoginRuleTests(unittest.TestCase):
    def run_polls(self, probes, last_observation):
        start = Start(claim=FakeClaim(), probes=probes)
        run_polls_until(start, last_observation)
        start.run()
        return start

    def test_the_reboot_sequence_runs_start_ps1_on_the_second_half_state_poll(self):
        start = self.run_polls(REBOOT_SEQUENCE, 5)

        self.assertEqual([settings.START_SCRIPT], start.launcher.scripts)

    def test_the_first_half_state_poll_alone_launches_nothing(self):
        start = self.run_polls(REBOOT_SEQUENCE, 3)

        self.assertEqual([], start.launcher.scripts)

    def test_the_icon_turns_yellow_on_the_poll_that_launched_start(self):
        start = self.run_polls(REBOOT_SEQUENCE, 5)

        starting = TEXTS.text("tray.status_starting")
        self.assertTrue(any(starting in shown.tooltip for shown in start.view.shown))

    def test_the_half_state_persisting_after_the_launch_does_not_launch_again(self):
        start = self.run_polls(REBOOT_SEQUENCE + [ONLY_STACK_PROBES] * 5, 9)

        self.assertEqual([settings.START_SCRIPT], start.launcher.scripts)

    def test_a_single_observation_at_start_up_never_launches_start(self):
        start = Start(claim=FakeClaim(), probes=ONLY_STACK_PROBES)

        def exit_at_once(view):
            start.press_exit()
            start.run_pending_work_except_the_watch()

        start.view.while_running = exit_at_once

        start.run()

        self.assertEqual(1, start.observations)
        self.assertEqual([], start.launcher.scripts)

    def test_a_stand_stopped_on_purpose_is_never_started(self):
        start = self.run_polls(GREY_PROBES, 8)

        self.assertEqual([], start.launcher.scripts)

    def test_a_running_stand_is_left_alone(self):
        start = self.run_polls(GREEN_PROBES, 8)

        self.assertEqual([], start.launcher.scripts)

    def test_a_broker_without_the_stack_is_left_alone(self):
        start = self.run_polls(ONLY_BROKER_PROBES, 8)

        self.assertEqual([], start.launcher.scripts)

    def test_a_manual_start_passing_through_the_half_state_is_left_alone(self):
        sequence = [GREY_PROBES, ONLY_STACK_PROBES, GREEN_PROBES, ONLY_STACK_PROBES]
        start = self.run_polls(sequence + [ONLY_STACK_PROBES] * 4, 8)

        self.assertEqual([], start.launcher.scripts)

    def test_no_second_copy_applies_the_login_rule(self):
        start = Start(claim=None, probes=ONLY_STACK_PROBES)

        start.run()
        start.spawn.run_all()

        self.assertEqual([], start.launcher.scripts)
        self.assertEqual(0, start.observations)

    def test_a_failing_login_rule_is_reported_and_the_icon_still_opens(self):
        start = Start(claim=FakeClaim())
        start.failing_clock_call = 2

        start.run()

        self.assertEqual(["clock blew up"], [str(f) for f in start.failures])
        self.assertIsNotNone(start.view.first)


if __name__ == "__main__":
    unittest.main()
