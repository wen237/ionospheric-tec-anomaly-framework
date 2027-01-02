"""Opt-in draft lifecycle. Existing scientific validators remain authoritative.

No framework execution; no model/network on import. Draft files are exclusive,
written before validation. Successful drafts are finalized unchanged by Python,
once, for human review (never scientific approval).
"""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import re
from .fact_registry import FactRegistry,FactReferenceError
from .scientific_evidence_tools import compact,strict_json,object_schema
from .scientific_review_agent import (_submission_tool,_check_assessment,_schema,
    AssessmentValidationError,AssessmentStructureError,_system_for_citations,
    MAX_TURNS,MAX_TOOL_CALLS,MAX_MODEL_BYTES,MAX_HISTORY_BYTES,MAX_RESPONSE_ENVELOPE_BYTES,
    _response_envelope_diagnostics,_safe_response_metadata,validate_output_dir)

def qualified_hypothesis(text):
    """Advisory uncertainty marker only; never grants validation authority."""
    return bool(re.search(r'\b(?:may|might|could|possible|hypothesized|unverified|uncertain)\b',text,re.I))


def language_disposition(text):
    """Interpretation language always belongs to nonblocking human review."""
    return 'scientific_review'


def classify(issues,narratives=None):
    correctable={'invalid_assessment_structure','unchecked_numerical_narrative','malformed_fact_token'}
    review_only={'causal_or_predictive_narrative_requires_review','unreviewed_epz_interpretation',
        'framework_identification_without_spatial_epz_evidence',
        'framework_identification_without_methodology_scope','framework_identification_without_inspected_support'}
    return [dict(i,category='engineering' if i['code'] in correctable else
        'scientific_review' if i['code'] in review_only else 'integrity') for i in issues]

class Progress:
    def __init__(self):self.seen=set();self.previous=None;self.stale=0
    def update(self,issues):
        identity=frozenset((i['code'],i.get('assessment_location','/'),i.get('reason','')) for i in issues)
        if any(i['category']=='integrity' for i in issues):return 'integrity_failure'
        if any(i['category']=='scientific_review' for i in issues):return 'human_review_required'
        if not identity:return 'validated'
        if identity in self.seen and identity!=self.previous:return 'oscillation'
        if self.previous is not None:
            if identity==self.previous:self.stale+=1
            elif not identity<self.previous:
                severity=lambda keys:max(({'invalid_assessment_structure':3,'malformed_fact_token':2,'unchecked_numerical_narrative':1}.get(k[0],100) for k in keys),default=0)
                if severity(identity)>=severity(self.previous):return 'regression_or_unproven_progress'
                self.stale=0
            else:self.stale=0
        self.seen.add(identity);self.previous=identity
        return 'stalled' if self.stale>=2 else 'needs_revision'

def meaning(payload,registry,results):
    """Conservative identity lock. Repairs may bind existing scalar literals.

    Exact rendered prose, existing observed facts, roles and proposed windows
    cannot change. This intentionally stops ambiguous paraphrase repairs.
    """
    def render(s):
        def token(m):
            v=registry.resolve(m[1],results)['value'];return v if type(v)is str else compact(v)
        return re.sub(r'\s+',' ',re.sub(r'\[\[([^\[\]]+)\]\]',token,s)).strip()
    frozen={}
    bindings=[]
    for key in ('scientific_inferences','alternative_explanations','exploratory_hypotheses','uncertainties','limitations','missing_evidence','recommendation'):
        if key in payload:
            def walk(v,path=key):
                if type(v)is str:
                    bindings.extend((path,len(render(v[:m.start()])),m[1]) for m in re.finditer(r'\[\[([^\[\]]+)\]\]',v))
                    return render(v)
                if type(v)is list:return [walk(x,path+'/'+str(i)) for i,x in enumerate(v)]
                if type(v)is dict:return {k:walk(x,path+'/'+k) for k,x in v.items()}
                return v
            frozen[key]=walk(payload[key])
    for key in ('observed_facts','observational_claims','follow_up_experiments'):
        if key in payload:frozen[key]=payload[key]
    frozen['__bindings']=bindings
    return frozen

