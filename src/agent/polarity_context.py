"""Read-only presentation derived from matching saved researcher selections."""
from copy import deepcopy
from src.workflow.window_sensitivity import bounds

def approved_context(evidence):
    if not evidence.case_adapter or evidence.mode!='post_spatial':
        raise ValueError('Polarity alignment requires a bound Post-Spatial case')
    case=evidence.case_config.to_dict();policy=case['candidate_windows']
    if policy['review_status']!='researcher_selected' or evidence.status.get('previews')!='validated_snapshot':
        raise ValueError('Reviewed window and deterministic preview required')
    contexts={}
    for label,summary in evidence.summaries.items():
        matches=[r for r in evidence.previews['anchor_reports'] if r['anchor']['cluster_id'] in policy['selected_cluster_ids']
                 and r['candidate_window'] is not None and bounds(r['candidate_window'])==bounds(summary['window'])
                 and any(bounds(w)==bounds(summary['window']) for w in case['spatial']['windows'])]
        if len(matches)!=1:raise ValueError('Ambiguous or unmatched approved spatial window')
        anchor=matches[0]['anchor'];polarity=anchor.get('dominant_polarity',anchor.get('polarity'))
        if polarity not in (-1,1):raise ValueError('Unknown selected polarity')
        contexts[label]=dict(primary_polarity='positive' if polarity==1 else 'negative',selected_cluster_id=anchor['cluster_id'],
            window=summary['window'],opposite_polarity_measured=True,opposite_polarity_role='same-window diagnostic, not an independent experiment',
            approval_origin='Pinned researcher selection matched to deterministic candidate; not LLM authorization',execution_eligible=False)
    return contexts

def present(data,name,contexts,*,diagnostic=False):
    result=deepcopy(data)
    label=data.get('experiment')
    applicable=contexts if label is None else {label:contexts[label]}
    result['assessment_context']=applicable
    spatial=name in {'get_spatial_experiment_summary','inspect_spatial_grid_cell','get_spatial_region_summary','get_epz_diagnostic_summary'}
    polarities={c['primary_polarity'] for c in applicable.values()}
    if spatial and not diagnostic:
        if len(polarities)!=1:raise ValueError('Inspect each polarity-aligned experiment separately')
        opposite='negative' if next(iter(polarities))=='positive' else 'positive'
        def filtered(v):
            if type(v)is dict:return {k:filtered(x) for k,x in v.items() if k!=opposite and not k.startswith(opposite+'_')}
            if type(v)is list:return [filtered(x) for x in v]
            return v
        result=filtered(result)
        result['secondary_diagnostics']='Opposite-polarity results were measured in this same window. Request inspect_opposite_spatial_diagnostics with a scientific reason when relevant.'
    if diagnostic:result['diagnostic_role']='Opposite and primary observations from the SAME executed window; no new selection or experiment.'
    return result
