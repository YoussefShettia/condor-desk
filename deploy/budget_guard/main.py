"""Cloud Function that stops the VM if the billing budget is exceeded.

SCAFFOLD: signature and contract only. This is deployment plumbing for the bot's host, not part of Condor Desk.

Contract: a Pub/Sub-triggered function that receives a budget notification, compares ``costAmount`` against the
budget amount, and — past a threshold — stops the instance so a runaway loop cannot keep billing.
"""

from __future__ import annotations

PROJECT = "TODO-project-id"
ZONE = "TODO-zone"
INSTANCE = "TODO-instance-name"
THRESHOLD = 0.9


def stop_vm(event, context):
    """Entry point. Parse the budget notification and stop the VM when the threshold is crossed.

    TODO: implement, and make it idempotent: a second notification must be harmless.
    """
    raise NotImplementedError
