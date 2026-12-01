"""
Scoring Weight Contract.

This module is the single owner of the scoring weight defaults and of the
rule that decides whether a set of weights is acceptable. The engine, the
API models and the browser form all read the same numbers from here, so a
change to the contract only has to be made once.
"""

from collections.abc import Mapping

#: The four weighted factors of the composite score, in canonical order.
SCORING_WEIGHT_NAMES: tuple[str, ...] = ("trend", "momentum", "volume", "pattern")

#: The default weight of each factor. The values sum to 1.0.
DEFAULT_SCORING_WEIGHTS: dict[str, float] = {
    "trend": 0.40,
    "momentum": 0.20,
    "volume": 0.15,
    "pattern": 0.25,
}

#: How far the sum of the weights may deviate from 1.0 and still be accepted.
SCORING_WEIGHT_SUM_TOLERANCE = 0.05

#: Absorbs the rounding error of a sum that sits exactly on the tolerance.
SCORING_WEIGHT_SUM_EPSILON = 1e-9


def scoring_weight_sum(weights: Mapping[str, float]) -> float:
    """Return the sum of the given weights."""

    return sum(weights.values())


def validate_scoring_weight_sum(weights: Mapping[str, float]) -> bool:
    """Report whether the weights sum to 1.0 within the allowed tolerance."""

    deviation = abs(scoring_weight_sum(weights) - 1.0)
    return deviation <= SCORING_WEIGHT_SUM_TOLERANCE + SCORING_WEIGHT_SUM_EPSILON


def scoring_weight_sum_error(weights: Mapping[str, float]) -> str | None:
    """Return the message describing an unacceptable weight sum, or None."""

    total = scoring_weight_sum(weights)
    if validate_scoring_weight_sum(weights):
        return None
    return f"Scoring weights sum to {total:.2f}, expected ~1.0"
