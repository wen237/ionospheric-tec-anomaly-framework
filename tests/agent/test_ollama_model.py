"""Native Chat contract checks. Every response and HTTP connection is mocked."""
from copy import deepcopy
import json
import socket

import pytest

from src.agent import ollama_model as adapter
from src.agent.ollama_model import OllamaModel, OllamaAdapterError
from src.agent.scientific_evidence_tools import definitions, compact
from src.agent.scientific_review_agent import _abstention, _submission_tool
from src.agent.reviewable_assessment import run_reviewable_agent
from tests.agent.test_reviewable_assessment import Evidence


MODEL = "qwen3:14b"
HISTORY = [dict(role="system", content="Read-only; human review required."),
           dict(role="user", content="Review inspected evidence.")]
TOOLS = definitions("pre_spatial")
NAME = TOOLS[0]["name"]


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Network forbidden in mocked verification")
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)


def response(name=NAME, arguments=None, content=""):
    return dict(model=MODEL, done=True, done_reason="stop", prompt_eval_count=100,
                eval_count=20, message=dict(role="assistant", content=content,
                tool_calls=[dict(function=dict(name=name, arguments={} if arguments is None else arguments))]))


def native_response(call_id, **kwargs):
    value = response(**kwargs)
    value["message"]["tool_calls"][0]["id"] = call_id
    return value


def replay_history(result, output='{"synthetic":true}'):
    return deepcopy(HISTORY) + result["assistant_items"] + [dict(type="function_call_output",
        call_id=result["calls"][0]["call_id"], output=output)]


def test_captured_llm01c2_native_response_and_round_trip():
    # Exact captured response shape/values; inline synthetic fixture, no local
    # runtime, original evidence or private artifact dependency.
    captured = b'{"model":"qwen3:14b","created_at":"2026-12-15T08:28:00.7309566Z","message":{"role":"assistant","content":"","tool_calls":[{"id":"call_k6de7mgs","function":{"index":0,"name":"synthetic_add","arguments":{"left":17,"right":25}}}]},"done":true,"done_reason":"stop","total_duration":4053415800,"load_duration":3368793800,"prompt_eval_count":242,"prompt_eval_cached_count":0,"prompt_eval_duration":256750999,"eval_count":29,"eval_duration":424429000}'
    tool = dict(type="function", name="synthetic_add", strict=True, parameters=dict(type="object",
        properties=dict(left=dict(type="integer", enum=[17]), right=dict(type="integer", enum=[25])),
        required=["left", "right"], additionalProperties=False))
    transport = Transport(captured, native_response("next_native", name=NAME))
    model = OllamaModel(MODEL, transport=transport, num_ctx=8192, num_predict=256, timeout_seconds=180)
    first = model.respond(HISTORY, [tool])
    assert first["calls"] == [dict(name="synthetic_add", arguments='{"left":17,"right":25}', call_id="call_k6de7mgs")]
    assert first["usage"] == dict(prompt_eval_count=242, eval_count=29)
    assert first["response_status"] == "completed" and first["incomplete_reason"] is None
    output = '{"sum":42,"synthetic_only":true}'
    history = replay_history(first, output) + [dict(role="system", content="Next synthetic step.")]
    before = deepcopy(history)
    second = model.respond(history, TOOLS)
    messages = transport.requests[-1]["body"]["messages"]
    assert messages == HISTORY + [dict(role="assistant", content="", tool_calls=[dict(id="call_k6de7mgs",
        function=dict(name="synthetic_add", arguments=dict(left=17, right=25)))]),
        dict(role="tool", tool_name="synthetic_add", tool_call_id="call_k6de7mgs", content=output), history[-1]]
    assert second["calls"][0]["call_id"] == "next_native" and history == before


@pytest.mark.parametrize("call_id", ["", " ", "x" * 129, None, True, 12, 1.2, [], {}],
                         ids=["empty", "blank", "oversized", "null", "bool", "int", "float", "list", "object"])
