"""Alert API Models."""
from typing import Literal

from pydantic import BaseModel, Field

AlertCondition = Literal[
    "score_above",
    "score_below",
    "price_above",
    "price_below",
    "signal_change",
]


class CreateAlertRuleRequest(BaseModel):
    """Create alert rule request."""
    symbol: str = Field(..., min_length=1, max_length=20)
    condition: AlertCondition
    threshold: float = Field(..., ge=0)
    enabled: bool = Field(default=True)


class UpdateAlertRuleRequest(BaseModel):
    """Update alert rule request."""
    symbol: str | None = Field(None, min_length=1, max_length=20)
    condition: AlertCondition | None = None
    threshold: float | None = Field(None, ge=0)
    enabled: bool | None = None


class AlertRuleResponse(BaseModel):
    """Alert rule response."""
    id: str
    symbol: str
    condition: str
    threshold: float
    enabled: bool
    createdAt: str
    triggeredAt: str | None = None


class TriggeredAlertResponse(BaseModel):
    """Triggered alert response."""
    id: str
    ruleId: str
    symbol: str
    condition: str
    threshold: float
    currentValue: float
    message: str
    triggeredAt: str
    read: bool


class AlertRulesListResponse(BaseModel):
    """List of alert rules."""
    rules: list[AlertRuleResponse]


class TriggeredAlertsResponse(BaseModel):
    """Triggered alerts response."""
    alerts: list[TriggeredAlertResponse]
    unreadCount: int


class MarkReadResponse(BaseModel):
    """Mark read response."""
    success: bool
