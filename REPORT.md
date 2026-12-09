# TP 3 — Student Team Report: TDD Relay & CampusPay

**Course:** Engineering Tools — Session 3 (CM3)  
**Institution:** EPITA — School of Engineering and Computer Science  
**Instructor:** Ismail Lachheb  

---

## 👥 Team Information

*(Completed solo — all three TDD Relay roles A, B, and C were executed sequentially following strict RED → GREEN Git handoffs.)*

| Role | Student Full Name | EPITA Login | GitHub Username | Assigned Lead Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| **Student A** | Huy-Hieu Nguyen | `huy-hieu.nguyen` | `@HieuHuyNguyenzz` | Cycle 1 Tests (RED) & Cycle 3 Logic (GREEN) |
| **Student B** | Huy-Hieu Nguyen | `huy-hieu.nguyen` | `@HieuHuyNguyenzz` | Cycle 2 Tests (RED) & Cycle 1 Logic (GREEN) |
| **Student C** | Huy-Hieu Nguyen | `huy-hieu.nguyen` | `@HieuHuyNguyenzz` | Cycle 3 Tests (RED) & Cycle 2 Logic (GREEN) |

- **Team / Group ID:** `Solo Bolo`
- **Team GitHub Repository:** `https://github.com/HieuHuyNguyenzz/campuspay`

---

## Part 1: Scaffolding, PyTest Setup & Fixture Architecture

### 1. PyTest Fixture Lifecycle (`yield` vs `return`)
*Explain why your `empty_repo` fixture in `conftest.py` uses `yield` instead of a plain `return`. Describe what happens before the `yield`, during test execution, and after the `yield`:*

> **Answer:**
> Using `yield` turns `empty_repo` into a generator fixture that supports both **setup** and guaranteed **teardown** within a single function, whereas `return` immediately exits the fixture and leaves no place for cleanup logic.
> - **Before `yield` (Setup):** PyTest creates a brand-new, empty `WalletRepository()` instance (`repo`).
> - **At/During `yield` (Execution):** PyTest pauses the fixture and injects `repo` into the test function (or downstream fixture such as `funded_repo`). The test runs its assertions against that instance.
> - **After `yield` (Teardown):** Once the test finishes — **even if an assertion fails or an exception is raised** — PyTest resumes execution right after `yield` and runs `repo.clear()`, clearing all stored wallets to guarantee zero state leakage.

### 2. State Isolation & Flaky Tests
*Why is state isolation between tests critical? What would happen if `empty_repo` were scoped as `scope="session"` and tests mutated the same dictionary without cleanup?*

> **Answer:**
> State isolation guarantees that every unit test is **deterministic, independent, and repeatable** regardless of execution order or parallelization.
> If `empty_repo` used `scope="session"` without teardown cleanup, all tests would share and mutate the same underlying `_wallets` dictionary:
> - Running `funded_repo` or `test_add_and_get_wallet` in a second test would raise unexpected `DuplicateAccountError` exceptions because `"alice.epita"`, `"bob.epita"`, or `"test.student"` already exist from earlier tests.
> - Balance mutations from `test_transfer_success` (Alice: 5000 → 3500, Bob: 2000 → 3500) or `test_pay_with_discount_success` would corrupt subsequent assertions that expect the initial balances (5000 and 2000).
> - As a result, tests would become **order-dependent and flaky** — passing when run individually (`pytest -k ...`) but failing when run together or in a different order.

---

## Part 2: TDD Cycle 1 — Models, Validation & Parametrization

**Tests Lead (RED):** Student A  
**Logic Implementer (GREEN):** Student B  

### 1. Inventory of Tests Designed for Cycle 1

| Test Function Name | Targeted Function / Class | Assertion Type / Expected Behavior |
| :--- | :--- | :--- |
| `test_wallet_creation_valid` | `Wallet` | Valid attribute initialization, default `"standard"` profile, and `0`-cent `"boursier"` boundary |
| `test_wallet_creation_negative_balance_raises` | `Wallet` | `pytest.raises(NegativeBalanceError)` on negative starting balance |
| `test_wallet_creation_invalid_profile_raises` | `Wallet` | `pytest.raises(InvalidProfileError)` on unrecognized profile (`"vip"`) |
| `test_calculate_discount_valid` | `calculate_discount` | Parametrized discount calculations across 5 `(amount, profile, expected)` cases |
| `test_calculate_discount_negative_amount_raises` | `calculate_discount` | `pytest.raises(ValueError, match="negative")` on negative purchase amount |
| `test_calculate_discount_invalid_profile_raises` | `calculate_discount` | `pytest.raises(InvalidProfileError)` on unrecognized profile (`"alumni"`) |

### 2. Parametrized Discount Matrix
*Paste the code snippet of your `@pytest.mark.parametrize` test:*

```python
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
```