def test_invalid_native_ids_fail_without_fallback_or_retry(call_id):
    transport = Transport(native_response(call_id))
    model = OllamaModel(MODEL, transport=transport)
    with pytest.raises(OllamaAdapterError, match="invalid_native_call_id"):
        model.respond(HISTORY, TOOLS)
    assert len(transport.requests) == 1


def test_maximum_length_native_id_preserved():
    value = OllamaModel(MODEL, transport=Transport(native_response("i" * 128))).respond(HISTORY, TOOLS)
    assert value["calls"][0]["call_id"] == "i" * 128


@pytest.mark.parametrize("full_history", [False, True])
def test_native_id_reuse_rejected_even_if_caller_omits_prior_history(full_history):
    transport = Transport(native_response("native"), native_response("native"))
    model = OllamaModel(MODEL, transport=transport)
    first = model.respond(HISTORY, TOOLS)
    with pytest.raises(OllamaAdapterError, match="call_id_collision"):
        model.respond(replay_history(first) if full_history else HISTORY, TOOLS)
    assert len(transport.requests) == 2


def test_observed_history_ids_reserved_after_history_is_omitted():
    history = HISTORY + [dict(type="function_call", name=NAME, arguments="{}", call_id="prior"),
                         dict(type="function_call_output", call_id="prior", output="unchanged")]
    transport = Transport(response(), native_response("prior"))
    model = OllamaModel(MODEL, transport=transport)
    model.respond(history, TOOLS)
    with pytest.raises(OllamaAdapterError, match="call_id_collision"):
        model.respond(HISTORY, TOOLS)


@pytest.mark.parametrize("native_first", [False, True])
def test_mixed_native_generated_collisions_fail_closed(native_first):
    transport = Transport()
    model = OllamaModel(MODEL, transport=transport)
    model._session = "fixed"
    # Sequence advances once for each candidate response, including native IDs.
    collision = "ollama_fixed_2" if native_first else "ollama_fixed_1"
    transport.responses = iter([native_response(collision), response()] if native_first
                               else [response(), native_response(collision)])
    model.respond(HISTORY, TOOLS)
    with pytest.raises(OllamaAdapterError, match="call_id_collision"):
        model.respond(HISTORY, TOOLS)
    assert len(transport.requests) == 2


def test_generated_id_collision_with_supplied_history_rejected():
    model = OllamaModel(MODEL, transport=Transport())
    model._session = "fixed"
    history = HISTORY + [dict(type="function_call", name=NAME, arguments="{}", call_id="ollama_fixed_1"),
                         dict(type="function_call_output", call_id="ollama_fixed_1", output="unchanged")]
    with pytest.raises(OllamaAdapterError, match="call_id_collision"):
        model.respond(history, TOOLS)


def test_native_then_missing_id_fallback_and_generated_history_roundtrip():
    transport = Transport(native_response("native"), response(), response())
    model = OllamaModel(MODEL, transport=transport)
    first = model.respond(HISTORY, TOOLS)
    second = model.respond(replay_history(first), TOOLS)
    third = model.respond(replay_history(second), TOOLS)
    ids = [item["calls"][0]["call_id"] for item in (first, second, third)]
    assert ids[0] == "native" and len(set(ids)) == 3
    assert all(value.startswith("ollama_") for value in ids[1:])
    messages = transport.requests[-1]["body"]["messages"]
    assert messages[-2]["tool_calls"][0]["id"] == ids[1]
    assert messages[-1]["tool_call_id"] == ids[1]


@pytest.mark.parametrize("defect", ["mismatch", "duplicate_result", "missing_result", "reused_call"])
def test_native_history_id_defects_rejected_before_transport(defect):
    transport = Transport(native_response("native"))
    model = OllamaModel(MODEL, transport=transport)
    first = model.respond(HISTORY, TOOLS)
    history = replay_history(first)
    if defect == "mismatch": history[-1]["call_id"] = "wrong"
    if defect == "duplicate_result": history.append(deepcopy(history[-1]))
    if defect == "missing_result": history.pop()
    if defect == "reused_call": history += deepcopy(first["assistant_items"])
    with pytest.raises(OllamaAdapterError):
        model.respond(history, TOOLS)
    assert len(transport.requests) == 1


