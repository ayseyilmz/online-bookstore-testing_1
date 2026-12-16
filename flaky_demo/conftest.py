"""Demo-only plugin: shuffle test order with a seed taken from DEMO_SEED,
imitating random-order runners (e.g. pytest-randomly) or parallel/subset runs.
This conftest is only loaded when the flaky_demo directory is collected."""
import os
import random


def pytest_collection_modifyitems(config, items):
    seed = os.environ.get("DEMO_SEED")
    if seed is not None:
        random.Random(int(seed)).shuffle(items)