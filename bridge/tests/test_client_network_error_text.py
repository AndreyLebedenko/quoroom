"""Bug client-network-error-exposes-session-token: network errors carry no URL."""

import unittest
from unittest.mock import patch

import requests

from sessionchat import client
from tests.test_client_messaging_commands import (
    LANGUAGES,
    MessagingCase,
    sent,
)
from tests.test_client_session_commands import AGENT, BROKER_URL, Outcome
from tests.test_listener import Clock

LEAKED_TOKEN = "LEAKED-7f3a9c41d2e8"
UNREACHABLE = {"en": "unreachable", "ru": "недоступен"}
URL_FRAGMENTS = (
    LEAKED_TOKEN,
    "token=",
    "agent=",
    "Max retries exceeded",
    "HTTPConnectionPool",
    "/wait?",
    "/inbox?",
)


def timeout_carrying(path: str) -> requests.exceptions.ConnectTimeout:
    return requests.exceptions.ConnectTimeout(
        "HTTPConnectionPool(host='127.0.0.1', port=8770): Max retries exceeded "
        f"with url: {path}?agent={AGENT}&token={LEAKED_TOKEN} "
        "(Caused by ConnectTimeoutError('Connection to 127.0.0.1 timed out'))"
    )


class NetworkErrorTextCase(MessagingCase):
    def assert_safe_and_unreachable(self, outcome: Outcome, language: str) -> None:
        for fragment in URL_FRAGMENTS:
            self.assertNotIn(fragment, outcome.everything)
        self.assertIn(UNREACHABLE[language], outcome.everything)
        self.assertIn("ConnectTimeout", outcome.everything)

    def wait_lost(self, error: Exception) -> Outcome:
        self.store_credentials()
        with (
            patch.object(client.requests, "get", side_effect=[error] * 50),
            patch.object(client, "time", Clock()),
            patch.object(client, "DEAF_SECONDS", 9.0),
        ):
            return self.run_command(client.do_wait, agent=AGENT)


class WaitNetworkErrorTests(NetworkErrorTextCase):
    def test_losing_the_broker_prints_no_url_and_no_token_in_either_language(self):
        for language in LANGUAGES:
            self.start_language(language)
            with self.subTest(language=language):
                outcome = self.wait_lost(timeout_carrying("/wait"))
                self.assertEqual(outcome.code, 1)
                self.assert_safe_and_unreachable(outcome, language)


class InboxNetworkErrorTests(NetworkErrorTextCase):
    def test_an_unreachable_broker_prints_no_url_and_no_token_in_either_language(self):
        for language in LANGUAGES:
            self.start_language(language)
            with self.subTest(language=language):
                outcome = self.inbox(failure=timeout_carrying("/inbox"))
                self.assertEqual(outcome.code, 1)
                self.assert_safe_and_unreachable(outcome, language)


class AskNetworkErrorTests(NetworkErrorTextCase):
    def test_losing_the_broker_while_waiting_prints_no_url_and_no_token(self):
        for language in LANGUAGES:
            self.start_language(language)
            self.store_credentials()
            with self.subTest(language=language):
                outcome = self.ask(sent(language), [timeout_carrying("/wait")])
                self.assertEqual(outcome.result["code"], "broker_unreachable")
                self.assertIn("ConnectTimeout", outcome.everything)
                for fragment in URL_FRAGMENTS:
                    self.assertNotIn(fragment, outcome.everything)

    def test_an_unreachable_broker_on_the_first_request_prints_no_url(self):
        for language in LANGUAGES:
            self.start_language(language)
            self.store_credentials()
            with self.subTest(language=language):
                outcome = self.ask(post_failure=timeout_carrying("/say"))
                self.assert_safe_and_unreachable(outcome, language)


class PostCommandsNetworkErrorTests(NetworkErrorTextCase):
    def test_say_prints_no_url_when_the_broker_is_unreachable(self):
        for language in LANGUAGES:
            self.start_language(language)
            self.store_credentials()
            with self.subTest(language=language):
                outcome = self.say(failure=timeout_carrying("/say"))
                self.assert_safe_and_unreachable(outcome, language)

    def test_login_prints_no_url_from_the_error_when_the_broker_is_unreachable(self):
        for language in LANGUAGES:
            self.start_language(language)
            with self.subTest(language=language):
                outcome = self.login(failure=timeout_carrying("/login"))
                self.assert_safe_and_unreachable(outcome, language)
                self.assertIn(BROKER_URL, outcome.everything)

    def test_logout_prints_no_url_when_the_broker_is_unreachable(self):
        for language in LANGUAGES:
            self.start_language(language)
            self.store_credentials()
            with self.subTest(language=language):
                outcome = self.logout(failure=timeout_carrying("/logout"))
                self.assert_safe_and_unreachable(outcome, language)

    def test_status_prints_no_url_from_the_error_when_the_broker_is_unreachable(self):
        for language in LANGUAGES:
            self.start_language(language)
            with self.subTest(language=language):
                outcome = self.status(failure=timeout_carrying("/status"))
                self.assert_safe_and_unreachable(outcome, language)
                self.assertIn(BROKER_URL, outcome.everything)


class NetworkFailureTextTests(unittest.TestCase):
    def test_the_text_is_the_class_name_of_the_error(self):
        self.assertEqual(
            client.network_failure(timeout_carrying("/wait")), "ConnectTimeout"
        )
        self.assertEqual(
            client.network_failure(requests.ConnectionError("down")), "ConnectionError"
        )

    def test_the_text_does_not_depend_on_the_message_of_the_error(self):
        self.assertEqual(
            client.network_failure(requests.ReadTimeout(f"url token={LEAKED_TOKEN}")),
            "ReadTimeout",
        )


if __name__ == "__main__":
    unittest.main()
