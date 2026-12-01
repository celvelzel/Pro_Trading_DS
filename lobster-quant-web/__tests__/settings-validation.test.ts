/**
 * Tests for the settings form validation.
 *
 * The browser refuses to save weights the engine would not accept, so the
 * form and the server have to agree on where the limit is.
 */
import { describe, it, expect } from 'vitest'
import { validateScoringWeights } from '@/app/settings/settings-context'
import {
  DEFAULT_SCORING_WEIGHTS,
  SCORING_WEIGHT_SUM_EPSILON,
  SCORING_WEIGHT_SUM_TOLERANCE,
} from '@/lib/constants'

describe('validateScoringWeights', () => {
  it('accepts the default weights', () => {
    const errors = validateScoringWeights(
      DEFAULT_SCORING_WEIGHTS.trend,
      DEFAULT_SCORING_WEIGHTS.momentum,
      DEFAULT_SCORING_WEIGHTS.volume,
      DEFAULT_SCORING_WEIGHTS.pattern
    )

    expect(errors.scoringTotal).toBeUndefined()
  })

  it('accepts a sum that sits exactly on the tolerance', () => {
    const errors = validateScoringWeights(0.45, 0.20, 0.15, 0.25)

    expect(errors.scoringTotal).toBeUndefined()
  })

  it('rejects a sum beyond the tolerance', () => {
    const errors = validateScoringWeights(0.46, 0.20, 0.15, 0.25)

    expect(errors.scoringTotal).toContain('1.06')
  })

  it('rejects a sum that is far too small', () => {
    const errors = validateScoringWeights(0.10, 0.20, 0.15, 0.25)

    expect(errors.scoringTotal).toBeDefined()
  })

  it('uses the tolerance the server published', () => {
    const deviation = SCORING_WEIGHT_SUM_TOLERANCE + SCORING_WEIGHT_SUM_EPSILON * 10
    const errors = validateScoringWeights(0.40 + deviation, 0.20, 0.15, 0.25)

    expect(errors.scoringTotal).toBeDefined()
  })
})
