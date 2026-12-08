"""Evidence that CI reports failures. Runs only when DEMO_FAILURE=1.

On GitHub: Actions > Tests > Run workflow > tick the demo box.
"""
import os

import pytest

from finance.services.budget_service import budget_status


@pytest.mark.skipif(os.environ.get("DEMO_FAILURE") != "1", reason="runs only on request")
def test_wrong_expectation_on_purpose():
    # Wrong on purpose: spending 1001 against a limit of 1000 is "exceeded".
    assert budget_status(1001, 1000)["status"] == "ok"
