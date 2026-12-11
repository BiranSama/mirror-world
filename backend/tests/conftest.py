import sys
import warnings
from pathlib import Path

import pytest
from pluggy import PluggyTeardownRaisedWarning


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]
for path in (REPO_ROOT, BACKEND_ROOT):
    path_value = str(path)
    if path_value not in sys.path:
        sys.path.insert(0, path_value)


def _ignore_anyio_testclient_memory_stream_warnings() -> None:
    warnings.filterwarnings(
        "ignore",
        message=r"Unclosed <MemoryObject(Send|Receive)Stream.*",
        category=ResourceWarning,
        module=r"anyio\.streams\.memory",
        append=False,
    )
    warnings.filterwarnings(
        "ignore",
        message=(
            r"Exception ignored in: <function MemoryObject(Send|Receive)Stream\.__del__.*"
        ),
        category=pytest.PytestUnraisableExceptionWarning,
        append=False,
    )
    warnings.filterwarnings(
        "ignore",
        message=(
            r"A plugin raised an exception during an old-style hookwrapper teardown\."
            r"[\s\S]*MemoryObject(Send|Receive)Stream"
        ),
        category=PluggyTeardownRaisedWarning,
        append=False,
    )


_ignore_anyio_testclient_memory_stream_warnings()


@pytest.fixture(autouse=True)
def ignore_anyio_testclient_memory_stream_warnings():
    _ignore_anyio_testclient_memory_stream_warnings()


def pytest_sessionfinish(session, exitstatus):
    _ignore_anyio_testclient_memory_stream_warnings()


def pytest_unconfigure(config):
    _ignore_anyio_testclient_memory_stream_warnings()
