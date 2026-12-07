"""Cloud Function that stops the VM if the billing budget is exceeded.

Deployment plumbing for the bot's host, not part of Condor Desk.

A Pub/Sub-triggered function receives a budget notification, compares ``costAmount`` against ``budgetAmount``, and
past ``THRESHOLD`` stops the instance so a runaway loop cannot keep billing. It is idempotent: a VM that is already
stopping or stopped is left alone, so repeated notifications are harmless.

Configuration comes from environment variables set at deploy time (nothing project-specific is committed):

    gcloud functions deploy stop_vm --runtime python312 --trigger-topic budget-alerts \\
        --set-env-vars GCP_PROJECT=my-project,GCP_ZONE=us-east1-b,GCP_INSTANCE=condor-bot

Not run against a real Google Cloud project from this repository; the decision logic is unit tested
(``tests/test_budget_guard.py``) with a fake Compute client.
"""

from __future__ import annotations

import base64
import json
import logging
import os

THRESHOLD = 0.9
STOPPED_STATES = {"STOPPING", "STOPPED", "TERMINATED", "SUSPENDING", "SUSPENDED"}

log = logging.getLogger(__name__)


def parse_notification(event: dict) -> dict:
    """Decode the budget JSON from a Pub/Sub event (``event['data']`` is base64). Bad input gives ``{}``."""
    try:
        return json.loads(base64.b64decode(event["data"]).decode("utf-8"))
    except (KeyError, TypeError, ValueError):
        return {}


def should_stop(budget: dict, threshold: float = THRESHOLD) -> bool:
    """True once spending reaches ``threshold`` of the budget. Missing or zero amounts never stop the VM."""
    try:
        cost = float(budget["costAmount"])
        limit = float(budget["budgetAmount"])
    except (KeyError, TypeError, ValueError):
        return False
    return limit > 0 and cost >= threshold * limit


def _settings() -> tuple[str, str, str]:
    missing = [k for k in ("GCP_PROJECT", "GCP_ZONE", "GCP_INSTANCE") if not os.environ.get(k)]
    if missing:
        raise RuntimeError(f"budget_guard is missing environment variables: {', '.join(missing)}")
    return os.environ["GCP_PROJECT"], os.environ["GCP_ZONE"], os.environ["GCP_INSTANCE"]


def stop_vm(event, context, client=None) -> str:
    """Entry point. Returns what it did, which also goes to the function's log."""
    budget = parse_notification(event)
    if not should_stop(budget):
        return "under threshold: nothing to do"
    project, zone, instance = _settings()
    if client is None:
        from google.cloud import compute_v1

        client = compute_v1.InstancesClient()
    status = client.get(project=project, zone=zone, instance=instance).status
    if str(status) in STOPPED_STATES:
        return f"{instance} already {status}: nothing to do"
    client.stop(project=project, zone=zone, instance=instance)
    log.warning("Budget %.0f%% used: stopping %s", 100 * float(budget["costAmount"]) / float(budget["budgetAmount"]),
                instance)
    return f"stopping {instance}"
