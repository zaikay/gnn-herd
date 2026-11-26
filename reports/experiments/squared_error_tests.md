# Squared-error Diebold–Mariano tests

**Exploratory, defined after the test results.**

RMSE is reported alongside MAE in this exploratory comparison. The roster matches Task 10. The full test has 24 origins. The two Task 10 half-periods each have 12. Per origin, losses are means over observed Postal Areas in the same origin-specific groups. The three seed forecasts were averaged before scoring. The hybrid uses frozen weights. For the 12-month total, the signed error of the summed forecast is squared.

The differential is reference minus candidate squared loss. Positive gains favour the candidate. Bartlett HAC uses lags 0 through h−1, with h equal to the monthly horizon and h=12 for the total. The Harvey–Leybourne–Newbold correction uses a Student t reference with n−1 degrees of freedom. The p values are two-sided and unadjusted. Intervals are pointwise 95%. Half-period inference is undefined for h=12 and the total because h equals the number of origins.

The RMSE gain is 100 × [1 − sqrt((reference MSE − differential) / reference MSE)]. The reference MSE is held fixed when transforming the interval. 9 upper bounds reached the feasible 100% limit.

All 1,404 gains matched the saved RMSE scores. The maximum absolute difference was 3.33067e-14 percentage points (first_half, low, gradient_boosting_neighbours versus gradient_boosting_own, 10). The all-area hybrid 12-month total gain over own-lag boosting was 8.49%. All 22 locked evaluation artifacts and 18 saved forecast archives matched before and after. No models were refitted.

## Full test, all areas

```text
  candidate                    reference  outcome  gain_percent  gain_lower95_percent  gain_upper95_percent  p_two_sided
combination        gradient_boosting_own        1       3.80546               1.25158               6.42901   0.00502095
combination gradient_boosting_neighbours        1       3.68559               1.58152               5.83668   0.00132604
    B2_real        gradient_boosting_own        1       1.64926              -2.58824               6.07775     0.434876
    B2_real gradient_boosting_neighbours        1       1.52671              -2.29044               5.49792     0.421783
combination        gradient_boosting_own        2       3.24868              0.357531               6.22893    0.0290222
combination gradient_boosting_neighbours        2       2.91576              0.507009               5.38582    0.0195343
    B2_real        gradient_boosting_own        2       -1.3494              -6.61106                4.2008     0.612387
    B2_real gradient_boosting_neighbours        2      -1.69815              -6.60438                3.4571     0.495062
combination        gradient_boosting_own        3       2.39842             -0.959421               5.87598     0.154989
combination gradient_boosting_neighbours        3       2.19627             -0.494179               4.96285     0.105613
    B2_real        gradient_boosting_own        3      -4.30628              -9.89587               1.60031     0.142117
    B2_real gradient_boosting_neighbours        3      -4.52232              -9.70111              0.926806    0.0980101
combination        gradient_boosting_own        4       3.63702               0.81913               6.53983    0.0133358
combination gradient_boosting_neighbours        4       3.06885               1.06304               5.11705   0.00415155
    B2_real        gradient_boosting_own        4      -2.64551              -8.92187               4.04049     0.412211
    B2_real gradient_boosting_neighbours        4      -3.25072               -9.1707                  3.03     0.288349
combination        gradient_boosting_own        5       4.01223              0.731157               7.40951    0.0183369
combination gradient_boosting_neighbours        5       3.39224                0.5401               6.33119    0.0214917
    B2_real        gradient_boosting_own        5      -4.36942              -12.8614               4.87763     0.327062
    B2_real gradient_boosting_neighbours        5      -5.04355              -13.5196               4.17939     0.260038
combination        gradient_boosting_own        6       3.72159              0.527072               7.02581    0.0240105
combination gradient_boosting_neighbours        6       3.45349              0.648225               6.34273     0.017697
    B2_real        gradient_boosting_own        6      -4.05804              -13.6919               6.56385     0.422542
    B2_real gradient_boosting_neighbours        6      -4.34781              -14.0159               6.31268     0.392978
combination        gradient_boosting_own        7       3.64907              -1.29553               8.86153     0.142982
combination gradient_boosting_neighbours        7       3.60071             -0.601893               7.99508    0.0905018
    B2_real        gradient_boosting_own        7      -6.34427              -19.8604               9.16115     0.384922
    B2_real gradient_boosting_neighbours        7      -6.39764              -19.5849               8.67442     0.368861
combination        gradient_boosting_own        8       3.91584              -2.42943               10.7109      0.21995
combination gradient_boosting_neighbours        8       3.62808              -1.61473               9.17301     0.169062
    B2_real        gradient_boosting_own        8      -6.56264              -23.0993               13.0647     0.467751
    B2_real gradient_boosting_neighbours        8      -6.88178              -22.6774               11.6955     0.424985
combination        gradient_boosting_own        9       4.19378              -3.06363                12.048     0.251239
combination gradient_boosting_neighbours        9       4.01659               -1.2801               9.62318     0.132763
    B2_real        gradient_boosting_own        9      -3.20182              -20.2564               17.2979     0.727182
    B2_real gradient_boosting_neighbours        9      -3.39269              -18.8573               14.8352     0.681754
combination        gradient_boosting_own       10       5.06875              -3.70225               14.7373     0.252726
combination gradient_boosting_neighbours       10       4.78778              -1.94281               12.0318     0.158626
    B2_real        gradient_boosting_own       10      -1.77972              -20.6678               21.5302     0.861206
    B2_real gradient_boosting_neighbours       10      -2.08096              -19.2483               18.6312     0.820934
combination        gradient_boosting_own       11       5.10625              -6.08868               17.8122     0.369698
combination gradient_boosting_neighbours       11       5.05087              -4.04315               15.1136     0.271944
    B2_real        gradient_boosting_own       11      -2.19921              -27.1396               31.2622     0.873635
    B2_real gradient_boosting_neighbours       11      -2.25886              -25.4087               27.9833     0.859255
combination        gradient_boosting_own       12       5.53664              -8.46601               22.0142     0.441142
combination gradient_boosting_neighbours       12       5.48728               -5.7915               18.3087     0.338574
    B2_real        gradient_boosting_own       12      -1.71156              -31.8192                42.431     0.919974
    B2_real gradient_boosting_neighbours       12       -1.7647              -29.5905               37.4028     0.909903
combination        gradient_boosting_own total_12       8.48898              -6.97588               27.1667     0.284586
combination gradient_boosting_neighbours total_12       7.99301              -4.50427               22.4795     0.208935
    B2_real        gradient_boosting_own total_12       -4.9226              -37.4759               44.1619     0.793786
    B2_real gradient_boosting_neighbours total_12      -5.49126               -35.852               38.3473     0.752926
```

## Monthly horizons with p < 0.05, by group

```text
group                                    low medium high
candidate   reference
B2_real     gradient_boosting_neighbours   0      1    0
            gradient_boosting_own          2      1    0
combination gradient_boosting_neighbours   0      9    5
            gradient_boosting_own          7      7    5
```

[Full comparison CSV](../../data/explore/t03/test_exploratory/exploratory_t16_squared_error_dm.csv). Generator `evaluation.squared_error_tests`.
