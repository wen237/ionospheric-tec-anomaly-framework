"""Fact-ID contracts and narrow policy tests; synthetic JSON only, no frameworks."""
from copy import deepcopy
import socket
from types import SimpleNamespace

import pytest

from src.agent import scientific_review_agent as agent
from src.agent.fact_registry import FactRegistry, FactReferenceError, PROTOCOL, MAX_FACTS_PER_RESULT
from src.agent.scientific_evidence_tools import compact
from src.workflow.space_weather_evidence import metadata


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("Offline Fact Registry test attempted network/model construction")
    monkeypatch.setattr(agent.OpenAIModel,"__init__",forbidden)
    monkeypatch.setattr(socket,"create_connection",forbidden)
    monkeypatch.setattr(socket.socket,"connect",forbidden)


def result(case="synthetic", count=7):
    return dict(ok=True, data=dict(case_id=case,counts=dict(positive=count), cluster_id=0,
        anchor_utc="2011-02-22T13:00:00Z",relative_day=-17,probability=0.125,
        observation_quality="unknown",flag=False,missing=None,
        window=dict(start_utc="2011-02-22T00:00:00Z",end_utc="2011-02-22T23:00:00Z",inclusive_hours=24)),
        sources=[dict(artifact="synthetic.json",sha256="a"*64,size_bytes=123)])


def setup(case="synthetic"):
    results={"R1":result(case)}
    registry=FactRegistry()
    view=registry.register_result("R1",results["R1"],tool_name="get_temporal_summary")
    return registry, results, view


def ref(registry, path, rid="R1"):
    return dict(fact_id=registry.fact_id_for(rid,path))


def token(registry,path,rid="R1"):
    return "[["+registry.fact_id_for(rid,path)+"]]"


def submission(registry):
    p=agent._abstention("Saved evidence requires human review.")
    p["citation_protocol"]=PROTOCOL
    p["observed_facts"]=[ref(registry,"/data/counts/positive")]
    p["scientific_inferences"]=[dict(text="The inspected interval contains "+token(registry,"/data/counts/positive")+" positive observations.",
        evidence=[ref(registry,"/data/counts/positive")])]
    return p


def tools():return SimpleNamespace(mode="pre_spatial",status={},case_config=None,case_adapter=False)


def codes(p,registry,results):
    with pytest.raises(agent.AssessmentValidationError) as raised:
        agent._check_assessment(p,results,tools(),fact_registry=registry)
    return {i["code"] for i in raised.value.issues}


@pytest.mark.parametrize("case",["synthetic_afghanistan","synthetic_tohoku"])
def test_deterministic_exact_typed_and_case_bound_registry(case):
    reg,results,view=setup(case)
    other=FactRegistry(); assert other.register_result("R1",deepcopy(results["R1"]),tool_name="get_temporal_summary")==view
    assert view["data"]==results["R1"]["data"] and len(compact(view).encode())<=24576
    for path,value,kind in [("/data/counts/positive",7,"integer"),("/data/probability",0.125,"number"),
        ("/data/anchor_utc","2011-02-22T13:00:00Z","string"),("/data/flag",False,"boolean"),
        ("/data/missing",None,"null"),("/data/observation_quality","unknown","string")]:
        fact=reg.resolve(reg.fact_id_for("R1",path),results)
        assert type(fact["value"]) is type(value) and fact["value"]==value and fact["value_type"]==kind
        assert fact["origin"]["case_id"]==case and fact["origin"]["tool"]=="get_temporal_summary"
        assert fact["origin"]["sources"]==results["R1"]["sources"]
    assert reg.resolve(reg.fact_id_for("R1","/data/window"),results)["value"]==results["R1"]["data"]["window"]


def test_unknown_fabricated_stale_and_uninspected_ids_fail_closed():
    reg,results,_=setup()
    old_id=reg.fact_id_for("R1","/data/counts/positive")
    for bad in ("R8:fake:01",old_id+"typo",None):
        with pytest.raises(FactReferenceError):reg.resolve(bad,results)
    changed=deepcopy(results);changed["R1"]["data"]["counts"]["positive"]=8
    with pytest.raises(FactReferenceError,match="stale"):reg.resolve(old_id,changed)
    fresh=FactRegistry();fresh.register_result("R1",changed["R1"],tool_name="get_temporal_summary")
    with pytest.raises(FactReferenceError):fresh.resolve(old_id,changed)
    empty=FactRegistry()
    with pytest.raises(FactReferenceError):empty.resolve(old_id,results)
    empty.register_result("R1",dict(ok=False,error="evidence_unavailable"),tool_name="get_temporal_summary")
    with pytest.raises(FactReferenceError):empty.fact_id_for("R1","/data/counts/positive")
    with pytest.raises(FactReferenceError):empty.register_result("R1",results["R1"],tool_name="get_temporal_summary")


