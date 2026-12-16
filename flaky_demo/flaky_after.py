"""REPAIRED version of flaky_before.py.

Repair: isolation. Each test receives a fresh Bookstore from a function-scoped
fixture, so no test can observe another test's orders or stock changes and the
result is independent of execution order.
"""
import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({'A': 5})      # new object for every test


def test_place_reduces_stock(shop):
    shop.place('F1', 'A', 2, 100)
    assert shop.stock['A'] == 3


def test_initial_stock_is_five(shop):
    assert shop.stock['A'] == 5


def test_ship_does_not_change_stock(shop):
    shop.place('F2', 'A', 1, 100)
    before = shop.stock['A']
    shop.ship('F2')
    assert shop.stock['A'] == before