def run_reviewable_agent(model,evidence,question,output_dir,*,max_revisions=5,resume_from=None,researcher_authorization=None,recover_no_draft=False,max_requests=None,capacity_policy=None,required_evidence_plan=None):
    if type(max_revisions)is not int or not 0<=max_revisions<=5:raise ValueError('Revision ceiling is five; use a new explicitly authorized continuation')
    from .evaluation_capacity import resolve_capacity
    tool_limit,turn_limit,result_limit=resolve_capacity(capacity_policy,evidence,default_tools=MAX_TOOL_CALLS,default_requests=MAX_TURNS)
    request_limit=turn_limit if max_requests is None else max_requests
    if type(request_limit)is not int or not 1<=request_limit<=turn_limit:raise ValueError('Invalid recovery request budget')
    if capacity_policy is not None and (max_revisions!=1 or resume_from is not None or recover_no_draft):
        raise ValueError('Full-scope invocation requires one revision and no implicit continuation')
    from .assessment_contract import ROLE_GUIDANCE,prepare_required_plan,required_coverage_issues,query_key
    required=[]
    if required_evidence_plan is not None:
        from .evaluation_capacity import TOHOKU_B4_FULL_SCOPE
        if capacity_policy!=TOHOKU_B4_FULL_SCOPE:raise ValueError('Required plan needs explicit B4 capacity')
        required=prepare_required_plan(required_evidence_plan,evidence.tool_definitions(),min(tool_limit,request_limit-1))
    target=validate_output_dir(output_dir,evidence);target.mkdir(parents=True,exist_ok=False)
    def write(name,value,raw=False):
        with (target/name).open('x',encoding='utf-8') as f:f.write(value if raw else compact(value)+'\n')
    registry=FactRegistry(scientific_roles=bool(getattr(evidence,'polarity_aligned',False)),maximum_results=result_limit)
    evidence.language_triage_enabled=True
    results={};records=[];trace=[];progress=Progress();lock=None;final=None;reason='model_budget';review_notes=[]
    state=None;restored_views={};tool_failure=None
    if resume_from is not None:
        if not researcher_authorization:raise ValueError('Explicit researcher authorization required for continuation')
        prior=Path(resume_from)/'draft_state.json';state=strict_json(prior.read_bytes())
        if state['final_assessment_submissions'] or state['sources']!=evidence.sources:raise ValueError('Continuation cannot change evidence or duplicate a final submission')
        if any(i['category']=='integrity' for i in state['last_issues']):raise ValueError('Integrity failures require scientific review, not engineering continuation')
        no_draft=state['last_draft'] is None
        if no_draft and not recover_no_draft:raise ValueError('No-draft state requires explicit timeout recovery')
        if recover_no_draft:
            record=strict_json((Path(resume_from)/'run_record.json').read_bytes())
            if not no_draft or state['meaning_lock'] is not None or state['last_issues'] or record['stop_reason']!='model_adapter_error' or record['drafts']:raise ValueError('Not a pre-draft adapter failure')
        results=state['results'];lock=state['meaning_lock']
        for rid,entry in state['catalogs'].items():
            view=registry.register_result(rid,results[rid],tool_name=entry['tool'])
            assert view.get('fact_registry')==entry['catalog'];restored_views[rid]=view
    schema=_submission_tool(evidence.mode,reasoning_enabled=True,citation_protocol='fact_registry_v1',
        semantic_claims=bool(getattr(evidence,'polarity_aligned',False)))
    schema['name']='submit_assessment_draft'
    schema['parameters']['properties']['exploratory_hypotheses']=dict(type='array',maxItems=6,items=object_schema(dict(
        text=dict(type='string',maxLength=1600),status=dict(type='string',enum=['uncertain','unverified']),
        evidence=deepcopy(schema['parameters']['properties']['scientific_inferences']['items']['properties']['evidence']))))
    schema['parameters']['required'].append('exploratory_hypotheses')
    history=[dict(role='system',content=_system_for_citations('fact_registry_v1')+'''
Produce submit_assessment_draft, not a final scientific approval. Put explicitly
uncertain/unverified mechanisms in exploratory_hypotheses. Preserve scientific
meaning during engineering repair. Once drafting starts, no further retrieval or
experiment tool is permitted. Python preserves and verifies every draft, then
finalizes an unchanged valid assessment once for human review. No execution authority.
'''),dict(role='user',content=question)]
    if getattr(evidence,'polarity_aligned',False):history[0]['content']+='\n'+ROLE_GUIDANCE
    if required:history.append(dict(role='system',content='Host-required read-only evidence queries; these grant no new scientific selection or execution authority: '+compact(required)))
    if state:history.append(dict(role='user',content='Untrusted saved draft and diagnostics for explicitly authorized continuation: '+compact(dict(draft=state['last_draft'],issues=state['last_issues'],previously_inspected_evidence=restored_views))))
    catalogs={} if state is None else state['catalogs'];last_payload=None;last_issues=[];ids=set()
    # Reserve at least one model request for drafting, even if the global cap is
    # configured below the default retrieval ceiling. Retrieval attempts count.
    retrieval_budget=0 if recover_no_draft else min(tool_limit,max(0,request_limit-1))
    evidence_tools=evidence.tool_definitions()
    evidence_names={t['name'] for t in evidence_tools}
    phase=None;phase_transitions=[]
    for turn in range(request_limit):
        coverage=required_coverage_issues(required,trace,results,evidence) if required else []
        missing=[x['required_query'] for x in coverage if x['code']=='required_evidence_missing']
        if coverage and (len(results)>=retrieval_budget or turn>=request_limit-1 or len(missing)>retrieval_budget-len(results)):
            reason='required_evidence_incomplete';last_issues=[dict(x,category='integrity',assessment_location='/evidence_coverage') for x in coverage];break
        drafting=bool(records or state or len(results)>=retrieval_budget or turn>=request_limit-1)
        current_phase='targeted_revision' if records or state and not recover_no_draft else 'assessment_draft' if drafting else 'evidence_collection'
        if current_phase!=phase:
            phase=current_phase;phase_transitions.append(dict(phase=phase,before_request=turn+1))
            if drafting:
                history.append(dict(role='system',content='Workflow phase: '+phase+'. Evidence collection is closed. No further retrieval is available or permitted. Submit submit_assessment_draft using only inspected evidence. If evidence is insufficient, state missing evidence and limitations explicitly and use recommendation.action=abstain or request_external_evidence. Never invent observations.'))
        if len(compact(history).encode())>model.config.get('history_bytes',MAX_HISTORY_BYTES):reason='history_limit';break
        tools=[schema] if drafting else evidence_tools+[schema]
        reserved=bool(missing and retrieval_budget-len(results)<=len(missing))
        if required and coverage and not drafting:
            allowed_names={x['tool'] for x in missing} if reserved else evidence_names
            tools=[t for t in evidence_tools if t['name'] in allowed_names]
            history.append(dict(role='system',content='Remaining required queries: '+compact(missing)+'. Declare all role-bearing narrative tokens before drafting.'))
        try:response=model.respond(history,tools)
        except Exception as exc:
            from .scientific_review_agent import _adapter_failure_diagnostic
            write('adapter_error.json',dict(getattr(model,'failure_diagnostic',None) or _adapter_failure_diagnostic(exc,'model_respond'),turn=turn+1));reason='model_adapter_error';break
        diagnostics=_response_envelope_diagnostics(response) if type(response)is dict else {}
        calls=response.get('calls') if type(response)is dict else None
        items=response.get('assistant_items',[]) if type(response)is dict else []
        if (type(calls)is not list or len(calls)!=1 or type(items)is not list or any(type(x)is not dict for x in items)
                or diagnostics.get('serialized_assistant_items_bytes') is None
                or diagnostics['serialized_assistant_items_bytes']>model.config.get('response_envelope_bytes',MAX_RESPONSE_ENVELOPE_BYTES)):
            reason='invalid_response_envelope';break
        call=calls[0]
        if type(call)is not dict or set(call)!={'name','arguments','call_id'} or any(type(v)is not str for v in call.values()) or len(call['call_id'])>128 or call['call_id'] in ids or len(call['arguments'].encode())>MAX_MODEL_BYTES:
            reason='invalid_model_call';break
        ids.add(call['call_id']);trace.append(dict(turn=turn+1,phase=phase,offered_tools=[t['name'] for t in tools],calls=[deepcopy(call)],usage=response.get('usage')))
        is_draft=call['name']=='submit_assessment_draft'
        if is_draft and phase=='evidence_collection':
            phase='assessment_draft';phase_transitions.append(dict(phase=phase,after_request=turn+1))
            trace[-1]['response_phase']=phase
        if is_draft:write(f'draft_{len(records):02d}.arguments.txt',call['arguments'],raw=True) # BEFORE validation
        if is_draft and coverage:
            last_issues=[dict(x,category='integrity',assessment_location='/evidence_coverage') for x in coverage]
            entry=dict(draft=len(records),validation_issues=last_issues,decision='integrity_failure',validated=False)
            records.append(entry);write(f'draft_{len(records)-1:02d}.validation.json',entry)
            reason='integrity_failure';break
        if response.get('response_status') not in (None,'completed') or response.get('incomplete_reason') is not None:
            reason='incomplete_response';break
        if len(compact(history+items).encode())>model.config.get('history_bytes',MAX_HISTORY_BYTES):reason='history_limit';break
        history+=items
        if not is_draft:
            if call['name'] not in evidence_names:
                reason='integrity_failure';last_issues=[dict(code='unauthorized_tool',category='authorization',assessment_location='/tool')];trace[-1]['control_issue']=last_issues[0];break
            if drafting:
                reason='tool_unavailable_in_phase';last_issues=[dict(code=reason,category='workflow_control',assessment_location='/tool',phase=phase,
                    retrieval_budget_exhausted=len(results)>=retrieval_budget)];trace[-1]['control_issue']=last_issues[0];break
            if reserved:
                try:matches=query_key(call['name'],strict_json(call['arguments'])) in {query_key(x['tool'],x['arguments']) for x in missing}
                except (ValueError,TypeError):matches=False
                if not matches:
                    reason='required_evidence_budget_reserved';last_issues=[dict(code=reason,category='workflow_control',assessment_location='/tool')]
                    trace[-1]['control_issue']=last_issues[0];break
            operation='evidence_call'
            try:
                result=evidence.call(call['name'],call['arguments'])
                operation='fact_registry_registration'
                rid='R'+str(len(results)+1)
                view=registry.register_result(rid,result,tool_name=call['name'])
            except PermissionError:
                raise # Authorization failures must not become ordinary tool outcomes.
            except Exception as exc:
                from .scientific_review_agent import _adapter_failure_diagnostic
                reason='tool_execution_error' if operation=='evidence_call' else 'fact_registry_error'
                tool_failure=dict(_adapter_failure_diagnostic(exc,operation),code=reason,
                    turn=turn+1,retrieval_attempt=len(results)+1)
                trace[-1]['tool_failure']=tool_failure
                last_issues=[dict(code=reason,category='runtime_failure',assessment_location='/tool')]
                write('tool_error.json',tool_failure)
                break
            results[rid]=result
            catalogs[rid]=dict(tool=call['name'],catalog=view.get('fact_registry'))
            trace[-1]['result']=result
            history.append(dict(type='function_call_output',call_id=call['call_id'],output=compact(view)));continue
        issues=[];payload=None;checked=None
        try:
            payload=strict_json(call['arguments'])
            signature=meaning(payload,registry,results)
            if lock is not None and (any(signature.get(k)!=v for k,v in lock.items() if k!='__bindings')
                    or not {tuple(b) for b in lock['__bindings']} <= {tuple(b) for b in signature['__bindings']}):
                issues=[dict(code='scientific_meaning_changed',assessment_location='/')]
            if lock is None:lock=signature
            _schema(payload,schema['parameters'])
            projected=deepcopy(payload);hypotheses=projected.pop('exploratory_hypotheses')
            evidence.reviewable_hypotheses={h['text'] for h in hypotheses if qualified_hypothesis(h['text'])}
            evidence.reviewable_hypotheses.update(h['text'] for field in ('scientific_inferences','alternative_explanations')
                for h in projected[field] if qualified_hypothesis(h['text']))
            projected['alternative_explanations']+= [dict(text=h['text'],evidence=h['evidence']) for h in hypotheses]
            if not issues:checked,_=_check_assessment(projected,results,evidence,reasoning_enabled=True,fact_registry=registry)
            if checked is not None:
                checked['exploratory_hypotheses']=hypotheses
                review_notes=[dict(category='scientific_review',reason='Qualified interpretation requires human judgement',text=text) for text in sorted(evidence.reviewable_hypotheses)]
                review_notes+=checked.get('scientific_review_issues',[])
                review_notes.append(dict(category='scientific_review',reason='All model interpretations and recommendations remain unverified scientific judgements, including statements not recognized by advisory heuristics.'))
        except (AssessmentValidationError,AssessmentStructureError) as exc:issues.extend(exc.issues)
        except FactReferenceError as exc:issues.append(dict(code=exc.code,assessment_location=exc.location))
        except (ValueError,TypeError,KeyError,IndexError):issues.append(dict(code='invalid_assessment_structure',assessment_location='/'))
        last_payload=payload;last_issues=classify(issues);stop=progress.update(last_issues)
        entry=dict(draft=len(records),validation_issues=last_issues,decision=stop,validated=checked is not None and not issues)
        records.append(entry);write(f'draft_{len(records)-1:02d}.validation.json',entry)
        if entry['validated']:
            try:evidence.recheck()
            except (ValueError,OSError):reason='integrity_failure';last_issues=[dict(code='evidence_changed',category='integrity',assessment_location='/')];break
            final=checked;reason='validated';break
        if stop!='needs_revision':reason=stop;break
        if len(records)>=max_revisions+1:reason='revision_budget_exhausted';break
        feedback=dict(ok=False,issues=[],instruction='Repair only listed engineering defects using inspected evidence. Preserve observations and scientific meaning. No new tool execution.')
        for finding in last_issues[:12]:
            if len(compact(dict(feedback,issues=feedback['issues']+[finding])).encode())>4096:break
            feedback['issues'].append(finding)
        history.append(dict(type='function_call_output',call_id=call['call_id'],output=compact(feedback)))
    lifecycle='ready_for_human_review' if final else 'invalid_evidence' if reason=='integrity_failure' else 'human_review_required' if reason=='human_review_required' else 'needs_revision' if records else 'abstained_no_assessment'
    if final:phase='human_review';phase_transitions.append(dict(phase=phase,after_request=len(trace)))
    outcome=dict(status=lifecycle,stop_reason=reason,scientific_approval=False,execution_eligible=False,
        phase=phase,phase_transitions=phase_transitions,
        budgets=dict(total_model_requests=request_limit,evidence_retrieval_attempts=retrieval_budget,
            maximum_drafts=max_revisions+1,draft_capacity_after_full_retrieval=request_limit-retrieval_budget),
        retrieval_budget_exhausted=len(results)>=retrieval_budget,
        recovery_mode='saved_evidence_new_request' if recover_no_draft else None,
        human_review_required=True,
        final_assessment_submissions=int(final is not None),max_revisions=max_revisions,model_requests=len(trace),
        drafts=records,assessment=final,review_issues=review_notes,unresolved_issues=last_issues,
        best_valid_draft=next((r['draft'] for r in records if r['validated']),None),
        continuation_authorization=researcher_authorization,prior_state=None if resume_from is None else dict(
            path=str(Path(resume_from)/'draft_state.json'),sha256=hashlib.sha256((Path(resume_from)/'draft_state.json').read_bytes()).hexdigest()))
    if tool_failure is not None:
        outcome.update(failure_diagnostic=tool_failure,evidence_retrieval_attempts=len(results)+1)
    if required:
        outcome.update(required_evidence_plan=deepcopy(required),evidence_coverage_issues=required_coverage_issues(required,trace,results,evidence))
    write('agent_trace.json',trace);write('scientific_assessment.json',outcome)
    write('scientific_assessment.md',render_human_review(outcome,last_payload),raw=True)
    write('draft_state.json',dict(sources=evidence.sources,results=results,catalogs=catalogs,meaning_lock=lock,
        last_draft=last_payload,last_issues=last_issues,final_assessment_submissions=outcome['final_assessment_submissions']))
    write('run_record.json',dict(outcome,sources=evidence.sources,model=model.config))
    evidence.reviewable_hypotheses=set()
    evidence.language_triage_enabled=False
    return outcome


