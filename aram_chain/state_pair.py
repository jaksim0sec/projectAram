"""One paired observation on private SQLite copies. The caller owns evidence storage."""
from dataclasses import replace
from . import Chain, ChainError, require
from .personal_state import heads


def observe_pair(source, adapter, stimulus):
    """Compare projection only, without submitting any update to the source Chain.

    Use a single loaded adapter, two snapshots of one committed revision, and
    the identical external stimulus. Record raw output even on parser rejection.
    No gold answers, rubric labels or expected @state commands enter the prompt.
    """
    require("state" in source.policy.commands and source.policy.experience_mode == "off"
            and source.policy.context_mode == "off", "isolated personal-state profile required")
    encode = adapter.encode
    runs = {}
    snapshot = Chain(":memory:", policy=source.policy, answers=source.answers)
    try:
        source.db.backup(snapshot.db)
        revision = snapshot.db.execute("SELECT revision FROM chain_state WHERE id=1").fetchone()[0]
        for label, show in (("visible", True), ("hidden", False)):
            arm = Chain(":memory:", policy=replace(source.policy, show_personal_state=show),
                        answers=source.answers)
            try:
                snapshot.db.backup(arm.db)
                arm.user_event(stimulus)
                ticket = arm.prepare(input_check=encode)
                messages = ticket.model_input()
                observation = {"messages": messages, "input_tokens": len(encode(messages))}
                output = adapter.generate(messages)
                observation.update(text=output.text, complete=output.complete)
                try:
                    arm.submit(ticket, output, input_check=encode)
                    observation["status"] = "commit"
                except ChainError as error:
                    observation.update(status="reject", error=str(error))
                observation["state"] = [row for _, row in heads(arm.inspect()).values()]
                runs[label] = observation
            finally:
                arm.close()
    finally:
        snapshot.close()
    return {"source_revision": revision, "stimulus": stimulus, "arms": runs,
            "token_delta": runs["visible"]["input_tokens"] - runs["hidden"]["input_tokens"]}
