# ЧАТ 4 — monotonic snapshot publication

Status: implementation in one PR, pending exact-head CI and Director acceptance; no self-merge or live activation.

Confirmed incident: run 47115888290, job 144286849238, push rejected at 13:31:23 UTC; deep_lite_work and progressive_pass2_work moved; second build completed, push rejected again at 13:34:20; both blobs moved again and material_source_drift_after_rebuild aborted persistence. GitHub retains publication, integrity, source snapshot and status ownership under execution_ownership_contract and site_publication_resilience_contract. No semantic analysis, queues, schedules, runtime ownership or new recurring stage changed.

Implementation: immutable prepared commit, ordinary fast-forward push with output-only replay onto newest main and reachable snapshot parent; guard against competing canonical artifact/auxiliary output writes. Independent status preserves its own validated snapshot; existing active jobs are no longer canceled by later events. Exact build, receipt, status, staged-byte and Pages live read-back checks remain.

CI: existing PR-only site deploy isolation suite extended with synthetic concurrent-source and publication conflicts. Check exact PR HEAD results; production verification is after Director-authorized merge only.
