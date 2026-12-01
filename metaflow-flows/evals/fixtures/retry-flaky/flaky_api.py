"""Fake external APIs for the retry-flaky eval.

fetch_prices() fails on its first call in a given directory and succeeds afterwards
(state lives in .flaky_state). charge_customer() appends to .charges so a double
charge is detectable.
"""
import os

_STATE = os.path.join(os.getcwd(), ".flaky_state")
_CHARGES = os.path.join(os.getcwd(), ".charges")


def fetch_prices():
    if not os.path.exists(_STATE):
        open(_STATE, "w").close()
        raise ConnectionError("upstream timed out")
    return [10, 20, 30]


def charge_customer(total):
    with open(_CHARGES, "a") as f:
        f.write(f"{total}\n")
    return {"charged": total, "status": "ok"}
