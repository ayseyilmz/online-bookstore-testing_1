"""Inventory and order-lifecycle tests derived from equivalence partitions,
boundary values and the order state-transition table (see report, Phase A).

Requirement IDs (from the project brief, section 4 "Inventory and order lifecycle"):
  O1  New order needs unique ID, existing SKU, positive quantity, positive unit
      price and sufficient stock; ordering exactly the available stock is allowed.
  O2  Invalid orders raise ValueError and do not change inventory or orders.
  O3  Successful order: stock decreases by quantity, calculated total stored,
      status PLACED.
  O4  Only PLACED orders can be shipped; shipping -> SHIPPED, stock unchanged.
  O5  Only PLACED orders can be cancelled; cancel -> CANCELLED, stock restored
      exactly once.
  O6  SHIPPED and CANCELLED are terminal; invalid transitions raise ValueError
      and change neither state nor inventory.
  O7  Shipping/cancelling an unknown order ID raises KeyError.
"""
import copy

import pytest

from bookstore.orders import Bookstore
from bookstore.pricing import order_total


@pytest.fixture
def shop():
    """A fresh, independent store for every test (no shared state)."""
    return Bookstore({'A': 5, 'B': 1, 'Z': 0})


def snapshot(store):
    return copy.deepcopy(store.stock), copy.deepcopy(store.orders)


# ------------------------------------------------------------ O1 / O3 valid
@pytest.mark.parametrize("quantity, expected_stock", [
    (1, 4),   # lower boundary of valid quantity
    (2, 3),   # representative value
    (4, 1),   # stock - 1
    (5, 0),   # exactly the available stock (requirement: permitted)
], ids=["Q-1", "Q-2", "Q-stock-1", "Q-equal-stock"])
def test_valid_quantity_partition_reduces_stock(shop, quantity, expected_stock):
    """Req O1/O3: valid quantities 1..stock succeed and decrease stock."""
    shop.place('O1', 'A', quantity, 100)
    assert shop.stock['A'] == expected_stock
    assert shop.orders['O1']['quantity'] == quantity


def test_order_exactly_available_stock_single_unit(shop):
    """Req O1: SKU 'B' has 1 unit; ordering 1 must succeed and leave 0."""
    shop.place('O1', 'B', 1, 100)
    assert shop.stock['B'] == 0
    assert shop.orders['O1']['status'] == 'PLACED'


def test_successful_order_stores_total_and_status(shop):
    """Req O3: stores calculated total (via pricing rules) and PLACED status."""
    total = shop.place('O1', 'A', 2, 6000, premium=True)   # 12,000 -> 15% + 500
    assert total == 10700
    assert total == order_total(12000, True, False, False)
    assert shop.orders['O1'] == {'sku': 'A', 'quantity': 2,
                                 'total': 10700, 'status': 'PLACED'}


@pytest.mark.parametrize("premium, coupon, express, expected", [
    (False, False, False, 3000 + 1000),
    (False, True,  False, 3000 - 150 + 1000),
    (False, False, True,  3000 + 1500),
    (True,  True,  True,  3000 - 300 + 500),
], ids=["plain", "coupon", "express", "premium-all-flags"])
def test_order_passes_flags_to_pricing(shop, premium, coupon, express, expected):
    """Req O3/P2-P6: flags given to place() are applied to the stored total."""
    total = shop.place('O1', 'A', 3, 1000, premium=premium,
                       coupon=coupon, express=express)
    assert total == expected
    assert shop.orders['O1']['total'] == expected


def test_minimum_unit_price_is_accepted(shop):
    """Req O1: unit price 1 is the lower boundary of the valid partition."""
    assert shop.place('O1', 'A', 1, 1) == 1 + 1000


def test_multiple_orders_accumulate(shop):
    """Req O3: each order reduces stock independently."""
    shop.place('O1', 'A', 2, 100)
    shop.place('O2', 'A', 3, 100)
    assert shop.stock['A'] == 0
    assert set(shop.orders) == {'O1', 'O2'}