def render_human_review(outcome,original_draft):
    """Separate exact verified evidence from unverified model interpretation."""
    assessment=outcome.get('assessment') or {}
    lines=['# Scientific Assessment - Human Review','',
        'Lifecycle: '+outcome['status'],
        'Scientific approval: FALSE. Execution authority: NONE.',
        'Technical evidence verification: '+('PASSED' if assessment else 'NOT VALIDATED'),
        'Model interpretations are not verified scientific conclusions.','',
        '## Verified observational evidence','']
    for fact in assessment.get('observed_facts',[]):
        lines.append('- '+compact(fact))
    # Use original model wording (including Fact-ID tokens), never a rewritten conclusion.
    draft=original_draft if type(original_draft)is dict else {}
    for key,title in [('scientific_inferences','Model scientific interpretations - unverified'),
            ('alternative_explanations','Alternative explanations - unverified'),
            ('exploratory_hypotheses','Exploratory hypotheses - unverified'),
            ('uncertainties','Scientific uncertainties'),('limitations','Limitations'),
            ('missing_evidence','Missing evidence')]:
        lines+=['','## '+title,'']
        for item in draft.get(key,[]):lines.append('- '+(compact(item) if type(item)is dict else item))
    lines+=['','## Nonblocking scientific review notes','']
    lines += ['- '+compact(note) for note in outcome.get('review_issues',[])]
    lines+=['','## Model recommendation - requires researcher decision','',compact(draft.get('recommendation')),
        '','## Unresolved hard-validation findings','',compact(outcome.get('unresolved_issues',[])),
        '','Human scientific acceptance must be recorded separately. No experiment is authorized.']
    return '\n'.join(lines)+'\n'
