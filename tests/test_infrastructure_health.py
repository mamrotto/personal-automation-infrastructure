import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "infrastructure-health" / "engine.py"
spec = importlib.util.spec_from_file_location("infra_health", MODULE_PATH)
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)


def test_classifies_browser_administrator_block():
    assert health.classify_error("page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR") == "administrator_block"


def test_classifies_dns_failure():
    assert health.classify_error("net::ERR_NAME_NOT_RESOLVED") == "dns_failure"


def test_classifies_connection_refused():
    assert health.classify_error("net::ERR_CONNECTION_REFUSED") == "connection_refused"


def test_classifies_http_policy_responses():
    assert health.classify_error("HTTP 403", 403) == "access_denied"
    assert health.classify_error("HTTP 429", 429) == "rate_limited"


def test_retry_policy_excludes_access_blocks():
    assert "administrator_block" not in health.RETRYABLE
    assert "access_denied" not in health.RETRYABLE
    assert "rate_limited" not in health.RETRYABLE
