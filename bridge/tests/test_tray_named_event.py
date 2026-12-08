"""Task tray-07: the Windows named event that carries the second copy's signal."""

import os
import unittest
import uuid

if os.name == "nt":
    from quoroomtray.named_event import open_named_event, raise_named_event


def unique_name() -> str:
    return f"Local\\QuoroomTrayTest-{uuid.uuid4()}"


@unittest.skipUnless(os.name == "nt", "named events are a Windows facility")
class NamedEventTests(unittest.TestCase):
    def open(self, name):
        event = open_named_event(name)
        self.addCleanup(event.close)
        return event

    def test_an_event_nobody_raised_times_out(self):
        self.assertFalse(self.open(unique_name()).wait(0.01))

    def test_a_raised_event_wakes_the_listener_of_the_same_name(self):
        name = unique_name()
        listener = self.open(name)

        raise_named_event(name)

        self.assertTrue(listener.wait(1.0))

    def test_a_raise_made_before_the_wait_is_kept_for_the_listener(self):
        name = unique_name()
        listener = self.open(name)
        raise_named_event(name)

        self.assertTrue(listener.wait(0))

    def test_one_raise_wakes_the_listener_once(self):
        name = unique_name()
        listener = self.open(name)
        raise_named_event(name)
        listener.wait(1.0)

        self.assertFalse(listener.wait(0.01))

    def test_two_raises_before_the_listener_looks_are_one_wake_up(self):
        name = unique_name()
        listener = self.open(name)
        raise_named_event(name)
        raise_named_event(name)

        self.assertTrue(listener.wait(0))
        self.assertFalse(listener.wait(0.01))

    def test_a_raise_of_another_name_does_not_wake_the_listener(self):
        listener = self.open(unique_name())

        raise_named_event(unique_name())

        self.assertFalse(listener.wait(0.01))

    def test_raising_when_nobody_listens_is_harmless(self):
        raise_named_event(unique_name())

    def test_closing_twice_is_harmless(self):
        event = self.open(unique_name())

        event.close()
        event.close()


if __name__ == "__main__":
    unittest.main()
