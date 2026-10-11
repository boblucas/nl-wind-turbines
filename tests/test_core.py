import numpy as np
import pandas as pd
import pytest

from nlwind.discovery import explained_by, unexplained
from nlwind.history import YEARS, fit
from nlwind.inventory import match_one_to_one
from nlwind.power import gross_energy_mwh


def row(present_from=None, old_until=None):
    s = np.zeros(len(YEARS))
    if old_until is not None:
        s[:YEARS.index(old_until)] = 1
    if present_from is not None:
        s[YEARS.index(present_from):] = 1
    s[-1] = 1
    return s


def test_fit_new_turbine():
    first, _, replaced = fit(row(2022)[None])
    assert YEARS[first[0]] == 2022 and not replaced[0]


def test_fit_always_present_is_first_year():
    first, _, _ = fit(row(2016)[None])
    assert first[0] == 0


def test_fit_repowering_on_same_pad():
    first, _, replaced = fit(row(2023, old_until=2020)[None])
    assert YEARS[first[0]] == 2023 and replaced[0]


def test_fit_single_dip_is_not_a_replacement():
    s = row(2016)
    s[YEARS.index(2019)] = 0.2
    first, _, replaced = fit(s[None])
    assert first[0] == 0 and not replaced[0]


def test_fit_missing_imagery_is_neutral():
    s = row(2021)
    s[YEARS.index(2018)] = np.nan
    first, _, _ = fit(s[None])
    assert YEARS[first[0]] == 2021


def test_power_curve_caps_at_rated_power():
    kw = np.array([3000.0])
    e = gross_energy_mwh(kw, np.array([110.0]), np.array([30.0]), np.array([2.0]), np.array([1.225]))
    assert e[0] <= 3000 * 8.76


def test_power_increases_with_wind():
    args = dict(kw=np.array([2000.0, 2000.0]), rotor=np.array([90.0, 90.0]), k=np.array([2.2, 2.2]), rho=np.array([1.225, 1.225]))
    low, high = gross_energy_mwh(mean_v=np.array([6.0, 8.0]), **args)
    assert high > low > 0


def test_one_to_one_matching():
    a = np.array([[0, 0], [5, 0], [100, 0]])
    b = np.array([[1, 0]])
    assert match_one_to_one(a, b, 40).tolist() == [0, -1, -1]


def test_shadow_north_of_known_turbine_is_explained():
    known = np.array([[0.0, 0.0]])
    points = np.array([[0.0, 400.0], [0.0, -400.0], [600.0, 0.0]])
    assert explained_by(points, known).tolist() == [True, False, False]


def test_unexplained_groups_points():
    scored = pd.DataFrame({'x': [1000, 1010, 5000], 'y': [0, 0, 0], 'score': [0.9, 0.8, 0.95]})
    out = unexplained(scored, known=np.empty((0, 2)), lookalikes=np.empty((0, 2)))
    assert len(out) == 2 and out.iloc[0].score == pytest.approx(0.95)
