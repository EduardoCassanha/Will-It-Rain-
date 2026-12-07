import os

# Must run before backend.main is imported: load_dotenv() does not override
# variables already set, so tests stay independent of the local .env.
os.environ["ALLOWED_HOSTS"] = "testserver"
os.environ["ENV"] = "test"

import pytest

from backend.main import app


@pytest.fixture(autouse=True)
def disable_rate_limit():
    app.state.limiter.enabled = False
    yield
    app.state.limiter.enabled = True


@pytest.fixture(autouse=True)
def no_locationiq_throttle(monkeypatch):
    # The real throttle spaces LocationIQ calls ~0.55 s apart and keeps state between tests
    from backend import geocoding
    monkeypatch.setattr(geocoding, "_liq_throttle", geocoding._Throttle(interval=0))
    monkeypatch.setattr(geocoding, "RATE_LIMIT_RETRY_DELAY", 0)
