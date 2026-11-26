import numpy as np

from evaluation.dwellings import mae_rows


def test_twelve_month_mae_sums_signed_errors_before_taking_absolute_value():
    errors = np.zeros((2, 3, 12))
    errors[:, 0, :2] = [2, -2]
    errors[:, 1, :2] = [-1, -3]
    errors[:, 2, :] = 100

    result = mae_rows(errors, np.array([True, True, False]))

    np.testing.assert_array_equal(result, [1.5, 2.5, *([0] * 10), 2])