def test_duplicate_native_calls_still_rejected_by_exact_one_contract():
    value = native_response("duplicate")
    value["message"]["tool_calls"] *= 2
    with pytest.raises(OllamaAdapterError, match="exactly_one"):
        OllamaModel(MODEL, transport=Transport(value)).respond(HISTORY, TOOLS)


class Transport:
    def __init__(self, *responses):
        self.responses = iter(responses or [response()])
        self.requests = []

    def __call__(self, endpoint, body, timeout, cap):
        self.requests.append(dict(endpoint=endpoint, body=json.loads(body), timeout=timeout, cap=cap))
        value = next(self.responses)
        if isinstance(value, Exception):
            raise value
        return value if type(value) is bytes else compact(value).encode()


def test_single_call_and_provenance():
    transport = Transport()
    model = OllamaModel(MODEL, transport=transport, model_digest="sha256:" + "a" * 64,
                        runtime_version="0.40.22")
    result = model.respond(HISTORY, TOOLS)
    assert result["calls"][0]["name"] == NAME
    assert result["calls"][0]["arguments"] == "{}"
    assert result["response_status"] == "completed" and result["incomplete_reason"] is None
    assert result["usage"] == dict(prompt_eval_count=100, eval_count=20)
    assert result["model"] == MODEL and result["response_id"] is None
    assert model.config["provider"] == "ollama" and model.config["inference_location"] == "local"
    assert model.config["live"] is False and model.config["max_retries"] == 0
    assert model.config["provenance_verification"] == "unverified_declarations"
    assert not model.config["scientific_approval"] and not model.config["execution_eligible"]
    request = transport.requests[0]["body"]
    assert request["think"] is False and request["stream"] is False
    assert request["options"] == dict(num_ctx=65536, num_predict=4096)
    assert "tool_choice" not in request and "reasoning" not in request


@pytest.mark.parametrize("draft", [False, True])
def test_schema_preservation(draft):
    tools = TOOLS + [_submission_tool("pre_spatial", reasoning_enabled=True,
                                    citation_protocol="fact_registry_v1")] if draft else TOOLS
    before = deepcopy(tools)
    transport = Transport()
    OllamaModel(MODEL, transport=transport).respond(HISTORY, tools)
    for original, native in zip(tools, transport.requests[0]["body"]["tools"]):
        assert native == dict(type="function", function={k: original[k]
                              for k in ("name", "description", "parameters") if k in original})
    assert tools == before


def test_typed_arguments_exact_json_and_multiturn_replay():
    arguments = dict(integer=7, decimal=-2.5, flag=True, nothing=None,
                     array=[1, "UTC", False], nested=dict(text="科學\nquoted \"text\""))
    transport = Transport(response(arguments=arguments, content="Inspect evidence."), response(), response())
    model = OllamaModel(MODEL, transport=transport)
    first = model.respond(HISTORY, TOOLS)
    assert first["calls"][0]["arguments"] == compact(arguments)
    call_id = first["calls"][0]["call_id"]
    evidence = compact(dict(data=dict(count=7), fact_registry=dict(prefix="R1:pinned"), sources=["sha256:pinned"]))
    history = deepcopy(HISTORY) + first["assistant_items"] + [dict(type="function_call_output", call_id=call_id, output=evidence)]
    history += [dict(role="system", content="Draft phase; no more retrieval.")]
    before = deepcopy(history)
    second = model.respond(history, TOOLS)
    messages = transport.requests[1]["body"]["messages"]
    assert messages[:2] == HISTORY
    assert messages[2] == dict(role="assistant", content="Inspect evidence.",
                               tool_calls=[dict(id=call_id, function=dict(name=NAME, arguments=arguments))])
    assert messages[3] == dict(role="tool", tool_name=NAME, tool_call_id=call_id, content=evidence)
    assert messages[4] == history[-1] and history == before
    third = model.respond(HISTORY, TOOLS)
    ids = [r["calls"][0]["call_id"] for r in (first, second, third)]
    assert len(set(ids)) == 3 and all(len(i) <= 128 for i in ids)
    assert first["assistant_items"][1]["call_id"] == call_id
    other = OllamaModel(MODEL, transport=Transport()).respond(HISTORY, TOOLS)
    assert other["calls"][0]["call_id"] not in ids


