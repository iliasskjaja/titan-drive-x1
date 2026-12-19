"""Strict JSON conversion for metrics that may be undefined or infinite."""
from __future__ import annotations

import math
from typing import Any

import numpy as np


def json_safe(value: Any) -> Any:
    """Convert NumPy scalars and non-finite floats to strict JSON values.

    Undefined rise/overshoot values and an unachieved settling time become
    null in JSON. The original numeric CSV trajectory remains unchanged.
    """
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value
