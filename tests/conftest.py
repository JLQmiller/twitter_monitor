from __future__ import annotations

import pytest

from x_monitor.data_layer.db import Database


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "x_monitor.db")
    database.init()
    return database
