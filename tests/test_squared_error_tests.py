import numpy as np

from evaluation.squared_error_tests import comparison


def test_gain_transforms_point_and_both_bounds():
    reference = np.full(24, 100.)
    candidate = np.r_[np.full(12, 60.), np.full(12, 68.)]
    result = comparison(candidate, reference, 6, .95)
    assert np.isclose(result['gain_percent'], 20)
    assert result['gain_lower95_percent'] < 20 < result['gain_upper95_percent']
    assert result['p_below_0_05']
    assert result['dm_statistic'] > 0


def test_half_test_at_horizon_twelve_retains_effect_with_undefined_inference():
    reference = np.full(12, 100.)
    candidate = np.full(12, 64.)
    result = comparison(candidate, reference, 12, .95)
    assert np.isclose(result['gain_percent'], 20)
    assert np.isnan(result['p_two_sided'])
    assert np.isnan(result['gain_lower95_percent'])