### 3. Git TDD Evidence
- **Commit SHA for Failing Tests (RED):** `bf706bc` (`bf706bccf1a131fbe03e5bb778cdc1cda85cdfd4`) & `4797e37` (`4797e37a1b9fe74bbb115cd618c33f914d9c214e`) — *Commit messages: `test: add tests for wallet validation` & `test: add tests for parametrized discounts and valid fail`*
- **Commit SHA for Passing Logic (GREEN):** `446651c` (`446651c9fc23f3d58fd44274c0c6c0383cbb6e02`) — *Commit message: `feat(cycle1): implement wallet validation and discount calculation`*

---

## Part 3: TDD Cycle 2 — In-Memory Store & Atomic Transfers

**Tests Lead (RED):** Student B  
**Logic Implementer (GREEN):** Student C  

### 1. Inventory of Tests Designed for Cycle 2

| Test Function Name | Targeted Requirement | Expected Behavior |
| :--- | :--- | :--- |
| `test_add_and_get_wallet` | Storage & Retrieval | Store and retrieve wallet by `student_id`; verify `count() == 1` |
| `test_add_duplicate_wallet_raises` | Deduplication | `DuplicateAccountError` on existing `student_id` |
| `test_get_nonexistent_wallet_raises` | Lookup safety | `AccountNotFoundError` when `student_id` is unknown |
| `test_transfer_success` | Transfer logic | Funds moved accurately (Alice 5000 → 3500, Bob 2000 → 3500) |
| `test_transfer_insufficient_funds_leaves_balances_untouched` | Atomicity guarantee | `InsufficientFundsError` raised and both balances remain completely unchanged |
| `test_transfer_negative_amount_raises` | Positive amount invariant | `ValueError` (`match="positive"`) on negative (`-500`) and zero (`0`) amounts |
| `test_transfer_to_self_raises` | Self-transfer guard | `ValueError` (`match="same"`) when `from_id == to_id` |
| `test_transfer_unknown_account_raises` | Account existence guard | `AccountNotFoundError` when either sender or receiver is unregistered |

### 2. Atomic Transfer Verification
*Paste the code of your test proving that no funds were deducted when a transfer failed:*

```python
def test_transfer_insufficient_funds_leaves_balances_untouched(funded_repo):
    """Verify that a failed transfer leaves both accounts unchanged."""
    with pytest.raises(InsufficientFundsError):
        funded_repo.transfer("bob.epita", "alice.epita", 9999)

    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000
    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000
```

### 3. Git TDD Evidence
- **Commit SHA for Failing Tests (RED):** `a2cf040` (`a2cf0403f6ab8c9c3296c997fee71574986a297c`) — *Commit message: `test(cycle2): add repo fixtures and atomic transfer tests`*
- **Commit SHA for Passing Logic (GREEN):** `2201977` (`2201977dfde8840e78caefdfd634ddde8d68c16f`) — *Commit message: `feat(cycle2): implement WalletRepository in-memory store and transfer`*

---

## Part 4: TDD Cycle 3 — External Isolation & Mocking with `monkeypatch`

**Tests Lead (RED):** Student C  
**Logic Implementer (GREEN):** Student A  

### 1. Inventory of Tests Designed for Cycle 3

| Test Function Name | Mock Target | Simulating Scenario |
| :--- | :--- | :--- |
| `test_notification_missing_api_key_raises` | `monkeypatch.delenv` | Missing `CAMPUSPAY_API_KEY` raises `MissingApiKeyError` |
| `test_notification_empty_api_key_raises` | `monkeypatch.setenv` | Empty string `CAMPUSPAY_API_KEY=""` raises `MissingApiKeyError` |
| `test_notification_success_mocked` | `monkeypatch.setenv` + `monkeypatch.setattr` | Fake HTTP 200 without network; verifies URL, Bearer header, JSON payload, timeout |
| `test_notification_network_failure_handled` | `monkeypatch.setattr` | `requests.exceptions.ConnectionError` translated cleanly into `NotificationFailedError` |
| `test_notification_http_500_raises` | `monkeypatch.setattr` | Non-200 HTTP 500 response raises `NotificationFailedError` |
| `test_pay_with_discount_success` | Mocked `requests.post` + `funded_repo` | End-to-end payment for `"boursier"` student (1000 → 800 cents charged, balance 4200, notification sent) |
| `test_pay_with_discount_insufficient_funds_raises` | `monkeypatch.setenv` + `funded_repo` | Insufficient balance raises `InsufficientFundsError` without deducting funds |
| `test_pay_with_discount_standard_profile_no_discount` | Mocked `requests.post` + `funded_repo` | End-to-end payment for `"standard"` student (0% discount, full price charged) |
| `test_pay_with_discount_unknown_account_raises` | `monkeypatch.setenv` + `funded_repo` | Unregistered student raises `AccountNotFoundError` |

### 2. Network Isolation Proof
*Explain how your test proves that no real network packets were transmitted during test runs:*

