# RESEARCH-002 — Colab self-state reference experiment preparation

Owner request 2026-12-11: prepare the [RESEARCH-001/T3](../../research/neural-self-state/T3_SELECTION.md) experiment for Colab. Baseline `e85a891caa403205181225c34e7a34efca9313fb`. Research-only inference preparation; do not execute actual model, training or production changes. PSM-001 and TRAIN-001 retain existing scope.

## T1 — Colab harness
Deliver [notebook](../../../notebooks/aram_v2_self_state_screen.ipynb), [run contract](../../research/neural-self-state/COLAB_SCREEN.md), bounded cold worker, durable per-call evidence, existing signed study and independent phase gate. Reference 20+20+16, 640/128 token caps and 90-minute worker budget. No automatic retry. R-B remains conditional and separately authorized. CPU tests and full TRACE CI requested, result not yet observed. Actual target checkpoint, private independent plan/receipt, T4, Drive recovery, semantic gates NOT RUN. No architecture adoption.

Next: verify exact CI; complete private input and independent approvals. Actual T2 requires explicit operator execution and first sealed-call fresh-runtime recovery. No automatic vector experiment or training.

### Initial verification and refinement

Initial implementation at `a7d5749dc8b2e1731dc5e6fb285a999b94af95f4`: [CI 48692081484](https://github.com/jaksim0sec/projectAram/actions/runs/48692081484) PASS (TRACE and full Python). Subsequent refinement permits only predeclared legitimate operator acknowledgement/withdrawal in core cases, preserving original history and mandatory handoff/receipts; adds a real interrupted atomic-save fault test. New revision CI pending. If mandatory receipts or conclude differ, the pure projection contrast remains unidentified; no artificial scrubbing or automatic neural escalation. Private input and actual model remain NOT RUN.