# ------------------------------------------------------- O1 / O2 invalid
@pytest.mark.parametrize("sku, quantity, unit_price", [
    ('X', 1, 100),    # unknown SKU
    ('A', 0, 100),    # quantity boundary 0
    ('A', -1, 100),   # negative quantity
    ('A', 1, 0),      # unit price boundary 0
    ('A', 1, -1),     # negative unit price
    ('A', 6, 100),    # stock + 1 (insufficient)
    ('A', 100, 100),  # far above stock
    ('Z', 1, 100),    # SKU with zero stock
], ids=["unknown-sku", "qty-0", "qty-neg", "price-0", "price-neg",
        "qty-stock+1", "qty-far-above", "zero-stock"])
def test_invalid_order_raises_and_changes_nothing(shop, sku, quantity, unit_price):
    """Req O1/O2: invalid input -> ValueError, inventory and orders unchanged."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', sku, quantity, unit_price)
    assert snapshot(shop) == before


def test_duplicate_order_id_rejected_and_nothing_changes(shop):
    """Req O1/O2: a duplicate ID is rejected; first order and stock untouched."""
    shop.place('O1', 'A', 1, 100)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 1, 999)
    assert snapshot(shop) == before


def test_ordering_after_stock_exhausted_fails(shop):
    """Req O1/O2: after buying all stock, a further unit is insufficient."""
    shop.place('O1', 'A', 5, 100)
    with pytest.raises(ValueError):
        shop.place('O2', 'A', 1, 100)
    assert shop.stock['A'] == 0
    assert 'O2' not in shop.orders


# ------------------------------------------------- O4-O7 state transitions
@pytest.fixture
def placed(shop):
    shop.place('O1', 'A', 2, 100)      # stock A: 5 -> 3
    return shop


def test_ship_placed_order(placed):
    """Req O4 / ST-1: PLACED --ship--> SHIPPED, stock unchanged."""
    placed.ship('O1')
    assert placed.orders['O1']['status'] == 'SHIPPED'
    assert placed.stock['A'] == 3


def test_cancel_placed_order_restores_stock(placed):
    """Req O5 / ST-2: PLACED --cancel--> CANCELLED, stock restored."""
    placed.cancel('O1')
    assert placed.orders['O1']['status'] == 'CANCELLED'
    assert placed.stock['A'] == 5


def test_cancel_restores_only_that_orders_quantity(placed):
    """Req O5: cancelling one order does not touch another order's reservation."""
    placed.place('O2', 'A', 3, 100)    # stock A: 3 -> 0
    placed.cancel('O1')
    assert placed.stock['A'] == 2
    assert placed.orders['O2']['status'] == 'PLACED'


@pytest.mark.parametrize("first, second", [
    ('ship', 'ship'),       # ST-3 SHIPPED --ship-->   invalid
    ('ship', 'cancel'),     # ST-4 SHIPPED --cancel--> invalid
    ('cancel', 'ship'),     # ST-5 CANCELLED --ship--> invalid
    ('cancel', 'cancel'),   # ST-6 CANCELLED --cancel--> invalid
], ids=["ST-3", "ST-4", "ST-5", "ST-6"])
def test_terminal_states_reject_transitions(placed, first, second):
    """Req O6: invalid transitions raise ValueError, no state/stock change."""
    getattr(placed, first)('O1')
    before = snapshot(placed)
    with pytest.raises(ValueError):
        getattr(placed, second)('O1')
    assert snapshot(placed) == before


def test_stock_restored_exactly_once_after_repeated_cancel(placed):
    """Req O5/O6: a second cancel fails and does not restore stock twice."""
    placed.cancel('O1')
    with pytest.raises(ValueError):
        placed.cancel('O1')
    assert placed.stock['A'] == 5


@pytest.mark.parametrize("action", ['ship', 'cancel'])
def test_unknown_order_id_raises_key_error(placed, action):
    """Req O7 / ST-7, ST-8: unknown order ID -> KeyError, nothing changes."""
    before = snapshot(placed)
    with pytest.raises(KeyError):
        getattr(placed, action)('NOPE')
    assert snapshot(placed) == before