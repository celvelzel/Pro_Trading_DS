"""
The test doubles that the financial runtime tests share.

The drivers answer like the real specialists do, so the tests can exercise the
runtime without a model provider. One module owns them, so every test that
needs a driver gets the same one.
"""

from agent.llm import ScriptedFakeModel
from agent.shared import (
    ConstraintCheck,
    MarketInvestigationArtifact,
    PortfolioProposalArtifact,
    SpecialistRegistry,
    SpecialistSpec,
)


class FakeDriver:
    def __init__(self, kind, stop_after_first=False):
        self.kind = kind
        self.stop_after_first = stop_after_first
        self.specialists = SpecialistRegistry()
        self.providers = []
        for role in ('investigator', 'critic'):
            provider = ScriptedFakeModel([{'kind': 'result', 'payload': {'role': role, 'action': 'finding', 'summary': role + ' independent result'}}])
            self.providers.append(provider)
            self.specialists.register(SpecialistSpec(role, provider, 'role: ' + role, frozenset({'readonly'})))

    async def execute(self, ctx, state):
        for role in ('investigator', 'critic'):
            if any(result.role == role for result in state.results):
                continue
            result = await ctx.invoke(role, role + ':1', ctx.request)
            state.results.append(result)
            ctx.checkpoint(state)
            if self.stop_after_first:
                return None
        if self.kind == 'market_investigation':
            return MarketInvestigationArtifact(producing_run_id=ctx.run_id, symbol=ctx.request.symbol, as_of=ctx.request.as_of, status='partial', limitations=['offline fake evidence'])
        return PortfolioProposalArtifact(producing_run_id=ctx.run_id, snapshot_id=ctx.request.portfolio_snapshot_id, as_of=ctx.request.as_of, current_weights={'CASH': 1}, proposed_weights={}, constraint_check=ConstraintCheck(status='unknown', unknowns=['offline']), status='insufficient_data')


