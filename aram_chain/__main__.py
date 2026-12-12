"""Explicit operator-invoked local CLI. No background scheduler or network."""
import argparse
import json
from pathlib import Path
from . import COGNITION_PROFILE, LEGACY_PROFILE, Chain, ChainError, Policy, ScriptedAdapter, KananaAdapter


def main(argv=None):
    p = argparse.ArgumentParser(description="Run one bounded local Aram cognitive quantum.")
    p.add_argument("--db",required=True,help="Separate V2 SQLite state path")
    p.add_argument("--profile", choices=[LEGACY_PROFILE, COGNITION_PROFILE], default=LEGACY_PROFILE)
    p.add_argument("--note-only", action="store_true", help="Use cognition-v1 body-only Note authoring commands")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--model",help="Existing local Kanana-2-3B-Instruct checkpoint directory")
    mode.add_argument("--script",help="JSON file with fixed generated strings (test fixture only)")
    mode.add_argument("--preview",action="store_true",help="Show next actual model input without generation")
    p.add_argument("--lora",help="Sealed experiment-1 adapter directory, used with --model")
    lifecycle = p.add_mutually_exclusive_group()
    lifecycle.add_argument("--resume",action="store_true")
    lifecycle.add_argument("--new",action="store_true")
    p.add_argument("--user-file",help="UTF-8 user message file (original text, no paraphrase)")
    p.add_argument("--answers-file",help="Local JSON object mapping exact @ask questions to text or null")
    p.add_argument("--calls",type=int,default=4)
    p.add_argument("--seconds",type=float,default=180)
    p.add_argument("--input-tokens",type=int,default=4096)
    p.add_argument("--output-tokens",type=int,default=512)
    p.add_argument("--device",default="cpu",choices=["cpu","cuda","mps"])
    p.add_argument("--run-id",help="Unique operator retry ID; reuse only for the same run")
    p.add_argument("--context-mode",choices=["off","neutral","conditioned","h-only","v-only"],default="off")
    p.add_argument("--feedback-context",action="store_true")
    p.add_argument("--clock-mode",choices=["calls","active"],default="calls")
    p.add_argument("--assessment-mode",choices=["trusted","reviewed","model-scored"],default="reviewed")
    p.add_argument("--kappa-positive",type=float,default=1.,help="Experimental positive appraisal rate multiplier (.25–4)")
    p.add_argument("--kappa-negative",type=float,default=1.,help="Experimental negative appraisal rate multiplier (.25–4)")
    p.add_argument("--experience-mode",choices=["off","lexical","combined"],default="off")
    p.add_argument("--experience-min-score",type=int,help="Uncalibrated operator research threshold; absent means abstain")
    p.add_argument("--experience-tokens",type=int,default=256)
    p.add_argument("--episode-recall",action="store_true",help="Causal episode recall with H/V; requires local model and combined profile")
    p.add_argument("--personal-state",action="store_true",help="Opt-in experimental typed personal state profile")
    p.add_argument("--hide-state-projection",action="store_true",help="Matched research control; keep @state available")
    p.add_argument("--calibration",help="Matching sealed appraisal calibration manifest")
    p.add_argument("--dtype",choices=["float32","fp16","bf16"])
    args=p.parse_args(argv)
    chain=None
    try:
        if args.lora and not args.model:
            raise ChainError("--lora requires --model")
        if args.hide_state_projection and not args.personal_state:
            raise ChainError("--hide-state-projection requires --personal-state")
        calibration=None
        if args.episode_recall and not args.model:
            raise ChainError("episode recall requires local model")
        if args.calibration:
            from .probe_store import read_json,checked_json
            calibration=read_json(args.calibration)
            if isinstance(calibration,dict) and set(calibration)=={"sha256","payload"}:
                calibration=checked_json(args.calibration)
        if calibration is not None:
            from .appraisal import validate_calibration
            validate_calibration(calibration,episode_recall=args.episode_recall)
            if not args.model or args.assessment_mode!="model-scored":
                raise ChainError("matching model-scored profile required for calibration")
        commands = Policy().commands
        if args.profile == COGNITION_PROFILE:
            commands += ("note",)
        if args.note_only:
            from .successor import note_commands
            if args.profile != COGNITION_PROFILE:
                raise ChainError("--note-only requires cognition-v1")
            commands = note_commands(commands)
        answers = None
        if args.answers_file:
            answers = json.loads(Path(args.answers_file).read_text(encoding="utf-8"))
            if not isinstance(answers, dict):
                raise ChainError("local answers file must contain an object")
            commands += ("ask",)
        if args.personal_state:
            commands += ("state",)
        policy=Policy(commands=commands, profile=args.profile,
                      show_personal_state=not args.hide_state_projection,
                      max_calls=args.calls,max_seconds=args.seconds,context_mode=args.context_mode,
                      feedback_context=args.feedback_context,clock_mode=args.clock_mode,
                      assessment_mode=args.assessment_mode,experience_mode=args.experience_mode,
                      experience_min_score=args.experience_min_score,experience_tokens=args.experience_tokens,
                      kappa_positive=args.kappa_positive,kappa_negative=args.kappa_negative,
                      episode_recall=args.episode_recall)
        if calibration is not None:
            from .appraisal import profile_matches
            if not profile_matches(calibration,policy):
                raise ChainError("matching model-scored profile required for calibration")
        # Load before mutating state, so a missing model does not append input.
        if args.model:
            options = dict(device=args.device, max_input_tokens=args.input_tokens,
                           max_new_tokens=args.output_tokens, dtype=args.dtype)
            if args.lora:
                from .trained_model import TrainedKananaAdapter
                adapter = TrainedKananaAdapter.from_artifacts(args.model, args.lora,
                                                            profile=args.profile, **options)
            else:
                adapter = KananaAdapter.from_local(args.model, **options)
            if calibration is not None and adapter.identify_appraisal()!=calibration["identity"]:
                raise ChainError("calibration model identity mismatch")
        elif args.script:
            outputs=json.loads(Path(args.script).read_text(encoding="utf-8"))
            if not isinstance(outputs,list) or not all(isinstance(x,str) for x in outputs):
                raise ChainError("script must contain a JSON list of generated strings")
            adapter=ScriptedAdapter(outputs)
        chain=Chain(args.db,policy=policy,answers=answers,calibration=calibration)
        if args.user_file:
            if args.run_id:
                raise ChainError("enqueue user input separately from a retryable run to avoid duplicate events")
            chain.user_event(Path(args.user_file).read_bytes().decode("utf-8"))
        if args.preview:
            result={"messages":chain.preview(resume=args.resume,new=args.new)}
        else:
            result={"turns":chain.run(adapter,max_calls=args.calls,resume=args.resume,
                                      new=args.new,run_id=args.run_id),
                    "outbox":chain.take_outbox()}
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (ChainError,ImportError,OSError,ValueError,StopIteration) as e:
        p.exit(2,f"Aram: {e or type(e).__name__}\n")
    finally:
        if chain is not None:
            chain.close()


if __name__=="__main__":
    raise SystemExit(main())
