"""Bounded native Ollama Chat adapter; importing/constructing performs no I/O.

Only respond() can contact the explicitly selected loopback runtime. No SDK,
proxy, redirect, retry, model installation, or provider fallback is involved.
"""
from copy import deepcopy
import http.client
import json
import re
import socket
from threading import Timer
from time import monotonic
from urllib.parse import urlsplit
from uuid import uuid4


IMPLEMENTATION = "ollama-native-chat-v1.1"
MAX_CALL_ID_LENGTH = 128
_CODES = frozenset("""duplicate_json_key nonfinite_json invalid_endpoint http_status
http_content_type http_encoding response_size_limit partial_http_response
invalid_model invalid_digest invalid_runtime_version invalid_limits
invalid_context_reservation invalid_transport invalid_tools history_limit
unsupported_history invalid_history_call invalid_history_arguments
invalid_tool_result_mapping missing_tool_result request_size_limit context_limit
invalid_transport_response unknown_response model_mismatch invalid_completion
invalid_usage context_or_output_limit invalid_message exactly_one_tool_call_required
invalid_native_call invalid_native_call_id invalid_native_function arguments_size_limit call_id_collision
response_envelope_limit transport_or_protocol_error""".split())


class OllamaAdapterError(ValueError):
    """Only adapter-owned codes are exposed, never provider/transport text."""


def _fail(code):
    raise OllamaAdapterError(code)


def _valid_call_id(value):
    return type(value) is str and 0 < len(value) <= MAX_CALL_ID_LENGTH and bool(value.strip())


def _json(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False,
                      sort_keys=True, separators=(",", ":"))


def _decode(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                _fail("duplicate_json_key")
            result[key] = value
        return result
    def constant(_):
        _fail("nonfinite_json")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def _endpoint(value):
    if type(value) is not str:
        _fail("invalid_endpoint")
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError:
        _fail("invalid_endpoint")
    if (url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "::1"}
            or url.username is not None or url.password is not None
            or url.path != "/api/chat" or url.query or url.fragment
            or port is None or not 1 <= port <= 65535):
        _fail("invalid_endpoint")
    # Never resolve localhost via DNS, use environment proxies, or follow redirects.
    host = "::1" if url.hostname == "::1" else "127.0.0.1"
    return host, port


