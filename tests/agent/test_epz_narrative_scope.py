"""Portable scope boundaries; synthetic values only, no provider or detector."""
import re
import pytest
from src.agent.scientific_semantics import narrative_issues

@pytest.mark.parametrize('sentence,rejected',[
    ('The legacy EPZ mean is {v}%, and its maximum matches the global positive maximum, supporting peak inclusion in that mask.',False),
    ('The EPZ mean is {v}%; the global mean is 51%.',False),
    ('The EPZ mean is {v}% compared with the global mean of 51%.',False),
    ('The EPZ mean is {v}%, global positive maximum is 90%.',False),
    ('The EPZ mean is {v}%. Global positive maximum is 90%.',False),
    ('The global mean is 51%, whereas the EPZ mean is {v}%.',False),
    ('Global mean 51%, EPZ mean {v}%, and the global peak differs.',False),
    ('Global map total is {v} occurrences.',True),
    ('The whole map total is {v} occurrences.',True),
    ('The entire map mean is {v}%.',True),
    ('The EPZ mean used as the global mean is {v}%.',True),
    ('The EPZ mean is {v}%, representing the global mean.',True),
    ('The local metric is {v}%, and this represents global coverage.',True),
    ('The regional metric {v}% represents the whole map.',True),
    ('The global mean computed from EPZ is {v}%.',True),
    ('The whole map total calculated using local EPZ is {v}.',True),
])
def test_scope_qualifiers_are_bound_to_one_metric(sentence,rejected):
    text=sentence.format(v='61.75');start=text.index('61.75')
    pointer='/data/experiments/A/positive/unweighted_mean_ratio_percent'
    data=dict(record_type='case_epz_diagnostic',experiments=dict(A=dict(positive=dict(unweighted_mean_ratio_percent=61.75))))
    bindings=[dict(start=start,end=start+5,pointer=pointer,fact_id='synthetic_epz',result_id='R1')]
    issues=narrative_issues(text,bindings,{'R1':dict(data=data)},'/text')
    assert bool(issues)==rejected
    if rejected:assert issues[0]['reason']=='epz_as_global_total'

def test_previous_global_binding_does_not_label_next_epz_value():
    text='Global mean 50.25%, EPZ mean 61.75%, and its maximum matches the global peak.'
    global_start=text.index('50.25');epz_start=text.index('61.75')
    pointer='/data/experiments/A/positive/unweighted_mean_ratio_percent'
    epz=dict(start=epz_start,end=epz_start+5,pointer=pointer,fact_id='epz',result_id='R1')
    glob=dict(start=global_start,end=global_start+5,pointer=pointer,fact_id='global',result_id='R2')
    results={'R1':dict(data=dict(record_type='case_epz_diagnostic',experiments={})),
             'R2':dict(data=dict(candidate_region={},experiments={}))}
    assert not narrative_issues(text,[glob,epz],results,'/text')