def test_documented_native_type_and_single_call_index():
    value = response()
    value["message"]["tool_calls"][0].update(type="function")
    value["message"]["tool_calls"][0]["function"]["index"] = 0
    value["prompt_eval_cached_count"] = 50
    assert OllamaModel(MODEL, transport=Transport(value)).respond(HISTORY, TOOLS)["calls"][0]["name"] == NAME


@pytest.mark.parametrize("index", [True, -1, 1, "0", None])
def test_invalid_native_call_index(index):
    value = response()
    value["message"]["tool_calls"][0]["function"]["index"] = index
    with pytest.raises(OllamaAdapterError, match="invalid_native_function"):
        OllamaModel(MODEL, transport=Transport(value)).respond(HISTORY, TOOLS)


@pytest.mark.parametrize("edit", [lambda ts: ts.append(deepcopy(ts[0])),
    lambda ts: ts[0].update(type="custom"), lambda ts: ts[0].update(parameters={}),
    lambda ts: ts[0].update(unknown="discard me")])
def test_unsupported_or_duplicate_tools_rejected(edit):
    transport = Transport()
    tools = deepcopy(TOOLS)
    edit(tools)
    with pytest.raises(OllamaAdapterError, match="invalid_tools"):
        OllamaModel(MODEL, transport=transport).respond(HISTORY, tools)
    assert not transport.requests


@pytest.mark.parametrize("calls", [None, [], [dict(function=dict(name=NAME, arguments={}))] * 2])
def test_missing_and_multiple_calls(calls):
    value = response()
    value["message"]["tool_calls"] = calls
    with pytest.raises(OllamaAdapterError, match="exactly_one"):
        OllamaModel(MODEL, transport=Transport(value)).respond(HISTORY, TOOLS)


@pytest.mark.parametrize("edit,code", [
    (lambda r: r.update(done=False), "invalid_completion"),
    (lambda r: r.pop("done"), "invalid_completion"),
    (lambda r: r.update(done=1), "invalid_completion"),
    (lambda r: r.update(done_reason="length"), "invalid_completion"),
    (lambda r: r.update(done_reason="unknown"), "invalid_completion"),
    (lambda r: r.pop("done_reason"), "invalid_completion"),
    (lambda r: r.update(error="private payload"), "unknown_response"),
    (lambda r: r.update(model="cloud-model"), "model_mismatch"),
    (lambda r: r.update(eval_count=True), "invalid_usage"),
    (lambda r: r.update(prompt_eval_count=-1), "invalid_usage"),
    (lambda r: r.update(prompt_eval_count=65536), "context_or_output_limit"),
    (lambda r: r.update(eval_count=4097), "context_or_output_limit"),
    (lambda r: r["message"].update(thinking="hidden reasoning"), "invalid_message"),
    (lambda r: r["message"].update(images=["data"]), "invalid_message"),
    (lambda r: r["message"].update(role="user"), "invalid_message"),
    (lambda r: r["message"].pop("content"), "invalid_message"),
    (lambda r: r["message"]["tool_calls"][0].update(unexpected="native-id"), "invalid_native_call"),
    (lambda r: r["message"]["tool_calls"][0]["function"].update(name="execute_framework_d"), "invalid_native_function"),
    (lambda r: r["message"]["tool_calls"][0]["function"].update(arguments="{}"), "invalid_native_function"),
    (lambda r: r["message"]["tool_calls"][0]["function"].update(arguments=[]), "invalid_native_function"),
])
@pytest.mark.parametrize("with_native_id", [False, True])
def test_fail_closed_response(edit, code, with_native_id):
    value = response()
    if with_native_id:
        value["message"]["tool_calls"][0]["id"] = "native"
    edit(value)
    with pytest.raises(OllamaAdapterError, match=code):
        OllamaModel(MODEL, transport=Transport(value)).respond(HISTORY, TOOLS)


