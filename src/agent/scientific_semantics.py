"""Targeted observational role checks; no judgement of physical hypotheses.

Roles come from inspected pointers and their original result context. This is
deliberately not a general natural-language theorem prover.
"""
import re

ROLE_FIELDS = ('framework','polarity','quantity','scope','cluster_id','experiment')

def scientific_role(pointer, data):
    p=pointer.split('/')[2:]
    if not p:return None
    field=p[-1]; joined='/'.join(p)
    role=dict(framework='D',polarity='not_applicable',quantity=field,scope='not_applicable',cluster_id=None,experiment=data.get('experiment'))
    if p[0]=='anchors' and len(p)>=3:
        try:anchor=data['anchors'][int(p[1])]
        except (ValueError,IndexError,KeyError):return None
        if type(anchor)is not dict or 'cluster_id' not in anchor or anchor.get('dominant_polarity') not in (-1,1):return None
        role.update(framework='BC',cluster_id=anchor['cluster_id'],experiment=None,scope='historical_cluster',
                    polarity='positive' if anchor['dominant_polarity']==1 else 'negative')
        return role if field in ('n_members','n_positive','n_negative','rounded_day','centroid_day','cluster_id','dominant_polarity','hour') else None
    if p[0]=='peaks':
        role.update(polarity=p[1],scope='global_peak')
    elif 'nearest_epicentral_grid' in p:
        role['scope']='nearest_epicentral_grid'
    elif 'experiments' in p and any(x in ('positive','negative') for x in p):
        role.update(scope='epz' if data.get('record_type')=='case_epz_diagnostic' or 'epz_definition' in data else 'region' if 'candidate_region' in data else 'grid_cell',
                    experiment=p[p.index('experiments')+1])
    elif field in ('target_missing_grid_observations','initial_reference_missing_grid_observations','target_grid_positions_with_missing_inputs'):
        role['scope']='input_quality'
    elif field=='selected_grid_centers':
        role.update(scope='epz' if data.get('record_type')=='case_epz_diagnostic' else 'region',quantity='grid_positions')
        return role
    elif field in ('ratio_denominator','observation_count','elapsed_hours','inclusive_hours','inclusive_utc_hour_slots','cadence_hours'):
        role.update(framework='D' if 'experiment' in data else 'A',scope='window')
    elif p[0]=='counts' and field in ('positive','negative','valid_normal','unclassifiable'):
        role.update(framework='A',scope='temporal_interval',quantity='observation_count',polarity=field if field in ('positive','negative') else 'not_applicable')
        return role
    else:return None
    if 'positive' in field or 'positive' in p:role['polarity']='positive'
    if 'negative' in field or 'negative' in p:role['polarity']='negative'
    quantities={'maximum_ratio_percent':'occurrence_percent','positive_ratio':'occurrence_percent','negative_ratio':'occurrence_percent',
        'positive_counts':'observation_count','negative_counts':'observation_count','ratio_denominator':'observation_count',
        'observation_count':'observation_count','window_steps':'observation_count',
        'grid_observation_occurrence_count_sum':'grid_observation_occurrences',
        'target_missing_grid_observations':'grid_observation_occurrences','initial_reference_missing_grid_observations':'grid_observation_occurrences',
        'target_grid_positions_with_missing_inputs':'grid_positions',
        'elapsed_hours':'elapsed_hours','inclusive_hours':'inclusive_hour_slots','inclusive_utc_hour_slots':'inclusive_hour_slots',
        'count_maximum':'observation_count','count_minimum':'observation_count',
        'ratio_maximum_percent':'occurrence_percent','ratio_minimum_percent':'occurrence_percent','unweighted_mean_ratio_percent':'occurrence_percent',
        'native_observations':'observation_count'}
    role['quantity']=quantities.get(field,field)
    return role

def validate_claims(claims, registry, results):
    issues=[]
    for i,claim in enumerate(claims):
        fact=registry.resolve(claim['fact_id'],results,location=f'/observational_claims/{i}/fact_id')
        actual=scientific_role(fact['pointer'],results[fact['result_id']]['data'])
        for key in ROLE_FIELDS:
            if actual is None or claim[key]!=actual[key]:
                issues.append(dict(code='scientific_semantic_mismatch',assessment_location=f'/observational_claims/{i}/{key}',
                                   reason='unknown_role' if actual is None else 'role_mismatch',expected=None if actual is None else actual[key],actual=claim[key]))
    return issues