> **Answer:**
> First, `PaymentService.DEFAULT_NOTIFICATION_URL` points to a non-routable internal hostname (`https://api.campuspay-notifications.internal/v1/notify`) that does not exist in DNS — any real HTTP request would immediately fail with a `ConnectionError` / DNS resolution error.
> Second, using `monkeypatch.setattr(requests, "post", fake_post)` replaces `requests.post` in memory with a local Python stub before `send_payment_notification` or `pay_with_discount` executes (and PyTest automatically restores the original `requests.post` during teardown). Because `fake_post` captures the call arguments in a local dictionary/list and directly returns a `DummyResponse` (or raises a simulated `ConnectionError`) without opening any socket, the tests pass deterministically in ~0.04s even inside a completely offline sandbox with zero network access.

### 3. Git TDD Evidence
- **Commit SHA for Failing Tests (RED):** `b7a9542` (`b7a954256ee731c7d71eb0858ea3508ca61ed07c`) — *Commit message: `test(cycle3): add mocked notification and payment integration tests`*
- **Commit SHA for Passing Logic (GREEN):** `7d4041f` (`7d4041fe46521f52f013a45791724077eece5c02`) — *Commit message: `feat(cycle3): implement resilient PaymentService`*
- **Commit SHA for Cycle 4 Quality Gate:** `b17542a` (`b17542aed47ce1d5ae21f14a544c54aefff134bd`) — *Commit message: `chore(cycle4): reach 100% branch coverage with edge-case tests`*

---

## Part 5: Quality Gate & Coverage Report

Paste the terminal output of:
```bash
uv run pytest --cov=src --cov-branch --cov-report=term-missing
```

```text
============================= test session starts ==============================
platform darwin -- Python 3.12.12, pytest-9.2.0, pluggy-1.7.0 -- .venv/bin/python
cachedir: .pytest_cache
rootdir: campuspay-starter
configfile: pyproject.toml
testpaths: tests
plugins: cov-7.1.0
collected 27 items

tests/test_repository.py::test_add_and_get_wallet PASSED                 [  3%]
tests/test_repository.py::test_add_duplicate_wallet_raises PASSED        [  7%]
tests/test_repository.py::test_get_nonexistent_wallet_raises PASSED      [ 11%]
tests/test_repository.py::test_transfer_success PASSED                   [ 14%]
tests/test_repository.py::test_transfer_insufficient_funds_leaves_balances_untouched PASSED [ 18%]
tests/test_repository.py::test_transfer_negative_amount_raises PASSED    [ 22%]
tests/test_repository.py::test_transfer_to_self_raises PASSED            [ 25%]
tests/test_repository.py::test_transfer_unknown_account_raises PASSED    [ 29%]
tests/test_service.py::test_notification_missing_api_key_raises PASSED   [ 33%]
tests/test_service.py::test_notification_success_mocked PASSED           [ 37%]
tests/test_service.py::test_notification_network_failure_handled PASSED  [ 40%]
tests/test_service.py::test_notification_http_500_raises PASSED          [ 44%]
tests/test_service.py::test_pay_with_discount_success PASSED             [ 48%]
tests/test_service.py::test_pay_with_discount_insufficient_funds_raises PASSED [ 51%]
tests/test_service.py::test_notification_empty_api_key_raises PASSED     [ 55%]
tests/test_service.py::test_pay_with_discount_standard_profile_no_discount PASSED [ 59%]
tests/test_service.py::test_pay_with_discount_unknown_account_raises PASSED [ 62%]
tests/test_wallet.py::test_wallet_creation_valid PASSED                  [ 66%]
tests/test_wallet.py::test_wallet_creation_negative_balance_raises PASSED [ 70%]
tests/test_wallet.py::test_wallet_creation_invalid_profile_raises PASSED [ 74%]
tests/test_wallet.py::test_calculate_discount_valid[1000-boursier-200] PASSED [ 77%]
tests/test_wallet.py::test_calculate_discount_valid[1555-boursier-311] PASSED [ 81%]
tests/test_wallet.py::test_calculate_discount_valid[1000-standard-0] PASSED [ 85%]
tests/test_wallet.py::test_calculate_discount_valid[0-boursier-0] PASSED [ 88%]
tests/test_wallet.py::test_calculate_discount_valid[0-standard-0] PASSED [ 92%]
tests/test_wallet.py::test_calculate_discount_negative_amount_raises PASSED [ 96%]
tests/test_wallet.py::test_calculate_discount_invalid_profile_raises PASSED [100%]

================================ tests coverage ================================
______________ coverage: platform darwin, python 3.12.12-final-0 _______________

Name                          Stmts   Miss Branch BrPart  Cover   Missing
-------------------------------------------------------------------------
src/campuspay/__init__.py         5      0      0      0   100%
src/campuspay/exceptions.py      16      0      0      0   100%
src/campuspay/repository.py      29      0     10      0   100%
src/campuspay/service.py         30      0      6      0   100%
src/campuspay/wallet.py          21      0     10      0   100%
-------------------------------------------------------------------------
TOTAL                           101      0     26      0   100%
Required test coverage of 85.0% reached. Total coverage: 100.00%
============================== 27 passed in 0.04s ==============================
```

- **Final Branch Coverage Percentage:** `100.00 %`
