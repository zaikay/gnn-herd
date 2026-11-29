"""Targeted check for signed gain bounds and the half-test horizon boundary."""
import numpy as np

from evaluation.test_exploratory_main_dm import comparison


def test_gain_interval_reverses_bounds_and_keeps_half_test_point_estimates():
    reference = np.full(12, 10.)
    candidate = reference + np.linspace(-2., -.5, 12)
    defined = comparison(candidate, reference, 1, .95)
    assert defined['gain_percent'] > 0
    assert 0 <= defined['p_two_sided'] <= 1
    np.testing.assert_allclose([defined['gain_lower95_percent'], defined['gain_upper95_percent']],
                               [-10 * defined['upper95'], -10 * defined['lower95']])
    boundary = comparison(candidate, reference, 12, .95)
    assert boundary['gain_percent'] == defined['gain_percent']
    assert boundary['mean_MAE_difference'] == defined['mean_MAE_difference']
    assert all(np.isnan(boundary[key]) for key in ('p_two_sided', 'lower95', 'upper95',
                                                  'gain_lower95_percent', 'gain_upper95_percent'))
