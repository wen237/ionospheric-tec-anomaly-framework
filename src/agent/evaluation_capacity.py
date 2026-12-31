"""Explicit bounded capacity opt-in; never grants scientific/execution authority."""

TOHOKU_B4_FULL_SCOPE = 'tohoku_b4_full_scope_v1'


def resolve_capacity(policy, evidence, *, default_tools=8, default_requests=10):
    if policy is None:
        return default_tools, default_requests, 8
    if (policy != TOHOKU_B4_FULL_SCOPE or evidence.mode != 'post_spatial'
            or getattr(evidence, 'polarity_aligned', None) is not True
            or getattr(getattr(evidence, 'case_config', None), 'case_id', None) != 'tohoku_2011'):
        raise ValueError('Full-scope capacity requires explicit aligned Tohoku Post-Spatial binding')
    return 12, 14, 12