def test_exact_numerical_cluster_date_count_and_statistical_templates():
    reg,results,_=setup()
    p=submission(reg)
    p["scientific_inferences"][0]["text"]=("Cluster "+token(reg,"/data/cluster_id")+" has Day "+token(reg,"/data/relative_day")+
        " anchor "+token(reg,"/data/anchor_utc")+", count "+token(reg,"/data/counts/positive")+" and probability "+token(reg,"/data/probability")+".")
    checked,flags=agent._check_assessment(p,results,tools(),fact_registry=reg)
    assert flags==[]
    assert checked["observed_facts"][0]["value"]==7
    assert checked["scientific_inferences"][0]["text"]=="Cluster 0 has Day -17 anchor 2011-02-22T13:00:00Z, count 7 and probability 0.125."
    bindings=checked["fact_resolution"]["numerical_bindings"]["/scientific_inferences/0/text"]
    assert len(bindings)==5 and all(b["result_id"]=="R1" for b in bindings)
    assert p["scientific_inferences"][0]["text"].count("[[")==5


@pytest.mark.parametrize("text",["There are 999 positives.","Anchor 2011-02-23T13:00:00Z.","The probability is 0.5."])
def test_unbound_or_mismatched_values_cannot_borrow_an_unrelated_fact(text):
    reg,results,_=setup();p=submission(reg)
    p["scientific_inferences"][0]["text"]=text
    assert "unchecked_numerical_narrative" in codes(p,reg,results)


@pytest.mark.parametrize("form",["join","minus","decimal","multiply","unknown","malformed","structured"])
def test_numeric_composition_and_invalid_tokens_are_rejected(form):
    reg,results,_=setup();p=submission(reg);n=token(reg,"/data/counts/positive")
    text={"join":n+n,"minus":"-"+n,"decimal":n+"."+n,"multiply":n+"*"+n,
        "unknown":"[[R8:fake:01]]","malformed":"[[not a valid ID]]","structured":token(reg,"/data/window")}[form]
    p["scientific_inferences"][0]["text"]=text
    assert codes(p,reg,results)


def test_model_cannot_submit_pointers_or_override_resolved_values():
    reg,results,_=setup();p=submission(reg)
    p["observed_facts"][0]["value_json"]="999"
    with pytest.raises(ValueError):agent._check_assessment(p,results,tools(),fact_registry=reg)
    legacy=agent._abstention("Legacy qualitative review.")
    legacy["observed_facts"]=[dict(result_id="R1",pointer="/data/counts/positive",value_json="7")]
    assert agent._check_assessment(legacy,results,tools())[0]["observed_facts"][0]["value"]==7
    assert "fact_citation_protocol_required" in codes(legacy,reg,results)
    schema=compact(agent._submission_tool("pre_spatial",reasoning_enabled=True,citation_protocol=PROTOCOL))
    assert '"pointer"' not in schema and '"value_json"' not in schema and '"fact_id"' in schema


def test_strict_escaping_and_large_arrays_are_bounded():
    result_data=dict(ok=True,data={"a/b~c":False,"big":[dict(count=i) for i in range(1000)]})
    reg=FactRegistry();view=reg.register_result("R1",result_data,tool_name="synthetic")
    fid=reg.fact_id_for("R1","/data/a~1b~0c")
    assert reg.resolve(fid,{"R1":result_data})["value"] is False
    assert len(reg.snapshot()["facts"])<=MAX_FACTS_PER_RESULT and len(compact(view).encode())<=24576
    assert view["fact_registry"]["truncated"] is True
    with pytest.raises(FactReferenceError):reg.fact_id_for("R1","/data/big/999/count")


def test_resolution_cannot_expand_structured_facts_beyond_history_bound():
    data={"pad":"x"*4800}
    for _ in range(12):data={"nested":data}
    results={"R1":dict(ok=True,data=data)}
    reg=FactRegistry();reg.register_result("R1",results["R1"],tool_name="bounded_structure")
    refs=[ref(reg,"/data"+"/nested"*i) for i in range(1,13)]
    p=agent._abstention("Bounded structured review.")
    p.update(citation_protocol=PROTOCOL,observed_facts=refs+refs)
    assert "fact_resolution_output_limit" in codes(p,reg,results)
    assert len(p["observed_facts"])==24  # No silent truncation or repaired values.


