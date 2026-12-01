"""
Alerts API Router
Endpoints for managing alert rules and checking triggered alerts.
"""

from api.error_handler import DataFetchError, handle_data_errors
from api.models.alerts import (
    AlertRuleResponse,
    AlertRulesListResponse,
    CreateAlertRuleRequest,
    MarkReadResponse,
    TriggeredAlertResponse,
    TriggeredAlertsResponse,
    UpdateAlertRuleRequest,
)
from fastapi import APIRouter, HTTPException
from services.alert_rules import AlertEvaluation, evaluate_rule, get_alert_store

router = APIRouter()

@handle_data_errors
def _evaluate_rule(rule: dict) -> AlertEvaluation:
    """Evaluate one rule, reporting unavailable market data as HTTP 503."""

    evaluation = evaluate_rule(rule)
    if evaluation.error:
        raise DataFetchError(detail=evaluation.error, source="yfinance")
    return evaluation


# ============================================================================
# Alert Rules CRUD
# ============================================================================


@router.get("/rules", response_model=AlertRulesListResponse)
async def list_alert_rules():
    """List all alert rules."""
    try:
        store = get_alert_store()
        rules = store.list_rules()
        return AlertRulesListResponse(
            rules=[AlertRuleResponse(**r) for r in rules]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/rules", response_model=AlertRuleResponse)
async def create_alert_rule(request: CreateAlertRuleRequest):
    """Create a new alert rule."""
    try:
        store = get_alert_store()
        rule = store.create_rule(request.model_dump())
        return AlertRuleResponse(**rule)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.delete("/rules/{rule_id}")
async def delete_alert_rule(rule_id: str):
    """Delete an alert rule."""
    try:
        store = get_alert_store()
        deleted = store.delete_rule(rule_id)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.put("/rules/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(rule_id: str, request: UpdateAlertRuleRequest):
    """Update an alert rule."""
    try:
        store = get_alert_store()
        updates = {k: v for k, v in request.model_dump().items() if v is not None}
        rule = store.update_rule(rule_id, updates)
        if rule is None:
            raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
        return AlertRuleResponse(**rule)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


# ============================================================================
# Triggered Alerts
# ============================================================================


@router.get("/triggered", response_model=TriggeredAlertsResponse)
async def get_triggered_alerts():
    """
    Check all enabled alert rules against current data and return triggered alerts.
    Also returns the history of previously triggered alerts.
    """
    from fastapi.responses import JSONResponse

    try:
        store = get_alert_store()
        rules = store.list_rules()
        newly_triggered = []

        for rule in rules:
            if not rule.get("enabled", True):
                continue

            evaluation = _evaluate_rule(rule)
            if isinstance(evaluation, JSONResponse):
                return evaluation

            if evaluation.triggered:
                entry = store.add_triggered(evaluation.as_triggered_payload())
                newly_triggered.append(entry)

        # Get full history
        history = store.get_triggered_history(limit=50)
        unread_count = store.get_unread_count()

        return TriggeredAlertsResponse(
            alerts=[TriggeredAlertResponse(**a) for a in history],
            unreadCount=unread_count,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/read", response_model=MarkReadResponse)
async def mark_alerts_read():
    """Mark all triggered alerts as read."""
    try:
        store = get_alert_store()
        store.mark_all_read()
        return MarkReadResponse(success=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