@pytest.mark.parametrize("raw", [b"{", b"{}{}", b"[]", b"null", b"\xff", b'{"model":NaN}',
                                  b'{"done":true,"done":false}', b"{\"a\":" + b"[" * 1100])
def test_malformed_partial_and_duplicate_json(raw):
    with pytest.raises(OllamaAdapterError):
        OllamaModel(MODEL, transport=Transport(raw)).respond(HISTORY, TOOLS)


def test_response_and_argument_size_limits():
    with pytest.raises(OllamaAdapterError, match="response_size_limit"):
        OllamaModel(MODEL, transport=Transport(b"x" * 65537)).respond(HISTORY, TOOLS)
    with pytest.raises(OllamaAdapterError, match="arguments_size_limit"):
        OllamaModel(MODEL, transport=Transport(response(arguments=dict(text="x" * 32768)))).respond(HISTORY, TOOLS)


@pytest.mark.parametrize("error", [TimeoutError("secret /private/path prompt"), OSError("token=credential"),
                                   OllamaAdapterError("secret credentials and evidence"),
                                   RuntimeError("raw evidence payload")])
def test_timeout_no_retry_fallback_and_sanitized_diagnostics(error):
    transport = Transport(error)
    model = OllamaModel(MODEL, transport=transport)
    with pytest.raises(OllamaAdapterError) as caught:
        model.respond(HISTORY, TOOLS)
    assert str(caught.value) == "transport_or_protocol_error"
    assert caught.value.__context__ is None
    assert model.failure_diagnostic == dict(stage="ollama_adapter", code="transport_or_protocol_error",
                                           exception_class="OllamaAdapterError")
    assert len(transport.requests) == 1


@pytest.mark.parametrize("endpoint", ["https://127.0.0.1:11434/api/chat", "http://example.com:11434/api/chat",
    "http://127.0.0.2:11434/api/chat", "http://127.0.0.1.evil:11434/api/chat", "http://0.0.0.0:11434/api/chat",
    "http://user:secret@127.0.0.1:11434/api/chat", "http://127.0.0.1:11434/api/pull",
    "http://127.0.0.1:11434/api/chat?token=secret", "http://127.0.0.1:11434/api/chat#fragment",
    "http://127.0.0.1/api/chat", "http://[::2]:11434/api/chat", "http://127.0.0.1:99999/api/chat"])
def test_forbidden_endpoints(endpoint):
    with pytest.raises(OllamaAdapterError, match="invalid_endpoint"):
        OllamaModel(MODEL, endpoint=endpoint, transport=Transport())


@pytest.mark.parametrize("kwargs", [dict(model=""), dict(model="qwen3:cloud"), dict(num_ctx=True),
    dict(num_ctx=131073), dict(num_predict=0), dict(num_predict=8193), dict(timeout_seconds=0),
    dict(timeout_seconds=601), dict(request_bytes=262145), dict(response_bytes=65537),
    dict(num_ctx=2048, num_predict=2048), dict(model_digest="private/path"), dict(runtime_version="secret")])
def test_bounded_explicit_configuration(kwargs):
    with pytest.raises(OllamaAdapterError):
        OllamaModel(**dict(dict(model=MODEL, transport=Transport()), **kwargs))


@pytest.mark.parametrize("kwargs,history,code", [
    (dict(num_ctx=8192, num_predict=1024), [dict(role="user", content="e" * 9000)], "context_limit"),
    (dict(request_bytes=1024), HISTORY, "request_size_limit"),
    ({}, [dict(role="user", content="e" * 131072)], "history_limit")])
