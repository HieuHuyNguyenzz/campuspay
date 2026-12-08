"""Tests for Wallet initialization, validation, and discount calculation."""

import pytest
from campuspay.exceptions import InvalidProfileError, NegativeBalanceError
from campuspay.wallet import Wallet, calculate_discount


def test_wallet_creation_valid():
    """Verify that a valid wallet can be created with expected attributes and default profile."""
    wallet = Wallet(student_id="charlie.epita", balance_cents=1500)
    assert wallet.student_id == "charlie.epita"
    assert wallet.balance_cents == 1500
    assert wallet.profile == "standard"

    boursier_wallet = Wallet(student_id="alice.epita", balance_cents=0, profile="boursier")
    assert boursier_wallet.student_id == "alice.epita"
    assert boursier_wallet.balance_cents == 0
    assert boursier_wallet.profile == "boursier"


def test_wallet_creation_negative_balance_raises():
    """Verify that creating a wallet with negative balance raises NegativeBalanceError."""
    with pytest.raises(NegativeBalanceError):
        Wallet(student_id="bad.student", balance_cents=-500)


def test_wallet_creation_invalid_profile_raises():
    """Verify that creating a wallet with an unknown profile raises InvalidProfileError."""
    with pytest.raises(InvalidProfileError):
        Wallet(student_id="bad.profile", balance_cents=1000, profile="vip")


@pytest.mark.parametrize(
    "amount_cents, profile, expected_discount",
    [
        (1000, "boursier", 200),
        (1555, "boursier", 311),
        (1000, "standard", 0),
        (0, "boursier", 0),
        (0, "standard", 0),
    ],
)
def test_calculate_discount_valid(amount_cents: int, profile: str, expected_discount: int):
    """Test discount calculation across different profiles and amounts."""
    result = calculate_discount(amount_cents, profile)
    assert result == expected_discount


def test_calculate_discount_negative_amount_raises():
    """Verify that a negative purchase amount raises ValueError."""
    with pytest.raises(ValueError, match="negative"):
        calculate_discount(-100, "standard")


def test_calculate_discount_invalid_profile_raises():
    """Verify that an unsupported profile raises InvalidProfileError."""
    with pytest.raises(InvalidProfileError):
        calculate_discount(1000, "alumni")