def _epz_labeled_global(text, binding, bindings):
    """Local scope labels, not a keyword anywhere in a neighboring statistic.

    Prefix starts after the preceding bound value/clause boundary; its nearest
    explicit scope label owns this value. Suffix ends at another bound value,
    sentence/contrast/comparison, or comma introducing a distinct metric subject.
    A continuation such as ', representing the global mean' is NOT a boundary.
    """
    start,end=binding['start'],binding['end']
    previous=max((b['end'] for b in bindings if b['end']<=start),default=0)
    following=min((b['start'] for b in bindings if b['start']>=end),default=len(text))
    boundary=r';|[.!?](?!\d)|\b(?:but|however|whereas|while)\b'
    prefix=re.split(boundary,text[previous:start],flags=re.I)[-1][-240:]
    scopes=list(re.finditer(r'\b(?:epz|local|regional|global|whole map|entire map)\b',prefix,re.I))
    metrics=list(re.finditer(r'\b(epz|local|regional|global|whole map|entire map)'
        r'(?:\s+(?:positive|negative|unweighted|legacy|map))*\s+'
        r'(?:mean|maximum|minimum|peak|total|statistic|metric|coverage|value)\b',prefix,re.I))
    # "global mean computed from EPZ" still labels the value as a global mean.
    label=metrics[-1][1] if metrics else scopes[-1][0] if scopes else ''
    global_label=bool(re.fullmatch(r'global|whole map|entire map',label,re.I))
    separate_metric=(r',\s*(?:and\s+)?(?:(?:its|the|a|an)\s+)?'
        r'(?:(?:global|epz|regional|local)\s+)?(?:positive\s+|negative\s+)?'
        r'(?:mean|maximum|minimum|peak|total|statistic)\b')
    comparison=r'\b(?:compared\s+(?:with|to)|relative\s+to|versus|vs|whereas|while)\b'
    suffix=re.split(boundary+'|'+separate_metric+'|'+comparison,text[end:following][:90],maxsplit=1,flags=re.I)[0]
    return global_label or bool(re.search(r'\b(?:global|whole map|entire map)\b',suffix,re.I))


def narrative_issues(text, bindings, results, location):
    """Check unambiguous local labels, including legacy saved Fact-ID prose.

    Structured roles cover wider claims in the new interface. Unrecognized prose
    is not declared scientifically verified merely because this guard is silent.
    """
    issues=[]
    def fail(reason,b):
        issues.append(dict(code='scientific_semantic_mismatch',assessment_location=location,
            reason=reason,fact_id=b['fact_id'],source_pointer=b['pointer']))
    for b in bindings:
        role=scientific_role(b['pointer'],results[b['result_id']]['data'])
        if role is None:continue
        # Use the original exact rendered span; decimals do not split clauses.
        before=text[:b['start']]; after=text[b['end']:]
        clause=re.split(r';|[.!?](?!\d)|\b(?:but|however)\b',before,flags=re.I)[-1][-240:]
        if role['scope'] in ('global_peak','nearest_epicentral_grid','region','grid_cell'):
            labels=list(re.finditer(r'\b(positive|negative)\s+(?:global\s+|regional\s+)?(?:maximum|peak|occurrence|count)',clause,re.I))
            if labels and role['polarity'] in ('positive','negative') and labels[-1][1].lower()!=role['polarity']:fail('spatial_polarity_mismatch',b)
            if re.search(r'nearest[^;.!?]{0,80}$',clause,re.I) and role['scope']=='global_peak':fail('spatial_scope_mismatch',b)
        if role['scope']=='historical_cluster':
            labels=list(re.finditer(r'\bcluster[- ](\d+)\b',clause,re.I))
            if labels and int(labels[-1][1])!=role['cluster_id']:fail('cross_cluster_statistic',b)
            if re.match(r'\s*[- ]member\b',after,re.I) and role['quantity']!='n_members':fail('membership_quantity_mismatch',b)
        if re.match(r'\s*(?:%|percent\b)',after) and role['quantity'] not in ('occurrence_percent',):fail('count_as_percent',b)
        if re.match(r'\s+(?:unique\s+)?grid positions\b',after,re.I) and role['quantity']=='grid_observation_occurrences':fail('occurrences_as_grid_positions',b)
        if re.match(r'\s+(?:elapsed\s+)?hours\b',after,re.I) and role['quantity']=='observation_count':fail('observations_as_hours',b)
        if role['scope']=='epz' and _epz_labeled_global(text,b,bindings):fail('epz_as_global_total',b)
    # An opposite map is not a second executed window. Do not reject negations.
    for claim in re.finditer(r'\b(?:therefore|thus|demonstrates?|means?)\b[^.!?;]{0,100}\b(?:another|second|separate)\s+(?:executed\s+)?(?:spatial\s+)?experiment\b',text,re.I):
        prefix=re.split(r'[.!?;]',text[:claim.start()])[-1]
        if not re.search(r'\b(?:does not|do not|never|cannot)\s+$',prefix,re.I):
            issues.append(dict(code='unsupported_independent_experiment',assessment_location=location,reason='spatial_polarity_does_not_authorize_window'))
    return issues
