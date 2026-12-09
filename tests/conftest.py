"""Shared PyTest fixtures for the CampusPay test suite."""

import pytest
from campuspay.wallet import Wallet
from campuspay.repository import WalletRepository


@pytest.fixture
def empty_repo():
    """Provides a fresh, empty WalletRepository for each test function."""
    repo = WalletRepository()
    yield repo
    repo.clear()


@pytest.fixture
def funded_repo(empty_repo):
    """Provides a repository pre-populated with Alice (50.00€, boursier) and Bob (20.00€, standard)."""
    alice = Wallet(student_id="alice.epita", balance_cents=5000, profile="boursier")
    bob = Wallet(student_id="bob.epita", balance_cents=2000, profile="standard")
    empty_repo.add_wallet(alice)
    empty_repo.add_wallet(bob)
    yield empty_repo
