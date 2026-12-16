"""Pricing tests derived from equivalence partitions, boundary values and
decision tables (see report, Phase A).

Requirement IDs (from the project brief, section 4 "Pricing"):
  P1  Negative subtotal -> ValueError; zero is valid.
  P2  Premium: 15% if subtotal >= 10,000 cents, otherwise 10%.
  P3  Non-premium: 5% with coupon, otherwise 0%; premium and coupon do not stack.
  P4  Shipping is free for subtotal >= 15,000 cents.
  P5  Below 15,000: premium 500; non-premium express 1,500; other 1,000.
  P6  Total = subtotal - discount + shipping; discount rounded down;
      shipping eligibility uses the original subtotal.
"""
import pytest

from bookstore.pricing import discount_rate, shipping_fee, order_total


# ---------------------------------------------------------------- P1
@pytest.mark.parametrize("func, args", [
    (discount_rate, (-1, False, False)),        # TC-P1-01 just below 0
    (discount_rate, (-1, True, True)),          # TC-P1-02 flags irrelevant
    (discount_rate, (-10000, True, False)),     # TC-P1-03 far below 0
    (shipping_fee, (-1, False, False)),         # TC-P1-04
    (shipping_fee, (-1, True, True)),           # TC-P1-05
    (order_total, (-1, False, False, False)),   # TC-P1-06
    (order_total, (-1, True, True, True)),      # TC-P1-07
], ids=["P1-01", "P1-02", "P1-03", "P1-04", "P1-05", "P1-06", "P1-07"])
def test_negative_subtotal_raises_value_error(func, args):
    """Req P1: negative subtotals are rejected by every pricing function."""
    with pytest.raises(ValueError):
        func(*args)


def test_zero_subtotal_is_valid():
    """Req P1/P5/P6: zero subtotal is valid; total is only the shipping fee."""
    assert discount_rate(0, False, False) == 0
    assert discount_rate(0, True, False) == 10
    assert shipping_fee(0, False, False) == 1000
    assert shipping_fee(0, True, False) == 500
    assert order_total(0, False, False, False) == 1000


# ---------------------------------------------------- P2, P3 (discount table)
# Complete decision table: C1 subtotal>=10000, C2 premium, C3 coupon (8 rules)
@pytest.mark.parametrize("subtotal, premium, coupon, expected", [
    (10000, True,  True,  15),   # D1  T T T
    (10000, True,  False, 15),   # D2  T T F
    (10000, False, True,  5),    # D3  T F T
    (10000, False, False, 0),    # D4  T F F
    (9999,  True,  True,  10),   # D5  F T T
    (9999,  True,  False, 10),   # D6  F T F
    (9999,  False, True,  5),    # D7  F F T
    (9999,  False, False, 0),    # D8  F F F
], ids=[f"D{i}" for i in range(1, 9)])
def test_discount_decision_table(subtotal, premium, coupon, expected):
    """Req P2/P3: every rule of the complete discount decision table."""
    assert discount_rate(subtotal, premium, coupon) == expected


@pytest.mark.parametrize("subtotal, expected", [
    (9999, 10),    # just below threshold
    (10000, 15),   # on threshold (requirement: "at least")
    (10001, 15),   # just above threshold
    (0, 10),       # lower boundary of valid partition
    (50000, 15),   # representative of high partition
], ids=["BV-9999", "BV-10000", "BV-10001", "BV-0", "EP-50000"])
def test_premium_discount_threshold_boundaries(subtotal, expected):
    """Req P2: BVA around the 10,000-cent premium threshold."""
    assert discount_rate(subtotal, True, False) == expected


@pytest.mark.parametrize("subtotal", [0, 9999, 10000, 15000, 50000])
def test_coupon_discount_independent_of_subtotal(subtotal):
    """Req P3: non-premium coupon is 5% for every valid subtotal partition."""
    assert discount_rate(subtotal, False, True) == 5
    assert discount_rate(subtotal, False, False) == 0


def test_premium_and_coupon_do_not_stack():
    """Req P3: premium + coupon gives only the premium rate (15/10, not 20/15)."""
    assert discount_rate(20000, True, True) == 15
    assert discount_rate(5000, True, True) == 10


# ---------------------------------------------------- P4, P5 (shipping table)
# Complete decision table: C1 subtotal>=15000, C2 premium, C3 express (8 rules)
@pytest.mark.parametrize("subtotal, premium, express, expected", [
    (15000, True,  True,  0),     # S1  T T T
    (15000, True,  False, 0),     # S2  T T F
    (15000, False, True,  0),     # S3  T F T
    (15000, False, False, 0),     # S4  T F F
    (14999, True,  True,  500),   # S5  F T T
    (14999, True,  False, 500),   # S6  F T F
    (14999, False, True,  1500),  # S7  F F T
    (14999, False, False, 1000),  # S8  F F F
], ids=[f"S{i}" for i in range(1, 9)])
def test_shipping_decision_table(subtotal, premium, express, expected):
    """Req P4/P5: every rule of the complete shipping decision table."""
    assert shipping_fee(subtotal, premium, express) == expected


@pytest.mark.parametrize("subtotal, expected", [
    (14999, 1000), (15000, 0), (15001, 0), (0, 1000),
], ids=["BV-14999", "BV-15000", "BV-15001", "BV-0"])
def test_free_shipping_threshold_boundaries(subtotal, expected):
    """Req P4: BVA around the 15,000-cent free-shipping threshold."""
    assert shipping_fee(subtotal, False, False) == expected


# ---------------------------------------------------------------- P6
@pytest.mark.parametrize("subtotal, premium, coupon, express, expected", [
    (5000,  False, False, False, 6000),    # 0% + 1000
    (5000,  False, False, True,  6500),    # 0% + 1500 express
    (5000,  False, True,  False, 5750),    # 5% = 250, + 1000
    (5000,  True,  False, False, 5000),    # 10% = 500, + 500
    (10000, True,  False, False, 9000),    # 15% = 1500, + 500
    (20000, True,  False, True,  17000),   # 15% = 3000, free shipping
    (15000, False, False, True,  15000),   # free shipping at boundary
], ids=["T1", "T2", "T3", "T4", "T5", "T6", "T7"])
def test_order_total_formula(subtotal, premium, coupon, express, expected):
    """Req P6: total = subtotal - discount + shipping."""
    assert order_total(subtotal, premium, coupon, express) == expected


@pytest.mark.parametrize("subtotal, premium, coupon, expected", [
    (999,   False, True,  999 - 49 + 1000),     # 49.95 -> 49
    (10001, True,  False, 10001 - 1500 + 500),  # 1500.15 -> 1500
    (9999,  True,  False, 9999 - 999 + 500),    # 999.9 -> 999
    (19,    False, True,  19 - 0 + 1000),       # 0.95 -> 0
], ids=["R-999", "R-10001", "R-9999", "R-19"])
def test_discount_rounded_down_to_whole_cents(subtotal, premium, coupon, expected):
    """Req P6: the discount amount is rounded down (floor), never up."""
    result = order_total(subtotal, premium, coupon, False)
    assert isinstance(result, int)
    assert result == expected


def test_shipping_uses_original_subtotal_not_discounted():
    """Req P6/P4: 16,000 premium -> discounted 13,600 (<15,000) but shipping is free."""
    assert order_total(16000, True, False, False) == 13600
    # Non-premium coupon exactly at the shipping threshold.
    assert order_total(15000, False, True, True) == 15000 - 750