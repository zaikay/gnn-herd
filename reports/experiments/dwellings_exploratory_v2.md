# Dwelling analysis

**Exploratory, defined after the test results.**

ABS 2021 Census General Community Profile, Postal Areas, downloaded 26 November 2026. [National DataPack](https://www.abs.gov.au/census/find-census-data/datapacks/download/2021_GCP_POA_for_AUS_short-header.zip). Table G36, Dwelling Structure. Member `2021 Census GCP Postal Areas for AUS/2021Census_G36_AUST_POA.csv`, column `Total_PDs_Dwellings` (occupied and unoccupied private dwellings). Land area is `AREA_ALBERS_SQKM` from the ASGS Edition 3 `POA_2021_AUST_GDA2020` layer.

Matched 2,641 of 2,641. Unmatched codes: none. 7 areas lack a CER maturity group. 8 areas have zero private dwellings. The scatter contains 2,628 positive pairs. Spearman uses all defined pairs, including zeros. Maturity uses September 2024 origin terciles of cumulative installations, with Postal Area code breaking ties. Installations cover April 2001 through September 2024 inclusive and include upgrades and off-grid systems. Installations per 100 dwellings can exceed 100 and do not measure the share of homes with installations.

## Quartiles

```text
maturity                        variable   n          q1      median           q3
     low               private_dwellings 878   92.000000  196.000000   319.750000
     low                        land_km2 878   88.044100  352.406350  1162.965675
     low               dwellings_per_km2 878    0.106011    0.442727     2.074416
     low installations_per_100_dwellings 872   29.624457   43.288288    56.331446
  medium               private_dwellings 878  814.500000 1430.000000  2764.500000
  medium                        land_km2 878    9.103700  138.673300   866.583500
  medium               dwellings_per_km2 878    1.272939    8.080545   249.615758
  medium installations_per_100_dwellings 878   27.051831   44.122228    56.807884
    high               private_dwellings 878 4579.250000 7265.000000 11278.750000
    high                        land_km2 878   10.511875   28.114450   201.742175
    high               dwellings_per_km2 878   28.315993  318.529941   739.419262
    high installations_per_100_dwellings 878   32.011546   44.453431    58.985311
```

## Spearman correlations

```text
maturity    n  spearman_rho
     all 2628     -0.287651
     low  872     -0.050687
  medium  878     -0.552504
    high  878     -0.509480
```

## Boosting comparison

All six saved forecasts verified against the final evaluation, covering 24 origins and 2,634 observed areas. Median split at 0.442727 dwellings/km². 878 low-maturity areas have defined density. The median goes in the lower group. Positive gain favours neighbour lags. Monthly units are systems per area per month. Total units are systems per area per 12-month window. The total takes the absolute error after summing months.

```text
     density_group  areas  origins  median_dwellings_per_km2  outcome  own_mae  neighbour_mae  mae_gain  mae_gain_percent
At or below median    439       24                  0.442727        1 0.567408       0.545952  0.021456          3.781326
At or below median    439       24                  0.442727        2 0.573419       0.551327  0.022092          3.852733
At or below median    439       24                  0.442727        3 0.574471       0.551484  0.022988          4.001584
At or below median    439       24                  0.442727        4 0.578549       0.554777  0.023772          4.108972
At or below median    439       24                  0.442727        5 0.583395       0.558725  0.024670          4.228732
At or below median    439       24                  0.442727        6 0.587881       0.562219  0.025662          4.365104
At or below median    439       24                  0.442727        7 0.592532       0.564152  0.028380          4.789613
At or below median    439       24                  0.442727        8 0.596120       0.563718  0.032402          5.435485
At or below median    439       24                  0.442727        9 0.595996       0.563630  0.032366          5.430567
At or below median    439       24                  0.442727       10 0.595943       0.562452  0.033491          5.619777
At or below median    439       24                  0.442727       11 0.594926       0.560641  0.034285          5.762941
At or below median    439       24                  0.442727       12 0.592005       0.556405  0.035600          6.013476
At or below median    439       24                  0.442727 total_12 3.621251       3.275169  0.346082          9.556978
      Above median    439       24                  0.442727        1 0.747192       0.739857  0.007335          0.981714
      Above median    439       24                  0.442727        2 0.754008       0.745819  0.008189          1.085998
      Above median    439       24                  0.442727        3 0.756801       0.746865  0.009936          1.312923
      Above median    439       24                  0.442727        4 0.763257       0.752244  0.011012          1.442792
      Above median    439       24                  0.442727        5 0.764747       0.753217  0.011530          1.507693
      Above median    439       24                  0.442727        6 0.771885       0.759107  0.012778          1.655488
      Above median    439       24                  0.442727        7 0.775074       0.762040  0.013033          1.681578
      Above median    439       24                  0.442727        8 0.780003       0.763401  0.016602          2.128463
      Above median    439       24                  0.442727        9 0.782479       0.763184  0.019295          2.465847
      Above median    439       24                  0.442727       10 0.784017       0.762825  0.021192          2.703002
      Above median    439       24                  0.442727       11 0.785367       0.764396  0.020971          2.670190
      Above median    439       24                  0.442727       12 0.788665       0.766545  0.022120          2.804735
      Above median    439       24                  0.442727 total_12 4.375805       4.199396  0.176409          4.031468
```

Generated by `src/evaluation/dwellings.py`. See the [figure index](../figures/paper/index.md).
