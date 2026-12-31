"""Evaluation-local, deterministic citations to actually retrieved evidence.

The model selects published Fact IDs; it cannot supply a path or a fact value.
The original result remains the authority. No science, network or execution API.
"""
from collections import deque
from copy import deepcopy
import hashlib
import json
import re

from src.workflow.scientific_case import canonical

PROTOCOL = "fact_registry_v1"
MAX_FACTS_PER_RESULT = 384
MAX_RESULTS = 8
MAX_STRUCTURED_BYTES = 5000
MAX_SMALL_ARRAY = 32
MAX_LARGE_ARRAY_PREVIEW = 4
MAX_MARKERS_PER_TEXT = 32
MAX_POINTER_LENGTH = 256
MAX_FACT_DEPTH = 16
_MARKER = re.compile(r"\[\[([^\[\]\s]{1,80})\]\]")


class FactReferenceError(ValueError):
    def __init__(self, code, location="/"):
        self.code, self.location = code, location
        super().__init__(code)


def _digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def _escape(key):
    return key.replace("~", "~0").replace("/", "~1")


def _code(index):
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return alphabet[index // 36] + alphabet[index % 36]


def value_type(value):
    return {str:"string", int:"integer", float:"number", bool:"boolean", type(None):"null",
            dict:"object", list:"array"}[type(value)]


def _result_identity(result, tool_name):
    # Excludes navigation metadata and result_id; includes actual values and pins.
    return dict(protocol=PROTOCOL, tool=tool_name, data=result["data"], sources=result.get("sources", []))


def _catalog(selected):
    """Prefix tree: leaf=code, container=[own code or null, children]."""
    if not selected:
        return {}
    tree = [None, {}]
    for code, pointer, _ in selected:
        node = tree
        for token in pointer.split("/")[2:]:
            key = token.replace("~1", "/").replace("~0", "~")
            node = node[1].setdefault(key, [None, {}])
        node[0] = code
    def compact_node(node):
        if not node[1]:
            return node[0]
        if len(node[1]) >= 4 and all(re.fullmatch(r"0|[1-9][0-9]*", key) for key in node[1]):
            def flatten(child, path=()):
                rows = [(path, child[0])]
                for key, value in child[1].items():
                    rows.extend(flatten(value, path + (key,)))
                return rows
            flattened = {key:flatten(child) for key,child in node[1].items()}
            layouts = {}
            for key, fields in flattened.items():
                shape = tuple(path for path,_ in fields)
                layouts.setdefault(shape, []).append(key)
            shape, indices = max(layouts.items(), key=lambda pair:len(pair[1]))
            if len(indices) >= 4:
                return [node[0], dict(columns=[list(path) for path in shape],
                    rows={key:[code for _,code in flattened[key]] for key in indices},
                    other={key:compact_node(child) for key,child in node[1].items() if key not in indices})]
        return [node[0], {key:compact_node(child) for key,child in node[1].items()}]
    return compact_node(tree)[1]


def _candidates(data):
    """Dictionary spine first, then bounded array records. No large-grid index."""
    arrays, seen = deque(), set()
    def visit(value, pointer):
        if len(pointer) > MAX_POINTER_LENGTH or pointer.count("/") > MAX_FACT_DEPTH:
            return
        if pointer in seen:
            return
        seen.add(pointer)
        if pointer != "/data" and len(canonical(value).encode()) <= MAX_STRUCTURED_BYTES:
            yield pointer, value
        if type(value) is dict:
            for key in sorted(value):
                yield from visit(value[key], pointer + "/" + _escape(key))
        elif type(value) is list:
            arrays.append((pointer, value))
    yield from visit(data, "/data")
    while arrays:
        pointer, values = arrays.popleft()
        limit = len(values) if len(values) <= MAX_SMALL_ARRAY else MAX_LARGE_ARRAY_PREVIEW
        for i, value in enumerate(values[:limit]):
            yield from visit(value, pointer + "/" + str(i))


def _partial_index(value, pointer="/data"):
    if len(pointer) > MAX_POINTER_LENGTH or pointer.count("/") > MAX_FACT_DEPTH:
        return True
    if pointer != "/data" and len(canonical(value).encode()) > MAX_STRUCTURED_BYTES:
        return True
    if type(value) is list:
        return len(value) > MAX_SMALL_ARRAY or any(_partial_index(v,pointer+"/"+str(i)) for i,v in enumerate(value))
    if type(value) is dict:
        return any(_partial_index(v,pointer+"/"+_escape(k)) for k,v in value.items())
    return False


class FactRegistry:
    """One instance per evaluation, with no cross-run/global fact store."""
    def __init__(self, *, scientific_roles=False, maximum_results=MAX_RESULTS):
        if type(maximum_results) is not int or maximum_results not in (8, 12):
            raise ValueError('Explicit bounded Fact Registry capacity required')
        self.maximum_results = maximum_results
        self.scientific_roles = scientific_roles
        self._facts, self._results, self._paths, self._seen = {}, {}, {}, set()

    def register_result(self, result_id, result, *, tool_name, maximum_bytes=24576):
        """Return a bounded model view; register only IDs published in that view.

        A compact catalog follows original fields. Each short code is selected
        as <prefix>:<code>, e.g. R1:<content digest>:01. Values remain
        in the unchanged data, avoiding a second copy of scientific arrays.
        """
        if (not re.fullmatch(r"R(?:[1-9]|1[0-2])", result_id)
                or int(result_id[1:]) > self.maximum_results or result_id in self._seen
                or len(self._results) >= self.maximum_results):
            raise FactReferenceError("invalid_or_reused_result_id")
        self._seen.add(result_id)
        if result.get("ok") is not True:
            return deepcopy(result)
        if type(result.get("data")) is not dict or type(tool_name) is not str:
            raise FactReferenceError("invalid_fact_result")
        try:
            result = json.loads(canonical(result))  # Preserve exact JSON wire types.
        except (TypeError, ValueError, RecursionError) as exc:
            raise FactReferenceError("invalid_fact_result") from exc
        digest = _digest(_result_identity(result, tool_name))
        prefix = result_id + ":" + digest[:20]
        candidates = list(_candidates(result["data"]))[:MAX_FACTS_PER_RESULT]
        view = deepcopy(result)
        # The Fact-ID interface replaces the legacy root-navigation aid.
        view.pop("citation_roots", None)
        selected = []
        def role_catalog(entries):
            if not self.scientific_roles:return {}
            from .scientific_semantics import scientific_role
            return {'scientific_roles':{code:role for code,pointer,value in entries
                    if type(value) not in (dict,list) and (role:=scientific_role(pointer,result['data'])) is not None}}
        for ordinal, (pointer, value) in enumerate(candidates, 1):
            # Publication budgets may omit an entry, but cannot reassign its ID
            # to a later pointer from the same result.
            code = _code(ordinal)
            proposed = selected + [(code, pointer, value)]
            view["fact_registry"] = dict(protocol=PROTOCOL, prefix=prefix,
                id_format="prefix:code", tree=_catalog(proposed), truncated=False, **role_catalog(proposed))
            if len(canonical(view).encode()) > maximum_bytes:
                continue
            selected = proposed
        view["fact_registry"] = dict(protocol=PROTOCOL, prefix=prefix, id_format="prefix:code",
            tree=_catalog(selected), **role_catalog(selected), truncated=(len(selected) < len(list(_candidates(result["data"]))) or _partial_index(result["data"])))
        if len(canonical(view).encode()) > maximum_bytes:
            raise FactReferenceError("fact_catalog_output_limit")
        origin = dict(tool=tool_name, case_id=result["data"].get("case_id"),
            evidence_nature=result["data"].get("evidence_nature"), sources=deepcopy(result.get("sources", [])))
        self._results[result_id] = dict(digest=digest, tool=tool_name, origin=origin)
        for code, pointer, value in selected:
            fact_id = prefix + ":" + code
            unit = None
            data = result["data"]
            if data.get("record_type") == "native_temporal_window_page" and pointer.startswith("/data/parent/"):
                unit = _digest(dict(parent_id=data["parent_id"], source=data["parent"]["source"],
                    path=pointer[len("/data/parent"):], value=value))
            self._facts[fact_id] = dict(fact_id=fact_id, result_id=result_id, pointer=pointer,
                value=deepcopy(value), value_type=value_type(value), origin=origin,
                repeated_parent_metadata_identity=unit)
            self._paths[(result_id, pointer)] = fact_id
        return view

    def fact_id_for(self, result_id, pointer):
        """Host/offline lookup only. No path-lookup tool is exposed to the model."""
        try:
            return self._paths[(result_id, pointer)]
        except KeyError as exc:
            raise FactReferenceError("fact_not_registered") from exc

    def resolve(self, fact_id, results, *, location="/"):
        if type(fact_id) is not str or fact_id not in self._facts:
            raise FactReferenceError("unknown_or_uninspected_fact_id", location)
        fact = self._facts[fact_id]
        saved = self._results[fact["result_id"]]
        actual = results.get(fact["result_id"])
        if (actual is None or actual.get("ok") is not True
                or _digest(_result_identity(actual, saved["tool"])) != saved["digest"]):
            raise FactReferenceError("stale_or_changed_fact_result", location)
        from .scientific_review_agent import _resolve, AssessmentReferenceError
        try:
            resolved = _resolve(fact, results, location)
        except AssessmentReferenceError as exc:
            raise FactReferenceError("invalid_fact_source_pointer", location) from exc
        if canonical(resolved) != canonical(fact["value"]):
            raise FactReferenceError("fact_value_mismatch", location)
        return deepcopy(fact)

    def snapshot(self):
        """Compact audit index. Exact values remain in inspected original results."""
        return dict(protocol=PROTOCOL, results=deepcopy(self._results),
            facts=[{k:v for k,v in fact.items() if k not in ("value", "origin")} for fact in self._facts.values()])

    def discard_unpublished_result(self, result_id):
        """Host rollback when a view could not be delivered within history limits."""
        self._results.pop(result_id, None)
        for fact_id in [key for key,fact in self._facts.items() if fact["result_id"] == result_id]:
            fact = self._facts.pop(fact_id)
            self._paths.pop((result_id, fact["pointer"]), None)

    def normalize(self, proposed, results, *, maximum_bytes=131072):
        """Resolve selected IDs and explicit [[Fact ID]] narrative values exactly."""
        normalized = deepcopy(proposed)
        del normalized["citation_protocol"]
        bindings, selected = {}, {}
        observational_claims=normalized.pop('observational_claims',None)
        if observational_claims is not None:
            for i,claim in enumerate(observational_claims):
                fact=self.resolve(claim['fact_id'],results,location=f'/observational_claims/{i}/fact_id')
                selected[fact['fact_id']]=fact
        def choose(ref, location, observed=False):
            fact = self.resolve(ref["fact_id"], results, location=location)
            selected[fact["fact_id"]] = fact
            citation = dict(result_id=fact["result_id"], pointer=fact["pointer"])
            if observed:
                citation["value_json"] = canonical(fact["value"])
            return citation
        normalized["observed_facts"] = [choose(f, f"/observed_facts/{i}", True)
            for i,f in enumerate(proposed["observed_facts"])]
        for section in ("scientific_inferences", "alternative_explanations"):
            for i, claim in enumerate(normalized[section]):
                claim["evidence"] = [choose(ref, f"/{section}/{i}/evidence/{j}") for j,ref in enumerate(claim["evidence"])]
        normalized["recommendation"]["evidence"] = [choose(ref, f"/recommendation/evidence/{i}")
            for i,ref in enumerate(normalized["recommendation"]["evidence"])]
        for i, proposal in enumerate(normalized.get("follow_up_experiments", [])):
            proposal["supporting_evidence"] = [choose(ref, f"/follow_up_experiments/{i}/supporting_evidence/{j}")
                for j,ref in enumerate(proposal["supporting_evidence"])]
            windows = []
            for j, ref in enumerate(proposal["proposed_windows"]):
                fact = self.resolve(ref["fact_id"], results, location=f"/follow_up_experiments/{i}/proposed_windows/{j}")
                selected[fact["fact_id"]] = fact
                from src.workflow.window_sensitivity import bounds
                try:
                    windows.append(bounds(fact["value"]))
                except (ValueError, TypeError, KeyError) as exc:
                    raise FactReferenceError("invalid_window_fact", f"/follow_up_experiments/{i}/proposed_windows/{j}") from exc
            proposal["proposed_windows"] = windows
        def render(text, location):
            parts, spans, offset, last = [], [], 0, 0
            matches = list(_MARKER.finditer(text))
            remainder = _MARKER.sub("", text)
            if "[[" in remainder or "]]" in remainder:
                raise FactReferenceError("malformed_fact_token", location)
            if len(matches) > MAX_MARKERS_PER_TEXT:
                raise FactReferenceError("narrative_fact_limit", location)
            for match in matches:
                literal = text[last:match.start()]
                parts.append(literal)
                offset += len(literal)
                fact = self.resolve(match[1], results, location=location)
                if type(fact["value"]) in (dict, list):
                    raise FactReferenceError("structured_fact_requires_evidence_field", location)
                if type(fact["value"]) in (int, float) and match.start() and text[match.start()-1] in "+-.":
                    raise FactReferenceError("unsupported_numeric_fact_composition", location)
                selected[fact["fact_id"]] = fact
                value = fact["value"] if type(fact["value"]) is str else canonical(fact["value"])
                parts.append(value)
                spans.append(dict(start=offset, end=offset+len(value), fact_id=fact["fact_id"],
                    result_id=fact["result_id"], pointer=fact["pointer"], value=deepcopy(fact["value"])))
                offset += len(value)
                last = match.end()
            parts.append(text[last:])
            bindings[location] = spans
            rendered = "".join(parts)
            for left,right in zip(spans,spans[1:]):
                if (type(left["value"]) in (int,float) and type(right["value"]) in (int,float)
                        and rendered[left["end"]:right["start"]].strip().lower() in ("+","-","*","/","×","÷","plus","minus","times")):
                    raise FactReferenceError("unsupported_numeric_fact_composition", location)
            units = [selected[s["fact_id"]]["repeated_parent_metadata_identity"] for s in spans]
            repeated_units = {unit for unit in units if unit is not None and units.count(unit)>1}
            if repeated_units:
                for aggregation in re.finditer(r"\b(?:combined total|sum of|independent observations|independent samples)\b|\+", rendered, re.I):
                    prefix = re.split(r"[.!?;]", rendered[:aggregation.start()])[-1]
                    if not re.search(r"\b(?:not|never)\s+$", prefix, re.I):
                        raise FactReferenceError("repeated_parent_metadata_aggregation", location)
            return rendered
        for section in ("scientific_inferences", "alternative_explanations"):
            for i, claim in enumerate(normalized[section]):
                claim["text"] = render(claim["text"], f"/{section}/{i}/text")
        recommendation = normalized["recommendation"]
        recommendation["rationale"] = render(recommendation["rationale"], "/recommendation/rationale")
        for section in ("missing_evidence", "uncertainties", "limitations"):
            normalized[section] = [render(text, f"/{section}/{i}") for i,text in enumerate(normalized[section])]
        for i, proposal in enumerate(normalized.get("follow_up_experiments", [])):
            for key in ("scientific_question", "reason_for_investigation", "proposed_experiment"):
                proposal[key] = render(proposal[key], f"/follow_up_experiments/{i}/{key}")
            for key in ("evaluation_criteria", "scientific_limitations"):
                proposal[key] = [render(text, f"/follow_up_experiments/{i}/{key}/{j}") for j,text in enumerate(proposal[key])]
        repeated = {}
        for fact in selected.values():
            unit = fact["repeated_parent_metadata_identity"]
            if unit is not None:
                repeated.setdefault(unit, []).append(fact["fact_id"])
        audit = dict(protocol=PROTOCOL, selected_facts=list(selected.values()), numerical_bindings=bindings,
            repeated_parent_groups=[dict(identity=unit, fact_ids=ids, counts_not_additive=True)
                for unit,ids in repeated.items() if len(ids) > 1])
        if observational_claims is not None:audit['observational_claims']=observational_claims
        if len(canonical(dict(assessment=normalized,resolution=audit)).encode()) > maximum_bytes:
            raise FactReferenceError("fact_resolution_output_limit")
        return normalized, audit


def unbound_narrative(text, bindings):
    """Only host-rendered exact spans are exempt from the numeric-claim rule."""
    previous = 0
    pieces = []
    for number in re.finditer(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?", text):
        overlaps = [s for s in bindings if s["start"] < number.end() and s["end"] > number.start()]
        if overlaps and not any(s["start"] <= number.start() and s["end"] >= number.end() for s in overlaps):
            return text  # Joining separate facts must not manufacture a number.
    for span in bindings:
        value = span["value"] if type(span["value"]) is str else canonical(span["value"])
        if span["start"] < previous or text[span["start"]:span["end"]] != value:
            raise FactReferenceError("invalid_numerical_binding")
        pieces.append(text[previous:span["start"]])
        previous = span["end"]
    pieces.append(text[previous:])
    return "".join(pieces)
