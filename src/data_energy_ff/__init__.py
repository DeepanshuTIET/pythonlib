"""data-energy-ff

Utilities for crude-oil futures data analysis:

- ``read_futures_csv_shubh``      -- load a MultiIndex futures CSV saved by the pipeline
- ``calculate_dynamic_butterflies`` -- build butterfly spreads from sequential outrights
- ``split_by_roll_period``        -- split a time series into pre / during / post roll windows
- ``plot_two_cols_normalized``    -- z-score normalize and plot two columns

The public functions are re-exported here so you can use either::

    from data_energy_ff import calculate_dynamic_butterflies
    # or
    from data_energy_ff.lib import calculate_dynamic_butterflies
"""
from importlib.metadata import PackageNotFoundError, version

from .lib import (
    calculate_dynamic_butterflies,
    plot_two_cols_normalized,
    read_futures_csv_shubh,
    split_by_roll_period,
)

try:
    __version__ = version("data-energy-ff")
except PackageNotFoundError:  # pragma: no cover - package not installed
    __version__ = "0.0.0"

__all__ = [
    "read_futures_csv_shubh",
    "calculate_dynamic_butterflies",
    "split_by_roll_period",
    "plot_two_cols_normalized",
    "__version__",
]
