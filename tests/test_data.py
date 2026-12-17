"""Dashboard query layer: an empty or unreachable database renders empty states.

_date_cutoff raises when there is no scraped_date to anchor on (it never falls
back to the wall clock). Each windowed query must catch that and return its
empty value, so the tab shows an empty state instead of a callback error.
"""

from __future__ import annotations

import pandas as pd
import pytest

from app import data


@pytest.fixture
def no_anchor(monkeypatch):
    # _max_scraped_date is the DB boundary; None is what it returns for an empty
    # or unreachable database.
    monkeypatch.setattr(data, "_max_scraped_date", lambda: None)

    def no_db():
        raise AssertionError("query opened a DB connection with no date anchor")

    # Fail loudly if a query reaches the database after the anchor check fails.
    monkeypatch.setattr("app.db.get_conn", no_db)


@pytest.mark.parametrize(
    "fn",
    [data.get_promo_events, data.get_promo_summary, data.get_oos_events, data.get_review_trends],
    ids=lambda f: f.__name__,
)
def test_windowed_query_returns_empty_frame_when_no_anchor(no_anchor, fn):
    result = fn.uncached(30)
    assert isinstance(result, pd.DataFrame)
    assert result.empty


def test_oos_exposure_returns_zeros_when_no_anchor(no_anchor):
    assert data.get_cinderhaven_oos_exposure.uncached(30) == {
        "oos_days": 0,
        "sku_day_fraction": 0.0,
    }


def test_date_cutoff_raises_when_no_anchor(monkeypatch):
    # Same DB-boundary stub as no_anchor: an empty database.
    monkeypatch.setattr(data, "_max_scraped_date", lambda: None)
    with pytest.raises(ValueError):
        data._date_cutoff(30)
