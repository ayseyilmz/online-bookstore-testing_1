"""FLAKY DEMONSTRATION (intentionally unstable - NOT part of the final suite).

All tests share one module-level Bookstore object. test_place_reduces_stock
and test_ship_does_not_change_stock mutate it, so test_initial_stock_is_five
only passes when it runs FIRST. The outcome depends on execution order,
not on the code under test.
"""
from bookstore.orders import Bookstore

SHOP = Bookstore({'A': 5})          # shared mutable state  <-- root cause


def test_place_reduces_stock():
    SHOP.place('F1', 'A', 2, 100)
    assert SHOP.stock['A'] == 3


def test_initial_stock_is_five():
    assert SHOP.stock['A'] == 5


def test_ship_does_not_change_stock():
    if 'F2' not in SHOP.orders:
        SHOP.place('F2', 'A', 1, 100)
    before = SHOP.stock['A']
    SHOP.ship('F2')
    assert SHOP.stock['A'] == before