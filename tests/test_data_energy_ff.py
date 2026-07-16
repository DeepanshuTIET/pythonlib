import numpy as np
import pandas as pd
import pytest

import data_energy_ff as de


# --------------------------------------------------------------------------- #
# Packaging / public API
# --------------------------------------------------------------------------- #
def test_public_api_exported():
    for name in [
        "read_futures_csv_shubh",
        "calculate_dynamic_butterflies",
        "split_by_roll_period",
        "plot_two_cols_normalized",
    ]:
        assert hasattr(de, name), f"{name} not exported"
        assert callable(getattr(de, name))


def test_version_is_string():
    assert isinstance(de.__version__, str)
    assert de.__version__


# --------------------------------------------------------------------------- #
# calculate_dynamic_butterflies
# --------------------------------------------------------------------------- #
def _outrights():
    idx = pd.date_range("2021-01-01", periods=4, freq="D")
    data = {
        ("c1", "contract"): ["A"] * 4,
        ("c1", "weighted_mid"): [10.0] * 4,
        ("c2", "contract"): ["B"] * 4,
        ("c2", "weighted_mid"): [11.0] * 4,
        ("c3", "contract"): ["C"] * 4,
        ("c3", "weighted_mid"): [13.0] * 4,
    }
    df = pd.DataFrame(data, index=idx)
    df.columns = pd.MultiIndex.from_tuples(df.columns, names=["contract_num", "field"])
    return df


def test_butterfly_values_and_contract_names():
    bf = de.calculate_dynamic_butterflies(_outrights())
    # 3 outrights -> exactly 1 butterfly group
    assert bf.columns.get_level_values(0).unique().tolist() == ["bf_c1"]
    # price = leg1 - 2*leg2 + leg3 = 10 - 22 + 13 = 1
    assert (bf[("bf_c1", "weighted_mid")] == 1.0).all()
    assert (bf[("bf_c1", "contract")] == "A_B_C").all()


def test_butterfly_requires_three_outrights():
    two = _outrights().drop(columns="c3", level=0)
    with pytest.raises(ValueError):
        de.calculate_dynamic_butterflies(two)


# --------------------------------------------------------------------------- #
# split_by_roll_period
# --------------------------------------------------------------------------- #
def test_split_partitions_are_disjoint_and_complete():
    idx = pd.bdate_range("2021-03-01", "2021-03-31")
    df = pd.DataFrame({"x": range(len(idx))}, index=idx)
    pre, during, post = de.split_by_roll_period(df, product="BRENT")
    assert len(pre) + len(during) + len(post) == len(df)
    assert len(pre) > 0 and len(during) > 0 and len(post) > 0


def test_split_requires_datetimeindex():
    with pytest.raises(ValueError):
        de.split_by_roll_period(pd.DataFrame({"x": [1, 2, 3]}))


# --------------------------------------------------------------------------- #
# read_futures_csv_shubh
# --------------------------------------------------------------------------- #
def test_read_futures_csv_roundtrip(tmp_path):
    p = tmp_path / "sample.csv"
    p.write_text(
        "#meta:1min||contract_num||field\n"
        ",c1||weighted_mid,c2||weighted_mid\n"
        "2021-01-01 00:00:00+00:00,10.0,11.0\n"
        "2021-01-01 00:01:00+00:00,10.5,11.5\n"
    )
    out = de.read_futures_csv_shubh(str(p))
    assert isinstance(out.columns, pd.MultiIndex)
    assert list(out.columns.names) == ["contract_num", "field"]
    assert ("c1", "weighted_mid") in out.columns
    assert out.index.name == "timestamp"
    assert out.index.tz is None
    assert out.iloc[0][("c1", "weighted_mid")] == 10.0


# --------------------------------------------------------------------------- #
# plot_two_cols_normalized
# --------------------------------------------------------------------------- #
def test_plot_runs_without_error():
    import matplotlib.pyplot as plt

    idx = pd.date_range("2021-01-01", periods=10, freq="D")
    df = pd.DataFrame(
        {"a": np.arange(10, dtype=float), "b": np.arange(10, dtype=float)[::-1]},
        index=idx,
    )
    de.plot_two_cols_normalized(df, "a", "b")
    plt.close("all")
