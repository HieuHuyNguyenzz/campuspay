"""Tests for PaymentService, monkeypatching, and external isolation."""

import pytest
import requests
from campuspay.exceptions import (
    AccountNotFoundError,
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.service import PaymentService


# A dummy HTTP response class to simulate requests.post responses in unit tests
class DummyResponse:
    def __init__(self, status_code: int = 200, json_data: dict = None):
        self.status_code = status_code
        self._json_data = json_data or {"status": "ok"}

    def json(self):
        return self._json_data


def test_notification_missing_api_key_raises(monkeypatch, empty_repo):
    """Verify that MissingApiKeyError is raised when CAMPUSPAY_API_KEY is not set."""
    monkeypatch.delenv("CAMPUSPAY_API_KEY", raising=False)
    service = PaymentService(empty_repo)
    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification("alice.epita", 1000, "Coffee")


def test_notification_success_mocked(monkeypatch, empty_repo):
    """Verify successful notification delivery when requests.post returns HTTP 200."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_secret_key_123")
    captured = {}

    def fake_post(url, headers, json, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["timeout"] = timeout
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(empty_repo)
    result = service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")

    assert result is True
    assert captured["url"] == PaymentService.DEFAULT_NOTIFICATION_URL
    assert captured["headers"]["Authorization"] == "Bearer test_secret_key_123"
    assert captured["json"] == {
        "student_id": "alice.epita",
        "amount_cents": 1500,
        "message": "Cafeteria lunch",
    }
    assert captured["timeout"] == 5.0


def test_notification_network_failure_handled(monkeypatch, empty_repo):
    """Verify that network outages (ConnectionError) raise NotificationFailedError cleanly."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fake_failing_post(url, headers, json, timeout):
        raise requests.exceptions.ConnectionError("DNS failure: host unreachable")

    monkeypatch.setattr(requests, "post", fake_failing_post)
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="Failed to reach notification gateway"):
        service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")


def test_notification_http_500_raises(monkeypatch, empty_repo):
    """Verify that external HTTP server error responses raise NotificationFailedError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: DummyResponse(status_code=500))
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="500"):
        service.send_payment_notification("alice.epita", 500, "Coffee")


def test_pay_with_discount_success(monkeypatch, funded_repo):
    """Verify that Alice ('boursier') gets a 20% discount, is charged 800 cents, and receives a notification."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    notified = []

    def fake_post(url, headers, json, timeout):
        notified.append(json)
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(funded_repo)

    charged = service.pay_with_discount("alice.epita", 1000, "Algorithms Book")

    assert charged == 800
    assert funded_repo.get_wallet("alice.epita").balance_cents == 4200
    assert len(notified) == 1
    assert notified[0]["amount_cents"] == 800


def test_pay_with_discount_insufficient_funds_raises(monkeypatch, funded_repo):
    """Verify that Bob (2000 cents) attempting to buy a 50.00€ item raises InsufficientFundsError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    service = PaymentService(funded_repo)

    with pytest.raises(InsufficientFundsError):
        service.pay_with_discount("bob.epita", 5000, "Computer monitor")

    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000


def test_notification_empty_api_key_raises(monkeypatch, empty_repo):
    """Verify that an empty CAMPUSPAY_API_KEY raises MissingApiKeyError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "")
    service = PaymentService(empty_repo)

    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification("alice.epita", 1000, "Coffee")


def test_pay_with_discount_standard_profile_no_discount(monkeypatch, funded_repo):
    """Verify that a standard profile student pays full price with zero discount."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: DummyResponse(status_code=200))
    service = PaymentService(funded_repo)

    charged = service.pay_with_discount("bob.epita", 1000, "Notebook")

    assert charged == 1000
    assert funded_repo.get_wallet("bob.epita").balance_cents == 1000


def test_pay_with_discount_unknown_account_raises(monkeypatch, funded_repo):
    """Verify that paying from an unregistered account raises AccountNotFoundError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    service = PaymentService(funded_repo)

    with pytest.raises(AccountNotFoundError):
        service.pay_with_discount("ghost.user", 500, "Snack")