def test_overlong_source_pointers_are_not_published_as_fact_ids():
    data={"x"*300:7,"short":9}
    reg=FactRegistry();view=reg.register_result("R1",dict(ok=True,data=data),tool_name="synthetic")
    assert view["fact_registry"]["truncated"]
    with pytest.raises(FactReferenceError):reg.fact_id_for("R1","/data/"+"x"*300)


def test_fact_ids_cannot_alias_other_paths_when_catalog_budget_changes():
    r=dict(ok=True,data={"a"+"x"*180:{"nested":"x"*100},"z":9})
    full=FactRegistry();complete=full.register_result("R1",r,tool_name="synthetic")
    # Smaller views can skip an expensive early record, but never recycle codes.
    limit=len(compact(r).encode())+200
    partial=FactRegistry();partial.register_result("R1",r,tool_name="synthetic",maximum_bytes=limit)
    assert 0<len(partial.snapshot()["facts"])<len(full.snapshot()["facts"])
    full_index={f["fact_id"]:f["pointer"] for f in full.snapshot()["facts"]}
    for f in partial.snapshot()["facts"]:
        assert full_index[f["fact_id"]]==f["pointer"]
    for key in set(full_index)-{f["fact_id"] for f in partial.snapshot()["facts"]}:
        with pytest.raises(FactReferenceError):partial.resolve(key,{"R1":r})
    empty=FactRegistry();empty_view=empty.register_result("R1",dict(ok=True,data={}),tool_name="empty")
    assert empty_view["fact_registry"]["tree"]=={} and empty.snapshot()["facts"]==[]


def test_repeated_parent_counts_are_exact_but_never_independent_or_added():
    reg=FactRegistry();results={}
    data=dict(record_type="native_temporal_window_page",parent_id="same-native-parent",
        parent=dict(source=dict(artifact="saved_A.json",sha256="a"*64,size_bytes=100),counts=dict(positive=91)))
    for rid in ("R1","R2"):
        results[rid]=dict(ok=True,data=deepcopy(data))
        reg.register_result(rid,results[rid],tool_name="inspect_temporal_window_page")
    p=agent._abstention("Repeated metadata require review.");p["citation_protocol"]=PROTOCOL
    p["observed_facts"]=[ref(reg,"/data/parent/counts/positive",rid) for rid in results]
    checked,_=agent._check_assessment(p,results,tools(),fact_registry=reg)
    assert [f["value"] for f in checked["observed_facts"]]==[91,91]
    assert len(checked["fact_resolution"]["repeated_parent_groups"])==1
    assert checked["fact_resolution"]["repeated_parent_groups"][0]["counts_not_additive"]
    p["scientific_inferences"]=[dict(text="The combined total is "+token(reg,"/data/parent/counts/positive","R1")+" and "+token(reg,"/data/parent/counts/positive","R2")+".",evidence=p["observed_facts"])]
    assert "repeated_parent_metadata_aggregation" in codes(p,reg,results)
    p["scientific_inferences"][0]["text"]="The positive count is 182."
    assert "unchecked_numerical_narrative" in codes(p,reg,results)


@pytest.mark.parametrize("text",[
    "Do not treat descriptive distances as validated EPZ results.",
    "This supports a candidate, not a claim that it has a unique seismogenic cause.",
    "More evidence is needed to distinguish seismic from geomagnetic or other causes.",
    "Possible seismic and geomagnetic contributions warrant investigation."])
def test_narrow_limitations_and_qualified_contributions_pass(text):
    reg,results,_=setup();p=submission(reg);p["scientific_inferences"][0]["text"]=text
    agent._check_assessment(p,results,tools(),fact_registry=reg)


@pytest.mark.parametrize("text",[
    "Do not treat distances as validated EPZ results; the EPZ is validated.",
    "Do not treat distances as validated EPZ results, but the EPZ contains the grid.",
    "It is not true that we do not treat distances as validated EPZ results.",
    "This is not a claim of a unique seismogenic cause; the evidence proves causality.",
    "It is not true that this is not a claim of a unique seismogenic cause.",
    "Distinguish seismic from geomagnetic or other causes, but this pattern predicts earthquakes.",
    "The earthquake causes this TEC pattern.","Framework D passed.","The anomaly is a precursor."])
def test_interpretive_epz_causal_and_prediction_claims_are_advisory(text):
    reg,results,_=setup();p=submission(reg);p['scientific_inferences'][0]['text']=text
    if text=='Framework D passed.':
        assert codes(p,reg,results)=={'unexecuted_spatial_verification_claim'}
        return
    checked,flags=agent._check_assessment(p,results,tools(),fact_registry=reg)
    assert flags==[] and checked['scientific_inferences'][0]['text']==text
    assert checked['scientific_review_issues']


