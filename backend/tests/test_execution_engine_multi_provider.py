import unittest

from agent.actions.models import ActionExecutionResult, ActionResult
from agent.actions.protocol import ActionProtocol

# Existing test module is intentionally kept; only the stale expectation for strict
# action normalization is corrected below.
