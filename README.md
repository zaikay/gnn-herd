# BE-GNN

Forecasts of monthly certificate-backed rooftop PV installations across Australian Postal Areas.

## Reproducing the experiments

Run commands from the repository root, using PowerShell and Python from the project environment. Fetch the protocol tags through `protocol-v7-test`. [The v7 protocol](reports/protocol/protocol_v7_final_test.md) records the frozen choices, and [the inventory](reports/protocol/protocol_v7_inventory.json) records Python 3.13.1, the exact package versions and the original Windows/CUDA host. The GPU fitting commands require that host. Numerical evaluation and post-test verification use saved forecasts. The development and exploratory commands below default to numerical outputs. To enable optional rendering with a local copy of the figure tools, set `$env:BE_GNN_RENDER = '1'`.

### 1. Environment and public inputs

```powershell
.\scripts\setup.ps1
.\scripts\install_baselines.ps1
.\scripts\install_gnn.ps1
. .\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = 'src'
```

Use the archived CER release **as at 30 September 2026**. Place the source page and the two SGU Solar files under `data/raw/` with the names in [configs/sources.yaml](configs/sources.yaml). The required SHA-256 values are:

| CER file | SHA-256 |
|---|---|
| `cer_page.html` | `889e8830c16a5ebabfb0c5c4a5661f552103281cc28f3f553025159554275ee7` |
| `sgu_solar_early.csv` | `85046bebc4a8c19238f0e406a2fc20862e1a0922fc36814c189b5670b5e51dd2` |
| `sgu_solar_recent.csv` | `18474fe10be68f5185a009ff7e7523553662c49d5dfcc65621fe15101aadf3f4` |

`python -m download.fetch cer --researcher-download` follows the live CER page and records the downloaded hashes. Use that command only when the published files are the archived release, and compare its results with the **committed** manifest using `git show HEAD:configs/sources.yaml`. A hash mismatch requires obtaining the original snapshot before running the frozen workflow.

Download the ASGS Edition 3 boundary archive with `python -m download.fetch abs`. For the dwelling analysis, manually download the ABS 2021 Census national Postal Areas General Community Profile DataPack linked in [configs/sources.yaml](configs/sources.yaml). Save it as `data/raw/2021_GCP_POA_for_AUS_short-header.zip` and verify its SHA-256 against that manifest. The dwelling script opens table G36 in the archive directly.

### 2. Data and graph

```powershell
python -m audit.profile
python -m geography.graph
python -m audit.finalize
python -m features.panel
python -m geography.states
python -m geography.conditions
python -m evaluation.national_monthly
```

`audit.finalize` checks the input and join audit, including the reporting-lag CSV. The graph and panel are rebuilt from the exact source snapshot. v7 checks the panel and shuffled graph archives against the tagged inventory.

### 3. Validation and GNN development

The orders below follow the development history in the paper. Finish all fits for each command or condition before scoring it. Commands beginning with `models.` can fit models.

```powershell
python -m models.baselines --threads 8
python -m evaluation.amendment
python -m models.gnn_pilot
python -m evaluation.epoch_selection
foreach ($condition in 'real','within_state_shuffled','no_graph','real_without_installed_base') {
    python -m models.gnn_validation --condition $condition
}
python -m evaluation.gate_c evaluate
python -m models.screen_cpu --all
python -m models.architecture_screen --run
python -m evaluation.screen_report
foreach ($condition in 'real','shuffled','no_graph','without_base') {
    python -m models.b_validation --condition $condition
}
python -m evaluation.b_gate_c
python -m evaluation.expanding_weights
python -m models.b2_screen --run
python -m models.b2_screen --run --extend-if-needed
python -m evaluation.b2_screen_report
python -m models.b2_graph_screen --run
python -m evaluation.b2_graph_screen_report
foreach ($condition in 'real','shuffled','no_graph','without_base') {
    python -m models.b2_validation --condition $condition
}
python -m evaluation.b2_gate_c
python -m evaluation.b2_ensemble_combination
```

The [development protocols](reports/protocol) specify the gates, run prerequisites and retained artifacts. The test hybrid uses the frozen six-decimal weights in `configs/protocol_v7_test.json`. It does not estimate weights on test data.

### 4. Frozen test and post-test analyses

For a fresh run on the approved host, use the CPU/GPU fit commands in order, followed by evaluation. The numerical entry point calls the tagged fitting and scoring code and checks tagged numerical inputs without importing the private renderer.

```powershell
python -m evaluation.reproduce_final --fit boosting
foreach ($condition in 'real','shuffled','no_graph','without_base') {
    python -m evaluation.reproduce_final --fit $condition
}
python -m evaluation.reproduce_final --evaluate
```

If the original completed fits and evaluation CSVs are available, skip the fits and use `python -m evaluation.reproduce_final --verify`. This reruns scoring and the frozen tests on CPU, checks the forecast archives and compares the 13 numerical tables with the saved tables. It does not rewrite the locked evaluation. The original figure-inclusive v7 entry points and tag are retained for historical reproduction.

Use a fresh reproduction workspace for updates to exploratory reports and output CSVs. Keep the reviewed original final and exploratory reports in that workspace. The post-test commands use their existing review records.

```powershell
python -m evaluation.test_exploratory
python -m evaluation.test_exploratory_halves
python -m evaluation.test_exploratory_hybrids
python -m evaluation.test_exploratory_offsets
python -m evaluation.test_exploratory_neighbour_swap
python -m evaluation.test_exploratory_relative
python -m evaluation.test_exploratory_graph_maturity
python -m evaluation.test_exploratory_main_dm
python -m evaluation.squared_error_tests --report data/reproduction/squared_error_tests.md
python -m evaluation.dwellings --output-root data/reproduction/dwellings
python -m evaluation.area_size_percentiles
python -m evaluation.paper_tables
```

The absolute- and squared-error tests write `exploratory_t10_main_dm.csv` and `exploratory_t16_squared_error_dm.csv` under `data/explore/t03/test_exploratory/`. The other post-test tables cover the halves, signed errors, robustness, graph controls, and frozen-hybrid sensitivities. The percentiles command writes `reports/figures/paper/area_size_percentiles.csv` and accepts `--output` for verification alongside an existing copy. The paper tables command assembles appendix scores, comparison counts, seed gains, cumulative counts, and group sizes under `data/reproduction/paper_tables/`. Numerical outputs stay local.