def _http_transport(endpoint, body, timeout_seconds, max_response_bytes):
    host, port = _endpoint(endpoint)
    connection = http.client.HTTPConnection(host, port, timeout=timeout_seconds)
    timer = None
    try:
        started = monotonic()
        connection.connect()
        def expire():
            try:
                if connection.sock is not None:
                    connection.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        # Shutdown interrupts even slow/dripping headers and response bodies.
        remaining = timeout_seconds - (monotonic() - started)
        if remaining <= 0:
            _fail("transport_or_protocol_error")
        timer = Timer(remaining, expire)
        timer.daemon = True
        timer.start()
        connection.request("POST", "/api/chat", body=body,
                           headers={"Content-Type": "application/json", "Accept": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            _fail("http_status")
        if response.getheader("Content-Type", "").split(";")[0].strip().lower() != "application/json":
            _fail("http_content_type")
        if response.getheader("Content-Encoding", "identity") != "identity":
            _fail("http_encoding")
        length = response.getheader("Content-Length")
        if length is not None and (not length.isdecimal() or int(length) > max_response_bytes):
            _fail("response_size_limit")
        raw = response.read(max_response_bytes + 1)
        if monotonic() - started >= timeout_seconds:
            _fail("transport_or_protocol_error")
        if len(raw) > max_response_bytes:
            _fail("response_size_limit")
        if length is not None and len(raw) != int(length):
            _fail("partial_http_response")
        return raw
    finally:
        if timer is not None:
            timer.cancel()
        connection.close()


class OllamaModel:
    """Existing respond(history, tools) contract, with injectable byte transport.

    transport(endpoint, body_bytes, timeout_seconds, max_response_bytes) -> bytes.
    An injected transport is explicitly offline/test-only, never a fallback.
    Digest/version are declarations, not independently verified by /api/chat.
    """

    def __init__(self, model, *, endpoint="http://127.0.0.1:11434/api/chat",
                 model_digest=None, runtime_version=None, num_ctx=65536,
                 num_predict=4096, timeout_seconds=60, request_bytes=256 * 1024,
                 response_bytes=64 * 1024, transport=None):
        _endpoint(endpoint)
        if (type(model) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}", model)
                or "cloud" in model.lower()):
            _fail("invalid_model")
        if model_digest is not None and (type(model_digest) is not str or
                not re.fullmatch(r"sha256:[0-9a-f]{64}", model_digest)):
            _fail("invalid_digest")
        if runtime_version is not None and (type(runtime_version) is not str or
                not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", runtime_version)):
            _fail("invalid_runtime_version")
        for value, low, high in ((num_ctx, 2048, 131072), (num_predict, 1, 8192),
                                 (timeout_seconds, 1, 600), (request_bytes, 1024, 256 * 1024),
                                 (response_bytes, 1024, 64 * 1024)):
            if type(value) is not int or not low <= value <= high:
                _fail("invalid_limits")
        if num_predict + 1024 >= num_ctx:
            _fail("invalid_context_reservation")
        if transport is not None and not callable(transport):
            _fail("invalid_transport")
        self._endpoint = endpoint
        self._transport = _http_transport if transport is None else transport
        self._settings = dict(model=model, num_ctx=num_ctx, num_predict=num_predict,
                              timeout_seconds=timeout_seconds, request_bytes=request_bytes,
                              response_bytes=response_bytes)
        self.config = dict(provider="ollama", inference_location="local", model=model,
            model_digest=model_digest, runtime_version=runtime_version,
            provenance_verification="unverified_declarations", adapter=IMPLEMENTATION,
            identity_status=dict(model_digest="declared" if model_digest else "not_provided",
                                 runtime_version="declared" if runtime_version else "not_provided",
                                 independently_verified=False),
            sampling_configuration=dict(mode="inherited_runtime_model_defaults", overrides={},
                                        effective_values=None, seed_explicit=False),
            live=transport is None, transport="loopback_http" if transport is None else "injected_offline_test_transport",
            num_ctx=num_ctx, max_output_tokens=num_predict, thinking=False, streaming=False,
            timeout_seconds=timeout_seconds, request_bytes=request_bytes,
            response_envelope_bytes=response_bytes, history_bytes=128 * 1024,
            max_retries=0, tool_choice="host_requires_exactly_one",
            scientific_approval=False, execution_eligible=False)
        self._session = uuid4().hex
        self._sequence = 0
        # One adapter per serial conversation; controller turn/tool budgets apply.
        # Retain IDs even when callers supply a shortened history on later turns.
        self._used_ids = set()
        self.failure_diagnostic = None

    def _tools(self, tools):
        if type(tools) is not list or not tools:
            _fail("invalid_tools")
        names, native = set(), []
        for tool in tools:
            if (type(tool) is not dict or set(tool) - {"type", "name", "description", "strict", "parameters"}
                    or tool.get("type") != "function" or type(tool.get("name")) is not str
                    or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,127}", tool["name"])
                    or tool["name"] in names or type(tool.get("parameters")) is not dict
                    or tool["parameters"].get("type") != "object"
                    or "description" in tool and type(tool["description"]) is not str
                    or "strict" in tool and type(tool["strict"]) is not bool):
                _fail("invalid_tools")
            names.add(tool["name"])
            function = {key: deepcopy(tool[key]) for key in ("name", "description", "parameters") if key in tool}
            native.append(dict(type="function", function=function))
        return native, names

    def _history(self, history):
        if type(history) is not list or not history or len(_json(history).encode()) > self.config["history_bytes"]:
            _fail("history_limit")
        messages, seen, pending = [], set(), None
        for item in history:
            if type(item) is not dict:
                _fail("unsupported_history")
            kind = item.get("type")
            if kind == "function_call":
                if (pending is not None or set(item) != {"type", "name", "arguments", "call_id"}
                        or any(type(item[k]) is not str for k in ("name", "arguments", "call_id"))
                        or not _valid_call_id(item["call_id"]) or item["call_id"] in seen
                        or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,127}", item["name"])):
                    _fail("invalid_history_call")
                args = _decode(item["arguments"])
                if type(args) is not dict:
                    _fail("invalid_history_arguments")
                seen.add(item["call_id"])
                pending = (item["call_id"], item["name"])
                call = dict(id=item["call_id"], function=dict(name=item["name"], arguments=args))
                if messages and messages[-1]["role"] == "assistant" and "tool_calls" not in messages[-1]:
                    messages[-1]["tool_calls"] = [call]
                else:
                    messages.append(dict(role="assistant", content="", tool_calls=[call]))
            elif kind == "function_call_output":
                if (set(item) != {"type", "call_id", "output"} or pending is None
                        or item["call_id"] != pending[0] or type(item["output"]) is not str):
                    _fail("invalid_tool_result_mapping")
                messages.append(dict(role="tool", tool_name=pending[1], tool_call_id=pending[0], content=item["output"]))
                pending = None
            else:
                if (pending is not None or kind not in (None, "message")
                        or set(item) - {"type", "role", "content"}
                        or item.get("role") not in ("system", "user", "assistant")
                        or type(item.get("content")) is not str):
                    _fail("unsupported_history")
                messages.append(dict(role=item["role"], content=item["content"]))
        if pending is not None:
            _fail("missing_tool_result")
        return messages, seen

    def respond(self, history, tools):
        self.failure_diagnostic = None
        try:
            return self._respond(history, tools)
        except Exception as exc:
            code = (exc.args[0] if type(exc) is OllamaAdapterError and len(exc.args) == 1
                    and type(exc.args[0]) is str and exc.args[0] in _CODES else "transport_or_protocol_error")
            self.failure_diagnostic = dict(stage="ollama_adapter", code=code,
                                           exception_class="OllamaAdapterError")
            # Do not propagate unsafe provider errors, exception chains or bodies.
        raise OllamaAdapterError(self.failure_diagnostic["code"]) from None

    def _respond(self, history, tools):
        settings = self._settings
        native_tools, names = self._tools(tools)
        messages, seen = self._history(history)
        request = dict(model=settings["model"], messages=messages, tools=native_tools,
                       stream=False, think=False, options=dict(num_ctx=settings["num_ctx"],
                       num_predict=settings["num_predict"]))
        body = _json(request).encode("utf-8")
        if len(body) > settings["request_bytes"]:
            _fail("request_size_limit")
        # Conservative byte-token admission plus template reserve. Never prune.
        # Not a tokenizer/runtime attestation; see contract report limitations.
        if len(body) + 1024 + 64 * len(messages) + settings["num_predict"] > settings["num_ctx"]:
            _fail("context_limit")
        self._used_ids.update(seen)
        raw = self._transport(self._endpoint, body, settings["timeout_seconds"], settings["response_bytes"])
        if type(raw) is not bytes:
            _fail("invalid_transport_response")
        if len(raw) > settings["response_bytes"]:
            _fail("response_size_limit")
        response = _decode(raw.decode("utf-8"))
        allowed = {"model", "created_at", "message", "done", "done_reason", "total_duration",
                   "load_duration", "prompt_eval_count", "prompt_eval_cached_count", "prompt_eval_duration",
                   "eval_count", "eval_duration"}
        if type(response) is not dict or set(response) - allowed:
            _fail("unknown_response")
        if response.get("model") != settings["model"]:
            _fail("model_mismatch")
        if "created_at" in response and (type(response["created_at"]) is not str or
                                         not 1 <= len(response["created_at"]) <= 80):
            _fail("unknown_response")
        if response.get("done") is not True or response.get("done_reason") != "stop":
            _fail("invalid_completion")
        for key in allowed - {"model", "created_at", "message", "done", "done_reason"}:
            if key in response and (type(response[key]) is not int or response[key] < 0):
                _fail("invalid_usage")
        if (response.get("eval_count", 0) > settings["num_predict"] or
                response.get("prompt_eval_count", 0) + settings["num_predict"] > settings["num_ctx"]):
            _fail("context_or_output_limit")
        message = response.get("message")
        if (type(message) is not dict or set(message) - {"role", "content", "tool_calls", "thinking"}
                or message.get("role") != "assistant" or type(message.get("content")) is not str
                or message.get("thinking", "") != ""):
            _fail("invalid_message")
        calls = message.get("tool_calls")
        if type(calls) is not list or len(calls) != 1:
            _fail("exactly_one_tool_call_required")
        call = calls[0]
        if (type(call) is not dict or set(call) - {"function", "type", "id"} or "function" not in call
                or "type" in call and call["type"] != "function"):
            _fail("invalid_native_call")
        if "id" in call and not _valid_call_id(call["id"]):
            _fail("invalid_native_call_id")
        function = call["function"]
        if (type(function) is not dict or set(function) - {"name", "arguments", "index"}
                or type(function.get("name")) is not str or function["name"] not in names
                or type(function.get("arguments")) is not dict
                or "index" in function and (type(function["index"]) is not int or function["index"] != 0)):
            _fail("invalid_native_function")
        arguments = _json(function["arguments"])
        if len(arguments.encode()) > 32 * 1024:
            _fail("arguments_size_limit")
        self._sequence += 1
        call_id = call["id"] if "id" in call else "ollama_" + self._session + "_" + str(self._sequence)
        if not _valid_call_id(call_id) or call_id in self._used_ids:
            _fail("call_id_collision")
        self._used_ids.add(call_id)
        normalized = dict(name=function["name"], arguments=arguments, call_id=call_id)
        items = [dict(type="message", role="assistant", content=message["content"]),
                 dict(type="function_call", **normalized)]
        if len(_json(items).encode()) > settings["response_bytes"]:
            _fail("response_envelope_limit")
        usage = {key: response[key] for key in ("prompt_eval_count", "eval_count") if key in response}
        return dict(calls=[normalized], assistant_items=items, response_id=None,
                    model=settings["model"], usage=usage or None,
                    response_status="completed", incomplete_reason=None)
