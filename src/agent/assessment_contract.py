"""Read-only submission and host-bound coverage checks; no authorship or authority."""
from copy import deepcopy
import json
from .scientific_semantics import scientific_role

ROLE_GUIDANCE = '''Every distinct role-bearing Fact ID used in any narrative [[Fact ID]]
token must also occur in observational_claims, including coordinates, distances,
window/denominator metadata and limitations. Copy its published scientific_roles
fields exactly. This is not one claim per result and not a twelve-claim limit;
the schema permits at most 24 claims. Before submission compare all narrative
tokens against published roles and your declarations. Never invent a role or
edit scientific values to pass. Missing declarations remain integrity failures.'''

def role_coverage_issues(payload, registry, results):
    """Diagnostic only; never adds claims or changes payload/results."""
    _,audit=registry.normalize(deepcopy(payload),results,maximum_bytes=524288)
    declared={c['fact_id'] for c in audit.get('observational_claims',[])}
    return [dict(code='missing_observational_role',assessment_location=location,fact_id=b['fact_id'])
        for location,bindings in audit['numerical_bindings'].items() for b in bindings
        if scientific_role(b['pointer'],results[b['result_id']]['data']) is not None and b['fact_id'] not in declared]

def prepare_required_plan(plan, tools, limit):
    """Validate host-provided queries, not model-provided scientific selections."""
    if type(plan)is not list or not 1<=len(plan)<=limit:raise ValueError('Bounded required evidence plan')
    names={t['name'] for t in tools};seen=set();out=[]
    for query in plan:
        if type(query)is not dict or set(query)!={'tool','arguments'} or query['tool'] not in names or type(query['arguments'])is not dict:
            raise ValueError('Required query must name an available read-only tool')
        key=query_key(query['tool'],query['arguments'])
        if key in seen:raise ValueError('Duplicate required query')
        seen.add(key);out.append(deepcopy(query))
    return out

def query_key(tool,arguments):
    if tool=='inspect_opposite_spatial_diagnostics' and type(arguments)is dict:
        # The model's scientific rationale is retained in trace, not a selector.
        arguments={k:v for k,v in arguments.items() if k!='reason'}
    return json.dumps([tool,arguments],sort_keys=True,separators=(',',':'),allow_nan=False)

def required_coverage_issues(plan,trace,results,evidence):
    """Exact successful queries plus independent native-parent completeness."""
    covered={};ordinal=0
    for step in trace:
        if 'result' not in step:continue
        ordinal+=1;rid='R'+str(ordinal)
        if rid not in results or results[rid].get('ok') is not True:continue
        call=step['calls'][0]
        covered.setdefault(query_key(call['name'],json.loads(call['arguments'])),set()).add(rid)
    issues=[];native_ids=set()
    for query in plan:
        ids=covered.get(query_key(query['tool'],query['arguments']),set())
        if not ids:issues.append(dict(code='required_evidence_missing',required_query=deepcopy(query)))
        elif query['tool']=='inspect_temporal_window_page':native_ids.update(ids)
    if native_ids:
        from .temporal_window_pages import complete_parents
        complete=complete_parents(results,evidence)
        if not any(native_ids<=ids for ids in complete.values()):
            issues.append(dict(code='required_native_parent_incomplete'))
    return issues
