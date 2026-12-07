"""Tests for deploy/budget_guard/main.py: the decision to stop the VM, and that repeating it is harmless."""

import base64
import importlib.util
import json
import os
from types import SimpleNamespace

import pytest

_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "deploy", "budget_guard", "main.py")
_spec = importlib.util.spec_from_file_location("budget_guard_main", _PATH)
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)


def event(cost, budget):
    return {"data": base64.b64encode(json.dumps({"costAmount": cost, "budgetAmount": budget}).encode())}


class FakeCompute:
    def __init__(self, status):
        self.status = status
        self.stopped = 0

    def get(self, **_kw):
        return SimpleNamespace(status=self.status)

    def stop(self, **_kw):
        self.stopped += 1
        self.status = "STOPPING"


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT", "p")
    monkeypatch.setenv("GCP_ZONE", "z")
    monkeypatch.setenv("GCP_INSTANCE", "condor-bot")


def test_under_threshold_does_nothing():
    client = FakeCompute("RUNNING")
    assert guard.stop_vm(event(8.0, 10.0), None, client) == "under threshold: nothing to do"
    assert client.stopped == 0


def test_over_threshold_stops_once_then_is_idempotent():
    client = FakeCompute("RUNNING")
    assert guard.stop_vm(event(9.5, 10.0), None, client) == "stopping condor-bot"
    assert "nothing to do" in guard.stop_vm(event(9.9, 10.0), None, client)
    assert client.stopped == 1


@pytest.mark.parametrize("bad", [{}, {"data": "not base64!"}, {"data": base64.b64encode(b"[]")}])
def test_bad_notifications_never_stop(bad):
    client = FakeCompute("RUNNING")
    guard.stop_vm(bad, None, client)
    assert client.stopped == 0


def test_zero_budget_never_stops():
    assert guard.should_stop({"costAmount": 5, "budgetAmount": 0}) is False


def test_missing_configuration_is_an_error(monkeypatch):
    monkeypatch.delenv("GCP_INSTANCE")
    with pytest.raises(RuntimeError, match="GCP_INSTANCE"):
        guard.stop_vm(event(10, 10), None, FakeCompute("RUNNING"))
