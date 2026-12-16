"""Explicit live or scripted-fake read-only Agent run. Never runs A/B/C/D."""

import argparse
from pathlib import Path

from src.agent.scientific_evidence_tools import EvidenceTools, MODES, strict_json
from src.agent.scientific_review_agent import FakeModel, OpenAIModel, run_agent, save_run, validate_output_dir
from src.agent.ollama_model import OllamaModel


QUESTIONS = dict(
    pre_spatial="Based only on temporal TEC anomalies and historical B+C evidence, which candidate window deserves further spatial verification, and what uncertainties support that recommendation?",
    post_spatial="How do the validated spatial experiments compare, what do differences imply about window selection, and what physical evidence is required before interpreting a possible earthquake relationship?",
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument('--backend', choices=('openai','ollama','fake'), help='Explicit provider; omitted retains legacy --live OpenAI / --fake-script behavior')
    parser.add_argument("--model", help="Explicit researcher-configured model identifier; required with --live")
    parser.add_argument('--ollama-endpoint', help='Loopback-only native /api/chat URL')
    parser.add_argument('--ollama-num-ctx', type=int)
    parser.add_argument('--ollama-num-predict', type=int)
    parser.add_argument('--ollama-timeout-seconds', type=int)
    parser.add_argument('--ollama-model-digest', help='Declared sha256 digest, not independently verified by this CLI')
    parser.add_argument('--ollama-runtime-version', help='Declared runtime version, not independently verified by this CLI')
    parser.add_argument('--model-profile',choices=('astra-high',),help='Explicit reviewed Astra high-reasoning/bounded-budget profile')
    parser.add_argument('--polarity-aligned',action='store_true',help='Require bound approved-window polarity and typed observational roles; retain opposite diagnostics')
    parser.add_argument('--reviewable-assessment',action='store_true',help='Preserve drafts and bounded engineering revisions; one host-finalized assessment for human review')
    parser.add_argument('--max-draft-revisions',type=int,default=5,choices=range(6))
    parser.add_argument('--resume-drafts',type=Path)
    parser.add_argument('--revision-authorization',help='Explicit researcher authorization for a fresh continuation; not model output')
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--case", help="Built-in case ID or explicit scientific case JSON path; use with --case-bundle-binding")
    parser.add_argument("--case-bundle-binding", type=Path, help="Independent host JSON artifact/SHA-256/size pin for a case evidence manifest")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--question", help="Optional research question; evidence modes remain enforced")
    parser.add_argument("--max-assessment-submissions", type=int, choices=(1, 2), default=1,
                        help="Use one to disable assessment correction; transport retries are always disabled")
    parser.add_argument("--citation-protocol", choices=("fact_registry_v1", "legacy_json_pointer"),
                        help="Live defaults to Fact IDs; legacy is retained for offline saved/scripted compatibility")
    parser.add_argument("--reassessment-of", type=Path, help="Prior saved assessment for the same case; hash lineage only, never model evidence or execution approval")
    parser.add_argument("--epz-diagnostic", help="Post-Spatial only: host-approved JSON identity relative to evidence root; use forward slashes")
    parser.add_argument("--epz-sha256", help="Independent researcher-supplied lowercase SHA-256 pin")
    parser.add_argument("--epz-size-bytes", type=int, help="Independent researcher-supplied byte-size pin")
    parser.add_argument("--scientific-reasoning", action="store_true", help="Enable bounded, cited follow-up experiment proposals; no computation or execution authority")
    parser.add_argument("--reasoning-bindings", type=Path, help="Host-reviewed local JSON map of window_sensitivity/space_weather artifact identities and independent SHA-256/size pins")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true", help="Explicit real model execution using the selected provider; never used in ordinary tests")
    group.add_argument("--fake-script", type=Path, help="Local JSON array of scripted model call lists; NOT a genuine LLM run")
    args = parser.parse_args(argv)
    backend = args.backend or ('openai' if args.live else 'fake')
    if (backend == 'fake') != bool(args.fake_script):
        parser.error('Backend requires --fake-script for fake, or --live for openai/ollama')
    ollama_options = dict(endpoint=args.ollama_endpoint, num_ctx=args.ollama_num_ctx,
        num_predict=args.ollama_num_predict, timeout_seconds=args.ollama_timeout_seconds,
        model_digest=args.ollama_model_digest, runtime_version=args.ollama_runtime_version)
    if backend != 'ollama' and any(value is not None for value in ollama_options.values()):
        parser.error('Ollama options require --backend ollama')
    if args.live and not args.model:
        parser.error("--live requires an explicit --model")
    local_model = None
    if backend == 'ollama':
        if args.model_profile:
            parser.error('OpenAI model profiles cannot be used with Ollama')
        if args.citation_protocol not in (None, 'fact_registry_v1'):
            parser.error('Live Ollama requires fact_registry_v1')
        args.citation_protocol = 'fact_registry_v1'
        # Pure construction validates limits/endpoint before evidence I/O. No
        # service probing, startup, model lookup/download or inference occurs.
        options = dict(num_ctx=8192, num_predict=256, timeout_seconds=180)
        options.update({key:value for key,value in ollama_options.items() if value is not None})
        try:
            local_model = OllamaModel(args.model, **options)
        except ValueError as exc:
            parser.error(str(exc))
    if args.model_profile and (args.model!='gpt-6-astra' or not args.polarity_aligned or args.max_assessment_submissions!=1):
        parser.error('Astra profile requires gpt-6-astra, polarity alignment and exactly one submission')
    # Binding validation precedes filesystem checks or client creation, especially in Pre mode.
    from src.agent.epz_evidence import host_binding
    from src.agent.scientific_evidence_tools import MAX_FILE_BYTES
    try:
        binding = host_binding(args.mode, args.epz_diagnostic, args.epz_sha256, args.epz_size_bytes, MAX_FILE_BYTES)
    except ValueError as exc:
        parser.error(str(exc))
    if args.output_dir.exists():
        parser.error("Output directory must be fresh")
    reasoning_bindings = None
    if args.reasoning_bindings is not None:
        if args.reasoning_bindings.stat().st_size > 8192:
            parser.error("Reasoning binding map exceeds byte limit")
        reasoning_bindings = strict_json(args.reasoning_bindings.read_bytes())
    evidence = EvidenceTools(args.evidence_root, args.mode, epz_diagnostic=args.epz_diagnostic,
        epz_sha256=args.epz_sha256, epz_size_bytes=args.epz_size_bytes, reasoning_bindings=reasoning_bindings,
        case_config=args.case, case_bundle_binding=None if args.case_bundle_binding is None else strict_json(args.case_bundle_binding.read_bytes()),polarity_aligned=args.polarity_aligned)
    if args.case_bundle_binding is not None and evidence.bundle is None:
        parser.error("Case bundle identity/configuration is unavailable or invalid; no model was called")
    if binding is not None and evidence.status.get("epz_diagnostic") != "validated_snapshot":
        parser.error("Bound EPZ evidence is unavailable or invalid; no model was called")
    if any(evidence.status.get(kind) != "validated_snapshot" for kind in evidence.reasoning_bindings):
        parser.error("Bound scientific reasoning evidence is unavailable or invalid; no model was called")
    validate_output_dir(args.output_dir, evidence)
    if backend == 'ollama':
        model = local_model
    elif args.live:
        model = OpenAIModel(args.model,**({'profile':args.model_profile} if args.model_profile else {}))
    else:
        if args.fake_script.stat().st_size > 128 * 1024:
            parser.error("Fake script exceeds operational byte limit")
        script = strict_json(args.fake_script.read_bytes())
        if type(script) is not list or len(script) > 10:
            parser.error("Fake script must be an array of at most ten call lists")
        model = FakeModel(script)
    if args.reviewable_assessment:
        if args.max_assessment_submissions!=1:parser.error('Reviewable workflow permits one final assessment')
        from src.agent.reviewable_assessment import run_reviewable_agent
        result=run_reviewable_agent(model,evidence,args.question or QUESTIONS[args.mode],args.output_dir,
            max_revisions=args.max_draft_revisions,resume_from=args.resume_drafts,researcher_authorization=args.revision_authorization)
        print('Status: '+result['status']);return
    if args.resume_drafts:parser.error('Continuation requires --reviewable-assessment')
    run = run_agent(model, evidence, args.question or QUESTIONS[args.mode],
                    reasoning_enabled=args.scientific_reasoning or bool(evidence.reasoning_bindings), reassessment_of=args.reassessment_of,
                    max_assessment_submissions=args.max_assessment_submissions, citation_protocol=args.citation_protocol)
    print(save_run(args.output_dir, run, evidence))
    print("Status: " + run["status"] + "; live model called: " + str(model.config["live"]))


if __name__ == "__main__":
    main()
