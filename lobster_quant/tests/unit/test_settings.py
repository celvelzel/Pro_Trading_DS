"""
Tests for Settings configuration.
"""

import pytest

from lobster_quant.src.config.scoring import (
    DEFAULT_SCORING_WEIGHTS,
    SCORING_WEIGHT_SUM_EPSILON,
    SCORING_WEIGHT_SUM_TOLERANCE,
    scoring_weight_sum,
    scoring_weight_sum_error,
    validate_scoring_weight_sum,
)
from lobster_quant.src.config.settings import Settings, get_settings, reload_settings
from lobster_quant.src.config.validation import (
    validate_market_config,
    validate_settings,
    validate_weight_sum,
)


class TestSettings:
    def test_default_values(self):
        s = Settings(debug=False)
        assert s.app_name == "Lobster Quant"
        assert s.app_version == "2.0.0"
        assert s.debug is False
        assert s.data_years == 3
        assert s.data_cache_ttl == 3600

    def test_scoring_weights_property(self):
        s = Settings()
        weights = s.scoring_weights
        assert isinstance(weights, dict)
        assert abs(sum(weights.values()) - 1.0) < 0.01

    def test_enabled_markets_default(self):
        s = Settings(enable_us_stock=True, enable_hk_stock=True, enable_a_stock=False)
        markets = s.enabled_markets
        assert "us_stock" in markets
        assert "hk_stock" in markets
        assert "a_stock" not in markets

    def test_is_debug_property(self):
        s = Settings(debug=False)
        assert s.is_debug is False

    def test_validate_weight_sum_valid(self):
        s = Settings()
        assert s.validate_weight_sum() is True


class TestGetSettings:
    def test_returns_settings(self):
        s = get_settings()
        assert isinstance(s, Settings)

    def test_singleton(self):
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2

    def test_reload(self):
        get_settings()  # Initialize settings
        s2 = reload_settings()
        s3 = get_settings()
        assert s3 is s2


class TestValidation:
    def test_validate_weight_sum_valid(self):
        assert (
            validate_weight_sum({"trend": 0.4, "momentum": 0.2, "volume": 0.15, "pattern": 0.25})
            is True
        )

    def test_validate_weight_sum_invalid(self):
        assert (
            validate_weight_sum({"trend": 0.5, "momentum": 0.5, "volume": 0.5, "pattern": 0.5})
            is False
        )

    def test_validate_market_config_valid(self):
        warnings = validate_market_config(["us_stock", "hk_stock"])
        assert warnings == []

    def test_validate_market_config_empty(self):
        warnings = validate_market_config([])
        assert len(warnings) == 1

    def test_validate_settings_valid(self):
        s = Settings(enable_us_stock=True)
        warnings = validate_settings(s)
        assert warnings == []

    def test_validate_settings_no_markets(self):
        s = Settings(enable_us_stock=False, enable_hk_stock=False, enable_a_stock=False)
        warnings = validate_settings(s)
        assert any("No markets enabled" in w for w in warnings)


class TestScoringContract:
    """The scoring weight contract is the single owner of the rule."""

    def test_defaults_sum_to_one(self):
        assert scoring_weight_sum(DEFAULT_SCORING_WEIGHTS) == pytest.approx(1.0)

    def test_the_default_weights_are_the_documented_ones(self):
        assert DEFAULT_SCORING_WEIGHTS == {
            "trend": 0.40,
            "momentum": 0.20,
            "volume": 0.15,
            "pattern": 0.25,
        }

    def test_a_sum_exactly_on_the_tolerance_is_accepted(self):
        weights = {"trend": 0.45, "momentum": 0.20, "volume": 0.15, "pattern": 0.25}

        assert validate_scoring_weight_sum(weights) is True
        assert validate_weight_sum(weights) is True

    def test_a_sum_beyond_the_tolerance_is_rejected(self):
        weights = {"trend": 0.46, "momentum": 0.20, "volume": 0.15, "pattern": 0.25}

        assert validate_scoring_weight_sum(weights) is False
        assert validate_weight_sum(weights) is False

    def test_the_tolerance_is_inclusive_on_both_sides(self):
        low = {"trend": 0.35, "momentum": 0.20, "volume": 0.15, "pattern": 0.25}
        high = {"trend": 0.45, "momentum": 0.20, "volume": 0.15, "pattern": 0.25}

        assert validate_scoring_weight_sum(low) is True
        assert validate_scoring_weight_sum(high) is True

    def test_the_epsilon_only_absorbs_rounding_error(self):
        just_outside = {
            "trend": 0.40 + SCORING_WEIGHT_SUM_TOLERANCE + SCORING_WEIGHT_SUM_EPSILON * 10,
            "momentum": 0.20,
            "volume": 0.15,
            "pattern": 0.25,
        }

        assert validate_scoring_weight_sum(just_outside) is False

    def test_the_error_message_reports_the_sum(self):
        message = scoring_weight_sum_error(
            {"trend": 0.5, "momentum": 0.5, "volume": 0.5, "pattern": 0.5}
        )

        assert message == "Scoring weights sum to 2.00, expected ~1.0"
        assert scoring_weight_sum_error(DEFAULT_SCORING_WEIGHTS) is None

    def test_settings_and_the_module_agree(self):
        settings = Settings()

        assert settings.validate_weight_sum() is validate_scoring_weight_sum(
            settings.scoring_weights
        )
