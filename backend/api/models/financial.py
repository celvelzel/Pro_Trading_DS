"""Additive financial API DTOs; domain contracts remain the authority."""
from datetime import datetime
from typing import Annotated, Literal

from agent.integration import CrossMASRequest
from agent.shared import (
    ArtifactRef,
    FinancialModel,
    MarketInvestigationArtifact,
    PortfolioProposalArtifact,
)
from pydantic import Field, model_validator


class FinancialRunSummary(FinancialModel):
    run_id: str
    mas_kind: Literal['market_investigation', 'portfolio_rebalance']
    status: Literal['queued', 'executing', 'waiting_user', 'paused', 'completed', 'failed', 'cancelled', 'expired']
    version: int


class FinancialCreateResponse(FinancialModel):
    schema_version: Literal[1] = 1
    conversation_id: str
    correlation_id: str
    market_run_id: str | None = None
    portfolio_run_id: str | None = None
    runs: list[FinancialRunSummary]


class FinancialRunListItem(FinancialRunSummary):
    """Read-only history summary of one persisted financial run."""
    schema_version: Literal[1] = 1
    conversation_id: str
    correlation_id: str
    error_code: str | None = None
    validation_outcome: Literal['verified', 'partial', 'insufficient_evidence', 'feasible', 'infeasible', 'insufficient_data', 'pending'] = 'pending'
    as_of: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class FinancialRunListResponse(FinancialModel):
    schema_version: Literal[1] = 1
    runs: list[FinancialRunListItem]


class FinancialRunResult(FinancialRunSummary):
    schema_version: Literal[1] = 1
    conversation_id: str
    correlation_id: str
    mode: Literal['review', 'auto']
    error_code: str | None = None
    artifact_ref: ArtifactRef | None = None
    artifact: MarketInvestigationArtifact | PortfolioProposalArtifact | None = None
    validation_outcome: Literal['verified', 'partial', 'insufficient_evidence', 'feasible', 'infeasible', 'insufficient_data', 'pending'] = 'pending'
    limitations: list[str] = Field(default_factory=list)
    data_source: Literal['demo', 'user'] = 'demo'

    @model_validator(mode='after')
    def artifact_matches_kind(self):
        if self.artifact is not None:
            expected = MarketInvestigationArtifact if self.mas_kind == 'market_investigation' else PortfolioProposalArtifact
            if not isinstance(self.artifact, expected) or self.artifact.producing_run_id != self.run_id:
                raise ValueError('artifact producer/kind mismatch')
            if self.artifact_ref is None or self.validation_outcome != self.artifact.status:
                raise ValueError('artifact reference/outcome mismatch')
        elif self.artifact_ref is not None or self.validation_outcome != 'pending':
            raise ValueError('missing artifact must remain pending')
        return self


class FinancialRunAction(FinancialModel):
    expected_version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=2000)


class MarketRunResult(FinancialRunResult):
    mas_kind: Literal['market_investigation']
    artifact: MarketInvestigationArtifact | None = None


class PortfolioRunResult(FinancialRunResult):
    mas_kind: Literal['portfolio_rebalance']
    artifact: PortfolioProposalArtifact | None = None


# The public result schema uses mas_kind to select its exact artifact shape.
FinancialRunResponse = Annotated[MarketRunResult | PortfolioRunResult,
    Field(discriminator='mas_kind')]


class FinancialWorkflowRequest(CrossMASRequest):
    dataset_id: str | None = Field(default=None, max_length=36)


class FinancialLivePrepare(FinancialModel):
    conversation_id: str = Field(min_length=1)
    workflow: Literal['market','portfolio','combined']
    symbol: str = Field(default='MU', min_length=1, max_length=32)
    sector_benchmark: str | None = Field(default=None, max_length=32)


class FinancialConstraintInput(FinancialModel):
    text: str = Field(min_length=1,max_length=4000)
    symbols: list[str] = Field(default_factory=list,max_length=32)
    sectors: list[str] = Field(default_factory=list,max_length=32)
    use_llm: bool = False


class FinancialConnectionCheck(FinancialModel):
    check_model: bool = True
