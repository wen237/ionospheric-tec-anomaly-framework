# Local LLM transition — scope and engineering handoff

**Date:** 2027-01-02. **Phase:** Cloud LLM research closeout → local, offline-first Scientific AI Agent evaluation.

For historical outcomes and their precise limits, see [Cloud LLM Research Closeout](cloud_llm_research_closeout.md).

## Objective

Reuse the existing scientific tools, bounded Controller, Fact Registry V1, deterministic scientific-semantic validator, observational role contract, read-only evidence bundles, and human review. Evaluate inference backends independently; do not reinterpret a failed provider request as a scientific-model reasoning failure.

The first milestone is **one real local, bounded, end-to-end model-assisted assessment** with strict trace/provenance and no paid API requests. Only then compare Qwen and Nemotron using the same evidence, prompts, retrieval rules, context budget and scientific acceptance criteria. A nominal model context limit is not guaranteed usable memory on a specific GPU.

## Known technical starting point

- Windows 11, Python 3.10 venv, NVIDIA RTX 3090 Ti; inspect runtime/driver versions afresh rather than assuming past environment state.
- An Ollama runtime and `qwen3:14b` Q4_K_M were configured previously, and native multi-turn tool calling succeeded with `src/agent/ollama_model.py`; previous adapter tests and controller integration exist.
- The controlled local pilot previously stopped **before inference** because a Windows GPU-check/audit hook passed an invalid `None` executable into a process/Path check. Diagnose that bug with isolated tests before any full run; do not classify the pilot as a model failure.
- Earlier bounded synthetic pilot proposed context 32,768 and output reserve 8,192. Context 40,960 was examined for larger Post-Spatial evidence; choose budgets by measured VRAM/KV-cache use and compatibility, not by a fixed small arbitrary ceiling. Avoid hidden truncation.
- Historical paid cloud outcomes remain immutable, including V4 `CONTROLLED_STOP / model_adapter_error / RateLimitError` on request 13 after 12 successful retrievals. Local evaluations must create distinct artifacts, with explicit labels: *offline fixture replay*, *local live inference*, or *historic cloud evidence*.

## Suggested implementation sequence

1. **Read-only inventory and runtime checks:** check branch, clean tracked tree, repo tests, Ollama binary, localhost-only listening, cloud disabled, installed model digests, CUDA driver/VRAM, Python versions; do not download/install anything in this audit.
2. **Repair the Windows GPU guard:** reproduce the `Popen(executable=None)` / `Path(None)` issue and fix the smallest affected function; preserve fail-closed behavior. Test on Windows and with mocks. No change to Framework A–D algorithms.
3. **Qwen baseline:** rerun small synthetic multi-turn tool-call and strict response/schema replay, then a bounded evidence-driven E2E assessment. Record validated and rejected drafts without host repairs, with 0 provider costs. Keep the same workflow semantics as cloud experiments.
4. **Nemotron model selection:** distinguish the exact model/tag/quantization, license, tool-call support, Ollama compatibility, total file size, KV-cache memory and **effective** context on a 24GB-class GPU. Do not automatically choose a 70B+ model, claim a million-token usable local context, or install a cloud tag as a substitute for local inference. Request researcher permission before installing/downloading.
5. **Comparative protocol:** same frozen scientific evidence, tool schemas, prompts, output budgets and semantic validator for Qwen vs Nemotron. Evaluate required-query coverage, Fact ID accuracy, quantities and roles, genuine vs false semantic errors, draft validity, latency, tokens/sec, peak VRAM, and actual context used; preserve model-generated scientific uncertainty.
6. **Scientific interpretation:** separate technical pass/fail from human review. PEIA patterns do not establish earthquake causality or predictive capability.

## Boundaries

No new OpenAI paid calls, replay of consumed grants, automated retries, detector re-execution, Git history rewriting, scientific approval, private artifact publication or cloud transfer of protected evidence. Local files under `outputs/` remain ignored and authoritative. Public repo changes should use a reviewed branch/PR and exclude private run logs/authorization material.

## Public pointers

- [Cloud LLM Research Closeout](cloud_llm_research_closeout.md)
- [Existing Ollama adapter contract](llm01c1_ollama_adapter_contract.md)
- [Ollama CLI integration](llm01c3a_cli_integration.md)
- [Local synthetic pilot preparation](llm01c3b2a_synthetic_pilot_preparation.md)
- [Windows guard and context readiness](llm01c3b2c_windows_guard_40k_readiness.md)

**Note:** This is an engineering handoff. Specific external NVIDIA Nemotron offerings evolve rapidly; verify exact tags and hardware fit from primary sources before selecting or installing.
