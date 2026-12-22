"""A failed read must not blank a tab, and must never be cached.

Fly suspends the app while it is idle and the server drops its pooled
connections. The first query after a wake then failed, and the empty result
was cached for an hour (seen on production-demand-forecast, 2026-12-22).
"""

import inspect
import re
from contextlib import contextmanager
from datetime import date

import pandas as pd
import psycopg2
import pytest
from flask import Flask

import app.data as data
import app.db as db


class FakeConn:
    def __init__(self, dead=False):
        self.dead = dead
        self.autocommit = False

    @contextmanager
    def cursor(self):
        yield self

    def execute(self, sql, params=None):
        if self.dead:
            raise psycopg2.OperationalError("server closed the connection unexpectedly")

    def fetchone(self):
        return (1,)


class FakePool:
    """Hands out idle connections first, then opens live ones, like psycopg2's."""

    def __init__(self, idle):
        self.idle, self.closed = list(idle), []

    def getconn(self):
        return self.idle.pop() if self.idle else FakeConn()

    def putconn(self, conn, close=False):
        (self.closed if close else self.idle).append(conn)


def test_get_conn_discards_dead_connections_when_the_whole_pool_is_stale(monkeypatch):
    pool = FakePool([FakeConn(dead=True) for _ in range(10)])
    monkeypatch.setattr(db, "get_pool", lambda: pool)
    with db.get_conn() as conn:
        conn.execute("SELECT 1")  # raises if a dead connection got through
    assert len(pool.closed) == 10
    assert pool.idle == [conn]


def test_get_conn_raises_when_every_new_connection_is_dead(monkeypatch):
    pool = FakePool([FakeConn(dead=True) for _ in range(50)])
    monkeypatch.setattr(db, "get_pool", lambda: pool)
    with pytest.raises(psycopg2.OperationalError):
        with db.get_conn():
            pytest.fail("yielded a dead connection")


@pytest.fixture
def cached_app():
    app = Flask(__name__)
    data.cache.init_app(app, config={"CACHE_TYPE": "SimpleCache"})
    with app.app_context():
        data.cache.clear()
        yield
        data.cache.clear()


def test_every_cached_function_has_a_filter_that_refuses_a_failed_read():
    decorators = re.findall(r"^@cache\.memoize\(.*\)$", inspect.getsource(data), re.M)
    assert decorators
    assert [d for d in decorators if "response_filter=" not in d] == []


class Reads:
    """Database boundary: the first read fails, later ones return `row`/`frame`."""

    def __init__(self, monkeypatch, row=None, frame=None):
        self.calls, self.row, self.frame = 0, row, frame
        monkeypatch.setattr(db, "get_conn", self.conn)
        monkeypatch.setattr(pd, "read_sql", self.read_sql)

    @contextmanager
    def conn(self):
        yield self

    def cursor(self):
        return self

    def execute(self, sql, params=None):
        self.calls += 1
        if self.calls == 1:
            raise psycopg2.OperationalError("gone")

    def fetchone(self):
        return self.row

    def read_sql(self, *args, **kwargs):
        self.execute("")
        return self.frame


def _check_retried_then_cached(reads, fn, *args):
    failed = fn(*args)
    good = fn(*args)
    again = fn(*args)
    assert reads.calls == 2  # failed read retried once, then served from the cache
    assert str(failed) != str(good)
    assert str(again) == str(good)


@pytest.mark.parametrize(
    "fn, args",
    [
        (data.get_latest_price_per_oz, ()),
        (data.get_promo_events, (0,)),
        (data.get_promo_summary, (0,)),
        (data.get_oos_events, (0,)),
        (data.get_assortment_changes, ()),
        (data.get_review_trends, (0,)),
    ],
    ids=lambda v: getattr(v, "__name__", ""),
)
def test_failed_frame_read_is_retried_and_good_read_is_cached(cached_app, monkeypatch, fn, args):
    monkeypatch.setattr(data, "anonymize_frame", lambda df: df)
    reads = Reads(monkeypatch, frame=pd.DataFrame({"brand_name": ["x"]}))
    _check_retried_then_cached(reads, fn, *args)


@pytest.mark.parametrize(
    "fn, args, row",
    [
        (data._max_scraped_date, (), (date(2026, 6, 23),)),
        (data.get_last_scraped, (), ("Walmart", date(2026, 6, 23))),
        (data.get_cinderhaven_oos_exposure, (0,), (3, 0.5)),
    ],
    ids=lambda v: getattr(v, "__name__", ""),
)
def test_failed_row_read_is_retried_and_good_read_is_cached(cached_app, monkeypatch, fn, args, row):
    _check_retried_then_cached(Reads(monkeypatch, row=row), fn, *args)