class JsonEvidence:
    mode="pre_spatial";case_adapter=False;bundle=None;case_config=None;status={};sources={};reasoning_bindings={}
    def tool_definitions(self):return[]
    def call(self,name,args):return result()
    def recheck(self):pass


def test_shared_loop_publishes_fact_schema_and_accepts_one_exact_submission():
    def model(history,specs):
        outputs=[agent.strict_json(h["output"]) for h in history if h.get("type")=="function_call_output"]
        if not outputs:
            submit=next(s for s in specs if s["name"]=="submit_assessment")
            assert "citation_protocol" in submit["parameters"]["properties"]
            return[dict(name="get_temporal_summary",arguments="{}",call_id="one")]
        # A model selects a code actually present in the returned tree.
        v=outputs[0];node=v["fact_registry"]["tree"]["counts"][1]["positive"]
        fid=v["fact_registry"]["prefix"]+":"+node
        p=agent._abstention("Review the selected evidence.");p.update(citation_protocol=PROTOCOL,observed_facts=[dict(fact_id=fid)])
        return[dict(name="submit_assessment",arguments=compact(p),call_id="submit")]
    run=agent.run_agent(agent.FakeModel(model),JsonEvidence(),"Review synthetic evidence.",citation_protocol=PROTOCOL)
    assert run["status"]=="submitted_for_researcher_review" and not run["flags"]
    assert run["budgets"]["assessment_submissions"]==1 and len(run["trace"])==2
    assert run["assessment"]["observed_facts"][0]["value"]==7
    assert run["trace"][0]["calls"][0]["delivered_to_model"] is True


def test_fact_loop_does_not_retry_or_keep_unpublished_ids(monkeypatch):
    def model(history,specs):return[dict(name="get_temporal_summary",arguments="{}",call_id="one")]
    evidence=JsonEvidence()
    evidence.call=lambda name,args:dict(ok=True,data={str(i):"x"*100 for i in range(90)})
    monkeypatch.setattr(agent,"MAX_HISTORY_BYTES",12000)
    run=agent.run_agent(agent.FakeModel(model),evidence,"Review synthetic evidence.",citation_protocol=PROTOCOL)
    assert "history_limit" in run["flags"] and len(run["trace"])==1
    assert run["fact_registry"]["facts"]==[] and run["evidence_actually_inspected"]==[]
    with pytest.raises(ValueError):
        agent.run_agent(agent.FakeModel([]),JsonEvidence(),"No retry.",citation_protocol=PROTOCOL,max_assessment_submissions=2)


def test_live_mode_defaults_to_fact_ids_and_cannot_request_legacy():
    model=agent.FakeModel([]);model.config["live"]=True  # Offline adapter only.
    with pytest.raises(ValueError,match="Fact Registry"):
        agent.run_agent(model,JsonEvidence(),"No live call.",citation_protocol="legacy_json_pointer")


def test_one_invalid_fact_submission_cannot_trigger_another_model_turn():
    bad=agent._abstention("Review only.")
    bad.update(citation_protocol=PROTOCOL,observed_facts=[dict(fact_id="R8:uninspected:01")])
    model=agent.FakeModel([[dict(name="submit_assessment",arguments=compact(bad),call_id="bad")],
        [dict(name="submit_assessment",arguments=compact(bad),call_id="unused")]])
    run=agent.run_agent(model,JsonEvidence(),"One submission only.",citation_protocol=PROTOCOL)
    assert len(run["trace"])==1 and run["status"]=="rejected_assessment"
    assert run["flags"]==["unknown_or_uninspected_fact_id"]
    assert run["trace"][0]["calls"][0]["result"]["error"]["resubmission_allowed"] is False


def test_registered_window_cannot_bypass_native_inspection_requirement():
    reg,results,_=setup();p=submission(reg)
    p["recommendation"].update(action="propose_follow_up",evidence=p["observed_facts"])
    p["follow_up_experiments"]=[dict(scientific_question="Should the interval be investigated?",
        supporting_evidence=p["observed_facts"],reason_for_investigation="Review saved observations before selection.",
        experiment_type="spatial_window_investigation",proposed_experiment="Ask for researcher review.",
        proposed_windows=[ref(reg,"/data/window")],evaluation_criteria=["Check spatial consistency."],
        scientific_limitations=["No spatial result is available."],human_approval_required=True,execution_eligible=False)]
    with pytest.raises(agent.AssessmentValidationError) as error:
        agent._check_assessment(p,results,tools(),fact_registry=reg,reasoning_enabled=True)
    assert "spatial_proposal_requires_native_temporal_evidence" in {i["code"] for i in error.value.issues}
    p["follow_up_experiments"][0]["proposed_windows"]=[ref(reg,"/data/counts/positive")]
    with pytest.raises(agent.AssessmentValidationError) as error:
        agent._check_assessment(p,results,tools(),fact_registry=reg,reasoning_enabled=True)
    assert error.value.issues[0]["code"]=="invalid_window_fact"