def test_size_admission_never_drops_history(kwargs, history, code):
    transport = Transport()
    before = deepcopy(history)
    with pytest.raises(OllamaAdapterError, match=code):
        OllamaModel(MODEL, transport=transport, **kwargs).respond(history, TOOLS)
    assert transport.requests == [] and history == before


@pytest.mark.parametrize("tail", [
    [dict(type="reasoning", encrypted_content="opaque")],
    [dict(role="user", content=[dict(type="input_text", text="evidence")])],
    [dict(type="function_call_output", call_id="unknown", output="evidence")],
    [dict(type="function_call", name=NAME, call_id="one", arguments="{}")],
    [dict(type="function_call", name=NAME, call_id="one", arguments="{}"),
     dict(type="function_call_output", call_id="other", output="evidence")],
    [dict(type="function_call", name=NAME, call_id="one", arguments="{}"),
     dict(type="function_call_output", call_id="one", output="evidence"),
     dict(type="function_call", name=NAME, call_id="one", arguments="{}")],
])
def test_unknown_history_and_call_identity_rejected(tail):
    transport = Transport()
    with pytest.raises(OllamaAdapterError):
        OllamaModel(MODEL, transport=transport).respond(HISTORY + tail, TOOLS)
    assert not transport.requests


@pytest.mark.parametrize("status", [301, 302, 307, 308, 400, 500])
def test_http_redirects_and_failures_never_followed(monkeypatch, status):
    events = []
    class Connection:
        sock = None
        def __init__(self, host, port, timeout):
            events.append((host, port, timeout))
        def connect(self): pass
        def request(self, *args, **kwargs): events.append(args)
        def getresponse(self): return type("Response", (), dict(status=status))()
        def close(self): events.append("closed")
    monkeypatch.setattr(adapter.http.client, "HTTPConnection", Connection)
    with pytest.raises(OllamaAdapterError, match="http_status"):
        OllamaModel(MODEL, endpoint="http://localhost:11434/api/chat").respond(HISTORY, TOOLS)
    assert len(events) == 3 and events[0][0] == "127.0.0.1" and events[-1] == "closed"


@pytest.mark.parametrize("headers,raw,code", [
    ({"Content-Type": "text/plain"}, b"{}", "http_content_type"),
    ({"Content-Type": "application/json", "Content-Encoding": "gzip"}, b"{}", "http_encoding"),
    ({"Content-Type": "application/json", "Content-Length": "65537"}, b"{}", "response_size_limit"),
    ({"Content-Type": "application/json", "Content-Length": "3"}, b"{}", "partial_http_response"),
    ({"Content-Type": "application/json"}, b"x" * 65537, "response_size_limit"),
    ({"Content-Type": "application/json"}, compact(response()).encode(), None),
], ids=["content_type", "encoding", "declared_size", "partial", "actual_size", "valid"])
def test_http_bounded_read(monkeypatch, headers, raw, code):
    reads = []
    class Reply:
        status = 200
        def getheader(self, name, default=None): return headers.get(name, default)
        def read(self, cap):
            reads.append(cap)
            return raw[:cap]
    class Connection:
        sock = None
        def __init__(self, *a, **kw): pass
        def connect(self): pass
        def request(self, *a, **kw): pass
        def getresponse(self): return Reply()
        def close(self): pass
    monkeypatch.setattr(adapter.http.client, "HTTPConnection", Connection)
    model = OllamaModel(MODEL)
    assert model.config["provider"] == "ollama" and model.config["live"] is True
    if code:
        with pytest.raises(OllamaAdapterError, match=code): model.respond(HISTORY, TOOLS)
    else:
        assert model.respond(HISTORY, TOOLS)["calls"][0]["name"] == NAME
    assert all(cap == 65537 for cap in reads)


