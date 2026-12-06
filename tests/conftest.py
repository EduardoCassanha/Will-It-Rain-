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