def test_fact_post_spatial_identification_retains_method_and_check_guards():
    results={"R1":dict(ok=True,data=dict(analysis={},counts=dict(positive=7))),
        "R2":dict(ok=True,data=dict(anchors=[],population_baseline={})),
        "R3":dict(ok=True,data=dict(experiment="A",peaks={},published_check=dict(criteria_satisfied=True))),
        "R4":dict(ok=True,data=dict(record_type="case_epz_diagnostic",experiments={},physical_influence_boundary_validated=False))}
    reg=FactRegistry()
    for rid,r in results.items():reg.register_result(rid,r,tool_name="saved_post_context")
    evidence=[ref(reg,path,rid) for rid,path in (("R1","/data/counts/positive"),("R2","/data/anchors"),
        ("R3","/data/published_check/criteria_satisfied"),("R4","/data/physical_influence_boundary_validated"))]
    p=agent._abstention("Review the published-framework interpretation.")
    p.update(citation_protocol=PROTOCOL,observed_facts=[evidence[0]],scientific_inferences=[dict(
        text="A PEIA has been identified under the published framework.",evidence=evidence)])
    post=SimpleNamespace(mode="post_spatial",status=dict(spatial="validated_snapshot",epz_diagnostic="validated_snapshot"),case_config=None)
    agent._check_assessment(p,results,post,fact_registry=reg)
    p["scientific_inferences"][0]["text"]="A PEIA has been identified."
    checked,flags=agent._check_assessment(p,results,post,fact_registry=reg)
    assert not flags and checked['scientific_review_issues']
    p["scientific_inferences"][0]["text"]="A PEIA has been identified under the published framework."
    false_results=deepcopy(results);false_results["R3"]["data"]["published_check"]["criteria_satisfied"]=False
    false_registry=FactRegistry()
    for rid,r in false_results.items():false_registry.register_result(rid,r,tool_name="saved_post_context")
    p["observed_facts"]=[ref(false_registry,"/data/counts/positive")]
    p["scientific_inferences"][0]["evidence"]=[ref(false_registry,path,rid) for rid,path in (("R1","/data/counts/positive"),
        ("R2","/data/anchors"),("R3","/data/published_check/criteria_satisfied"),("R4","/data/physical_influence_boundary_validated"))]
    with pytest.raises(agent.AssessmentValidationError) as error:
        agent._check_assessment(p,false_results,post,fact_registry=false_registry)
    assert error.value.issues[0]["code"]=="framework_claim_contradicts_cited_check"


def test_saved_fact_assessments_round_trip_without_guessing_catalogs(tmp_path):
    from examples.review_saved_agent_submission import inspect_submission
    def model(history,specs):
        outputs=[agent.strict_json(h["output"]) for h in history if h.get("type")=="function_call_output"]
        if not outputs:return[dict(name="get_temporal_summary",arguments="{}",call_id="one")]
        view=outputs[0];code=view["fact_registry"]["tree"]["counts"][1]["positive"]
        p=agent._abstention("Review the selected source.")
        p.update(citation_protocol=PROTOCOL,observed_facts=[dict(fact_id=view["fact_registry"]["prefix"]+":"+code)])
        return[dict(name="submit_assessment",arguments=compact(p),call_id="submit")]
    e=JsonEvidence();e.root=tmp_path;e.epz_binding=None
    run=agent.run_agent(agent.FakeModel(model),e,"Review synthetic evidence.",citation_protocol=PROTOCOL)
    path=agent.save_run(tmp_path/"saved",run,e)
    reviewed=inspect_submission(path)
    assert reviewed["accepted_by_current_validator"] and reviewed["citation_protocol"]==PROTOCOL
    trace=agent.strict_json((path/"agent_trace.json").read_bytes())
    trace[0]["calls"][0]["fact_catalog"]["prefix"]="fabricated"
    (path/"agent_trace.json").write_text(compact(trace),encoding="utf-8")
    record=agent.strict_json((path/"run_record.json").read_bytes())
    record["artifacts"]["agent_trace.json"]=metadata((path/"agent_trace.json").read_bytes())
    (path/"run_record.json").write_text(compact(record),encoding="utf-8")
    with pytest.raises(ValueError,match="catalog differs"):
        inspect_submission(path)