def test_http_deadline_interrupts_socket_and_cleans_up(monkeypatch):
    events = []
    class Socket:
        def shutdown(self, how): events.append(("shutdown", how))
    class Connection:
        sock = Socket()
        def __init__(self, *a, **kw): pass
        def connect(self): events.append("connect")
        def request(self, *a, **kw):
            events.append("request")
            raise TimeoutError("private response and prompt")
        def close(self): events.append("close")
    class Timer:
        def __init__(self, interval, callback):
            assert 0 < interval <= 60
            self.callback = callback
        def start(self): self.callback()
        def cancel(self): events.append("cancel")
    monkeypatch.setattr(adapter.http.client, "HTTPConnection", Connection)
    monkeypatch.setattr(adapter, "Timer", Timer)
    with pytest.raises(OllamaAdapterError, match="transport_or_protocol_error"):
        OllamaModel(MODEL).respond(HISTORY, TOOLS)
    assert events == ["connect", ("shutdown", socket.SHUT_RDWR), "request", "cancel", "close"]


@pytest.mark.parametrize("positions", [[0, 61], [0, 1, 61]])
def test_elapsed_deadline_rejects_late_connect_or_response(monkeypatch, positions):
    clock_values = iter(positions)
    monkeypatch.setattr(adapter, "monotonic", lambda: next(clock_values))
    class Reply:
        status = 200
        def getheader(self, name, default=None):
            return "application/json" if name == "Content-Type" else default
        def read(self, cap): return compact(response()).encode()
    class Connection:
        sock = None
        def __init__(self, *a, **kw): pass
        def connect(self): pass
        def request(self, *a, **kw): pass
        def getresponse(self): return Reply()
        def close(self): pass
    monkeypatch.setattr(adapter.http.client, "HTTPConnection", Connection)
    with pytest.raises(OllamaAdapterError, match="transport_or_protocol_error"):
        OllamaModel(MODEL).respond(HISTORY, TOOLS)


@pytest.mark.parametrize("with_native_id", [False, True])
def test_reviewable_controller_retrieval_draft_and_authority(tmp_path, with_native_id):
    evidence = Evidence(tmp_path)
    requests = []
    def transport(endpoint, body, timeout, cap):
        request = json.loads(body)
        requests.append(request)
        if len(requests) == 1:
            value = response("get_temporal_summary")
        else:
            view = json.loads(next(m["content"] for m in request["messages"] if m["role"] == "tool"))
            fid = view["fact_registry"]["prefix"] + ":" + view["fact_registry"]["tree"]["counts"][1]["positive"]
            payload = _abstention("Inspected evidence remains insufficient; researcher review required.")
            payload.update(citation_protocol="fact_registry_v1", observed_facts=[dict(fact_id=fid)],
                           follow_up_experiments=[], exploratory_hypotheses=[])
            value = response("submit_assessment_draft", payload)
        if with_native_id:
            value["message"]["tool_calls"][0]["id"] = "native_" + str(len(requests))
        return compact(value).encode()
    model = OllamaModel(MODEL, transport=transport)
    result = run_reviewable_agent(model, evidence, "Mocked contract only.", tmp_path / "review")
    assert result["status"] == "ready_for_human_review" and evidence.calls == 1
    assert not result["scientific_approval"] and not result["execution_eligible"]
    assert (tmp_path / "review/draft_00.arguments.txt").exists()
    assert len(requests) == 2
    assert requests[1]["messages"][-1]["tool_call_id"] == requests[1]["messages"][-2]["tool_calls"][0]["id"]


def test_llm01b_strict_format_failure_remains_negative():
    # Synthetic regression for the researcher-reported failure class, not a
    # transcript replay: correct replayed values in prose still violate the contract.
    transport = Transport(response(), response(content="The positive count is 7."))
    model = OllamaModel(MODEL, transport=transport)
    first = model.respond(HISTORY, TOOLS)
    bad = response(content="The positive count is 7.")
    bad["message"].pop("tool_calls")
    transport.responses = iter([bad])
    history = HISTORY + first["assistant_items"] + [dict(type="function_call_output",
                call_id=first["calls"][0]["call_id"], output='{"positive":7}')]
    with pytest.raises(OllamaAdapterError, match="exactly_one"):
        model.respond(history, TOOLS)
    assert transport.requests[-1]["body"]["messages"][-1]["content"] == '{"positive":7}'
