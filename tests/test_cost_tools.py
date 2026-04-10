"""Tests for Cost tools — MCP-5-001."""
import pytest
from unittest.mock import MagicMock
from mcp_service.tools.cost import CostService


class MockCostReport:
    def __init__(self, **kw):
        self.date = kw.get("date", "2026-01-01")
        self.cost = kw.get("cost", 100.0)
        self.currency = kw.get("currency", "USD")
        self.compartment_id = kw.get("compartment_id", "ocid1.compartment.oc1..test")


class MockBudget:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.budget.oc1..test")
        self.display_name = kw.get("display_name", "TestBudget")
        self.amount = kw.get("amount", 1000.0)
        self.currency = kw.get("currency", "USD")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")
        self.compartment_id = kw.get("compartment_id", "ocid1.compartment.oc1..test")
        self.time_created = kw.get("time_created", "2026-01-01T00:00:00Z")


class MockBudgetAlert:
    def __init__(self, **kw):
        self.id = kw.get("id", "ocid1.budgetalert.oc1..test")
        self.threshold = kw.get("threshold", 80)
        self.type = kw.get("type", "PERCENTAGE")
        self.lifecycle_state = kw.get("lifecycle_state", "ACTIVE")


class MockResponse:
    def __init__(self, data):
        self.data = data


@pytest.fixture
def factory():
    f = MagicMock()
    f.get_client.return_value = MagicMock()
    return f


@pytest.fixture
def service(factory):
    return CostService(factory)


class TestGetCostReport:
    def test_returns_cost_report(self, service):
        """AC-01: Cost report returns actual OCI usage data."""
        service.usage_client.summarize_costs.return_value = MockResponse([
            MockCostReport(date="2026-01-01", cost=50.0),
            MockCostReport(date="2026-01-02", cost=75.0)
        ])
        result = service.get_cost_report("comp-id", "2026-01-01", "2026-01-03")
        assert len(result) == 2
        assert result[0]["date"] == "2026-01-01"
        assert result[0]["cost"] == 50.0

    def test_with_granularity(self, service):
        """AC-01: Supports granularity parameter."""
        service.usage_client.summarize_costs.return_value = MockResponse([
            MockCostReport(date="2026-01-01", cost=100.0)
        ])
        result = service.get_cost_report("comp-id", "2026-01-01", "2026-01-02", granularity="MONTH")
        assert len(result) == 1
        assert result[0]["cost"] == 100.0

    def test_empty(self, service):
        """AC-01: Returns empty list for no data."""
        service.usage_client.summarize_costs.return_value = MockResponse([])
        result = service.get_cost_report("comp-id", "2026-01-01", "2026-01-02")
        assert result == []

    def test_error(self, service):
        """AC-01: Returns empty list on error."""
        service.usage_client.summarize_costs.side_effect = Exception("API fail")
        result = service.get_cost_report("comp-id", "2026-01-01", "2026-01-02")
        assert result == []


class TestListBudgets:
    def test_returns_budgets(self, service):
        """AC-02: Budget listing works."""
        service.budget_client.list_budgets.return_value = MockResponse([
            MockBudget(display_name="ProdBudget", amount=5000.0),
            MockBudget(display_name="DevBudget", amount=1000.0)
        ])
        result = service.list_budgets("comp-id")
        assert len(result) == 2
        assert result[0]["display_name"] == "ProdBudget"
        assert result[0]["amount"] == 5000.0

    def test_single_budget(self, service):
        """AC-02: Returns single budget."""
        service.budget_client.list_budgets.return_value = MockResponse([
            MockBudget(display_name="SingleBudget", amount=500.0)
        ])
        result = service.list_budgets("comp-id")
        assert len(result) == 1
        assert result[0]["amount"] == 500.0

    def test_empty(self, service):
        """AC-02: Returns empty list for no budgets."""
        service.budget_client.list_budgets.return_value = MockResponse([])
        result = service.list_budgets("comp-id")
        assert result == []

    def test_error(self, service):
        """AC-02: Returns empty list on error."""
        service.budget_client.list_budgets.side_effect = Exception("API fail")
        result = service.list_budgets("comp-id")
        assert result == []


class TestGetBudgetAlerts:
    def test_returns_alerts(self, service):
        """AC-02: Budget alerts work."""
        service.budget_client.list_trigger_rules.return_value = MockResponse([
            MockBudgetAlert(threshold=80, type="PERCENTAGE"),
            MockBudgetAlert(threshold=100, type="PERCENTAGE")
        ])
        result = service.get_budget_alerts("budget-id")
        assert len(result) == 2
        assert result[0]["threshold"] == 80
        assert result[0]["type"] == "PERCENTAGE"

    def test_single_alert(self, service):
        """AC-02: Returns single alert."""
        service.budget_client.list_trigger_rules.return_value = MockResponse([
            MockBudgetAlert(threshold=90, type="ABSOLUTE")
        ])
        result = service.get_budget_alerts("budget-id")
        assert len(result) == 1
        assert result[0]["threshold"] == 90

    def test_empty(self, service):
        """AC-02: Returns empty list for no alerts."""
        service.budget_client.list_trigger_rules.return_value = MockResponse([])
        result = service.get_budget_alerts("budget-id")
        assert result == []

    def test_error(self, service):
        """AC-02: Returns empty list on error."""
        service.budget_client.list_trigger_rules.side_effect = Exception("API fail")
        result = service.get_budget_alerts("budget-id")
        assert result == []
