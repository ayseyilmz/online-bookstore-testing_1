\# Online Bookstore testing project



Individual test engineering project - Ayse Yilmaz (220315032).

Repository: https://github.com/ayseyilmz/online-bookstore-testing\_1



The authoritative requirements are in the project brief; the implementation is

not the specification.



\## Layout



| Path | Contents |

|---|---|

| `bookstore/` | Corrected application (`pricing.py`, `orders.py`) |

| `tests/test\_starter.py` | Original starter tests (unchanged) |

| `tests/test\_pricing.py` | Pricing tests (EP, BVA, decision tables) - requirements P1-P6 |

| `tests/test\_orders.py` | Inventory and order-lifecycle tests (EP, BVA, state table) - requirements O1-O7 |

| `tools/mutation\_test.py` | Reproducible mutation experiment (28 single-change mutants) |

| `tools/flaky\_repeat.py` | Runs a flaky-demo file 10 times with seeded, shuffled test order |

| `flaky\_demo/` | Separate flaky/order-dependent demonstration (not collected by the main suite) |

| `evidence/` | Terminal outputs, coverage XML files, mutation CSV/logs, flaky-run logs |

| `.github/workflows/tests.yml` | CI workflow (unchanged) |



\## Running the final tests (Python 3.12)



Run every command from this directory (the one containing `requirements.txt`).



&#x20;   python -m venv .venv

&#x20;   .venv\\Scripts\\activate              (macOS/Linux: source .venv/bin/activate)

&#x20;   python -m pip install -r requirements.txt

&#x20;   python -m pytest -v

&#x20;   python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml



Expected: 85 tests pass; 100% statement and 100% branch coverage.



\## Reproducing the experiments



&#x20;   python tools/mutation\_test.py starter       # starter suite vs 28 mutants

&#x20;   python tools/mutation\_test.py expanded      # expanded suite vs the same mutants

&#x20;   python tools/flaky\_repeat.py flaky\_demo/flaky\_before.py 10

&#x20;   python tools/flaky\_repeat.py flaky\_demo/flaky\_after.py 10



The mutation script applies one mutant at a time, clears `\_\_pycache\_\_`, runs the

suite and always restores the original file. Results are written to

`evidence/mutation\_<suite>.csv`.



\## Git history



\- tag `baseline` - original starter code

\- tag `expanded-tests-on-original` - new tests run against the original code (10 failures)

\- one commit per defect fix (D-01, D-02, D-03)

\- CI demonstration: a temporary fault commit and its revertion.

