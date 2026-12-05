"""Shared pytest setup for this app's tests."""

import pytest

from . import reflex_harness


@pytest.fixture(autouse=True)
def _fresh_reflex_session():
    """Each test starts with its own session of Reflex states."""
    reflex_harness.reset()
