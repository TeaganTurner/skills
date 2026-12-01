"""Fake service for the heldout-timeout eval: query(3) hangs, the rest are instant."""
import time


def query(i):
    if i == 3:
        time.sleep(3600)
    return i * i
