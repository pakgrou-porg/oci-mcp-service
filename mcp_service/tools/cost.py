"""OCI Cost Analysis and Budget Management Tools — MCP-5-001.

Provides cost analysis, budget listing, and budget alert operations:
- Get cost reports for compartment date ranges
- List budgets in compartment
- Get budget alert rules
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class CostService:
    """Service for OCI Cost and Budget operations. Satisfies: AC-01, AC-02."""

    def __init__(self, factory):
        self._factory = factory
        self._usage_client = None
        self._budget_client = None

    @property
    def usage_client(self):
        """Lazy load UsageClient. Satisfies: AC-01."""
        if self._usage_client is None:
            self._usage_client = self._factory.get_client("usage")
        return self._usage_client

    @property
    def budget_client(self):
        """Lazy load BudgetClient. Satisfies: AC-02."""
        if self._budget_client is None:
            self._budget_client = self._factory.get_client("budget")
        return self._budget_client

    def get_cost_report(
        self, compartment_id: str, start_date: str, end_date: str, granularity: str = "DAY"
    ) -> list:
        """Get cost analysis for compartment date range. Satisfies: AC-01."""
        try:
            # AC-01: Cost report returns actual OCI usage data
            response = self.usage_client.summarize_costs(
                compartment_id=compartment_id,
                start_date=start_date,
                end_date=end_date,
                granularity=granularity,
            )
            return [
                {
                    "date": r.date,
                    "cost": r.cost,
                    "currency": r.currency,
                    "compartment_id": r.compartment_id,
                }
                for r in response.data
            ]
        except Exception as e:
            logger.error("Failed to get cost report: %s", e)
            return []

    def list_budgets(self, compartment_id: str) -> list:
        """List budgets in compartment. Satisfies: AC-02."""
        try:
            # AC-02: Budget listing and alerts work
            response = self.budget_client.list_budgets(compartment_id=compartment_id)
            return [
                {
                    "id": b.id,
                    "display_name": b.display_name,
                    "amount": b.amount,
                    "currency": b.currency,
                    "lifecycle_state": b.lifecycle_state,
                    "compartment_id": b.compartment_id,
                    "time_created": str(b.time_created) if b.time_created else None,
                }
                for b in response.data
            ]
        except Exception as e:
            logger.error("Failed to list budgets: %s", e)
            return []

    def get_budget_alerts(self, budget_id: str) -> list:
        """Get budget alert rules. Satisfies: AC-02."""
        try:
            # AC-02: Budget listing and alerts work
            response = self.budget_client.list_trigger_rules(budget_id=budget_id)
            return [
                {
                    "id": r.id,
                    "threshold": r.threshold,
                    "type": r.type,
                    "lifecycle_state": r.lifecycle_state,
                }
                for r in response.data
            ]
        except Exception as e:
            logger.error("Failed to get budget alerts for %s: %s", budget_id, e)
            return []
