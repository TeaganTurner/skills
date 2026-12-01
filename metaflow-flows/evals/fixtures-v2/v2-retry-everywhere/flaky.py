"""Fake flaky service: each named call fails on its first attempt, then succeeds."""
import os


def call(name):
    marker = os.path.join(os.getcwd(), ".attempted_" + name)
    if not os.path.exists(marker):
        open(marker, "w").close()
        raise ConnectionError(f"{name}: transient failure, try again")
    return name.upper()
