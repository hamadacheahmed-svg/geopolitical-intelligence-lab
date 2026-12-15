import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def pytest_addoption(parser):
    parser.addoption("--engines", action="store_true", default=False,
                     help="also run integration tests that launch R, Stata, SPSS, ArcGIS Pro and Neo4j")


def pytest_collection_modifyitems(config, items):
    import pytest

    if config.getoption("--engines"):
        return
    skip = pytest.mark.skip(reason="engine test: run with --engines")
    for item in items:
        if "engine" in item.keywords:
            item.add_marker(skip)
