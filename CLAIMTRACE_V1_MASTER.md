# ClaimTrace v1.0 Master

> **Authoritative execution contract and evidence ledger for ClaimTrace.** Read this before every batch. `README.md` is external-facing, `docs/ARCHITECTURE.md` explains design, and `docs/ROADMAP.md` records the phase history and candidate directions. **This file controls the frozen v1.0 Proof boundary and records the post-v1 progression.**

**Last execution update:** 2026-11-19  
**v1.0 target:** L4 Controlled Pilot  
**v1.0 final batch:** V1-07 — Final Validation + Wishket Proof  
**v1.0 batch state:** **CLAIMTRACE PROOF v1.0 CLOSED / FREEZE — HUMAN REVIEW PASSED**  
**Reviewed/tagged commit:** `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d`  
**Proof tag:** `v1.0-proof`  
**Post-v1 progression state:** **UPGRADE TRACK (selected 2026-11-12) — D7 reached / D8-01 measured and merged / D8-02 active: diagnose the real-LLM result / D9 queued, scope depends on D8-02**  
**Where to start reading:** Section 17 for the active upgrade track; Section 16 for the state at the first wrap-up; Sections 1-9 for the frozen v1.0 Proof; Sections 10-15 for the post-v1 ledger.

---

## 1. Goal and Product Boundary

Frozen v1.0 flow:

**ingest → parse → index → retrieve → ask → compare → decompose → review → verify source evidence**

Target: one analyst/reviewer on a trusted workstation or controlled on-premise environment, working with text-based Korean patent PDFs and source-verifiable analytical output.

ClaimTrace v1.0 does **not** provide legal advice and does not determine infringement, validity, novelty, equivalence, inventive step, patentability, or any other legal conclusion.

## 2. Human Review Closure

Human Review completed on 2026-08-22.

### Result

`PASS — FREEZE APPROVED`

The controlled-pilot Proof candidate at reviewed commit `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d` was reviewed against `main`, the public README, committed Proof assets, recent V1-07 PR history, and the documented executed verification boundary.

Human Review accepted the current bounded Proof claims because:

- the public README explicitly frames ClaimTrace as a controlled single-user/on-premise pilot;
- legal conclusions are explicit non-claims;
- synthetic retrieval and grounded-evaluation metrics are explicitly regression evidence, not general patent-analysis accuracy claims;
- citation resolvability is explicitly not semantic entailment or legal correctness;
- current real-local-model quality is explicitly `NOT RERUN` / not claimed for V1-07;
- six committed product screenshots, one architecture visual, and one committed golden-path WebM exist under `docs/proof/`;
- V1-07 Proof Package and final regression/evaluation work were merged after executed PR-visible evidence;
- no open implementation PR remained for the reviewed v1.0 boundary.

## 3. Verified v1.0 Capability Boundary

The frozen Proof supports the following bounded product claims:

- ingest text-based Korean patent PDFs;
- validate/store/extract page text with canonical source locators;
- deterministic claim parsing and dependency handling within the supported parser boundary;
- dense, lexical, and hybrid retrieval with source navigation;
- evidence-grounded Q&A with explicit insufficient-evidence behavior;
- target/reference claim comparison under strict reference-document scope;
- deterministic source-backed claim-element decomposition;
- append-only human review state separate from machine output;
- navigation from reviewed/generated analytical surfaces back to persisted source text;
- reproducible deterministic whole-product browser flow on the committed synthetic corpus.

## 4. Executed Evidence

The reviewed Proof package and public README record executed evidence including:

### Operational verification

- clean checkout + empty database migration: **GREEN**;
- Alembic `0001 → 0006 (head)` from an empty PostgreSQL database: **PASS**;
- deterministic whole-product browser golden path: **PASS**;
- backend database-free tier: **785 PASS**;
- PostgreSQL integration tier: **135 PASS / 0 skipped**;
- Ruff lint/format and frontend ESLint/TypeScript: **GREEN**;
- expected failure-state verification: **5 PASS**.

### Retrieval regression evaluation

Synthetic regression corpus: **26 claims / 19 queries**.

| Mode | Recall@1 | Recall@3 | Recall@5 | MRR@10 |
| --- | ---: | ---: | ---: | ---: |
| Dense | 0.7696 | 0.9265 | 0.9706 | 0.9608 |
| Lexical | 0.7402 | 0.8971 | 0.9118 | 0.9608 |
| Hybrid RRF | 0.7990 | 0.9265 | 0.9412 | 1.0000 |

These are synthetic regression metrics for reproducibility/ranking regressions, not benchmark-quality claims about general patent retrieval.

### Grounded deterministic evaluation

16 committed cases:

- structured output: `1.000`;
- answerability: `1.000`;
- insufficient-evidence precision / recall: `1.000 / 1.000`;
- citation resolution: `1.000`;
- statement citation coverage: `1.000`;
- evidence-ID validity: `1.000`;
- evidence selection precision / recall: `1.000 / 0.9167`;
- end-to-end success: `0.9375`;
- forbidden cross-document citations: `0`;
- hostile grounding payloads refused: **6 / 6**.

Known weak case `g01-single-storage` remains visible; end-to-end success is intentionally not represented as `1.000`.

## 5. Proof Assets

Committed buyer-facing Proof package:

- `docs/proof/architecture-v1.svg`
- `docs/proof/screenshots/01-documents.png`
- `docs/proof/screenshots/02-search-results.png`
- `docs/proof/screenshots/03-grounded-answer.png`
- `docs/proof/screenshots/04-comparison.png`
- `docs/proof/screenshots/05-source-highlight.png`
- `docs/proof/screenshots/06-human-review.png`
- `docs/proof/demo/claimtrace-golden-path.webm`
- `docs/proof/README.md`

These assets are generated from the deterministic repository proof flow and are not hand-authored product mockups.

## 6. Not Verified / Explicit Non-Claims

The following remain outside the approved v1.0 Proof claim boundary:

- legal correctness, infringement, validity, novelty, equivalence, inventive step, or patentability;
- benchmark-quality general patent retrieval performance;
- semantic entailment merely because a citation resolves to stored source text;
- OCR or scanned/image-only PDF recovery;
- universal Korean patent parsing correctness;
- current real-local-model quality for V1-07: GitHub-hosted evaluation had no local Ollama endpoint, so historical local-model runs remain historical only;
- authentication, RBAC, multi-tenancy, public-cloud deployment, Kubernetes, billing, or admin-console production readiness;
- production security/compliance certification.

## 7. Remaining Risks

- Synthetic deterministic Proof demonstrates workflow/provenance behavior, not general legal or semantic correctness.
- Retrieval/evaluation corpora are intentionally small and regression-oriented.
- Human review is part of the product boundary; machine decomposition is not reviewer judgement.
- Text-based PDF support only remains an intentional v1.0 limitation.

## 8. Release / Tag Status

**CLOSED / FREEZE VERIFIED.**

The remote annotated tag `v1.0-proof` exists and dereferences to reviewed commit:

`bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d`

The tag object is annotated with the message `ClaimTrace v1.0 Proof - Human Review PASS` and was created after Human Review approval. At closure reconciliation time, `main` was still exactly the reviewed commit, so no newer product/runtime change invalidated the reviewed boundary.

The tag is unsigned; signature verification is therefore **not** claimed. Tag existence and dereference to the reviewed commit are verified.

Authoritative closure state:

`CLAIMTRACE PROOF v1.0 CLOSED / FREEZE — HUMAN REVIEW PASSED`

No new v1.0 feature, evaluation, metric, screenshot, Issue, PR, release, or tag is required for this closure.

## 9. Closure Ledger

### Changed

- Human Review decision retained as `PASS — FREEZE APPROVED`;
- verified annotated tag `v1.0-proof` recorded;
- reviewed/tagged SHA `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d` recorded;
- authoritative state reconciled from tag-pending to `CLAIMTRACE PROOF v1.0 CLOSED / FREEZE — HUMAN REVIEW PASSED`;
- no product/runtime implementation changed.

### Actually Executed

- V1-00 through V1-07 implementation/verification work already executed through the repository's bounded Issue/PR lifecycle;
- final Human Review checked README, committed Proof assets, reviewed main state, and recent V1-07 merged PR evidence;
- remote `refs/tags/v1.0-proof` fetched;
- annotated tag object dereferenced;
- current `main` fetched and confirmed as the reviewed commit before closure reconciliation.

### Verified

- Human Review: **PASS**;
- reviewed/frozen commit: `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d`;
- remote annotated tag: `v1.0-proof`;
- tag dereference target: `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d`;
- existing executed operational, retrieval, grounded, provenance, and proof-package evidence remains the accepted Proof boundary;
- public Proof remains suitable for Wishket/freelance demonstration only within the limitations and non-claims in Sections 6–7.

### Not Verified

- all explicit non-claims in Section 6 remain unverified and must not be promoted to PASS;
- tag cryptographic signature is not verified because the annotated tag is unsigned;
- no new evaluation was run for closure because implementation/Proof packaging is frozen.

### Remaining Risks

- all limitations and risks in Sections 6–7 remain in force;
- closure does not convert regression evidence into legal, semantic, benchmark, security, or production-readiness claims.

### Exact Next Action

`FREEZE / no automatic v1.0 work`

Do not resume automatic ClaimTrace v1.0 development. Any future paid-delivery requirement, explicit new Proof requirement, or post-v1 scope must begin as a separately authorized work item outside this frozen v1.0 closure.

## 10. Post-v1 Progression Ledger

The frozen v1.0 baseline above remains immutable. Progression work is tracked separately and must not rewrite, move, or reinterpret `v1.0-proof`.

### Milestone P1 — Deterministic regression one-command reproducibility

**Status:** `ACCEPTED / MERGED`  
**Issue:** #33 — `Progression: make deterministic regression verification one-command reproducible`  
**PR:** #34  
**Accepted PR exact head:** `58a290d617f072947347462c47c86b9fb0cdf0a1`  
**Resulting main merge SHA:** `257b30918eaa219956e92ec8740e88f65ce6d469`

#### Changed

- added repository-native `make verify-deterministic-regression`;
- added PR-visible `Progression Deterministic Regression` workflow;
- verifier runs the existing public-safe synthetic retrieval evaluation with the deterministic fake embedding provider, the existing deterministic grounded evaluation, hostile grounding guardrails, and Ruff checks;
- verifier asserts a deterministic fake-provider regression baseline rather than reusing the frozen sentence-transformers quality metrics;
- no product/runtime capability, corpus, legal claim, model claim, Proof asset, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #34 exact head `58a290d617f072947347462c47c86b9fb0cdf0a1`:

- `Progression Deterministic Regression` run `33391315752`: **GREEN**;
- `General CI` run `33391315831`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33391315754`: **GREEN**;
- `V1-06 Clean Start Verification` run `33391315634`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33391315635`: **GREEN**;
- `V1-07 Proof Package` run `33391315633`: **GREEN**;
- first progression run on prior head failed because fake-provider execution was incorrectly compared against frozen sentence-transformers metrics; its uploaded artifact was inspected and the correction was limited to that executed mismatch.

#### Verified

- one command now exercises the existing deterministic retrieval/evidence regression path from a clean PR checkout;
- regression assertions fail on mismatched deterministic results rather than merely generating reports;
- current fake-provider baseline is explicitly plumbing/reproducibility evidence, not semantic retrieval quality;
- unresolved PR review threads at merge: `0`;
- Issue #33 auto-closed as `completed` after PR #34 merge;
- frozen v1.0 Proof tag and all Sections 6–7 non-claims remain unchanged.

#### Not Verified

- no new benchmark-quality patent retrieval performance is claimed;
- fake-provider dense/hybrid metrics do not establish semantic model quality;
- no new real-local-model evaluation was run;
- no legal, security-certification, OCR, auth, multi-tenant, cloud, or Kubernetes capability was added or verified.

#### Remaining Risks

- deterministic fake-provider regression is sensitive to intentional changes in deterministic retrieval plumbing and will require an evidence-backed baseline update if such a change is deliberately accepted;
- the synthetic corpora remain small and regression-oriented;
- citation resolution still proves source resolvability, not entailment or legal correctness.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P2 — Terminalize post-registration storage read failures

**Status:** `ACCEPTED / MERGED`  
**Issue:** #35 — `Progression: terminalize stored-file read failures during ingestion`  
**PR:** #36  
**Accepted PR exact head:** `ebcc642fdc51487edc8127ee674220789f37a2ca`  
**Resulting main merge SHA:** `5b02337d2d98c8c73e43b93cfe0b0fa567b7ac45`

#### Changed

- mapped post-registration `FileStorage.read(...)` `StorageError` into the existing `storage_failure` ingestion contract;
- the existing `_ParseRejected` / `_mark_failed` path now terminalizes the registered document as `FAILED` instead of allowing this failure to strand it in `PROCESSING`;
- added focused regression coverage for the client-safe error, terminal document state, persisted `error_code=storage_failure`, and safe completion event;
- corrected the recovery message after review so it does not recommend an identical-byte re-upload that digest deduplication would short-circuit;
- no OCR, parser semantics, retrieval, ranking, grounding, comparison, review, auth, cloud, legal capability, frozen Proof asset, metric, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #36 exact head `ebcc642fdc51487edc8127ee674220789f37a2ca`:

- `General CI` run `33457327009`: **GREEN**;
  - database-free backend tests: **PASS**;
  - PostgreSQL integration tests without skip fallback: **PASS**;
  - Ruff lint: **PASS**;
  - Ruff format check: **PASS**;
  - frontend ESLint and TypeScript typecheck: **PASS**;
- `Progression Deterministic Regression` run `33457327043`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33457326937`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33457326987`: **GREEN**;
- `V1-04 Claim Element Verification` run `33457327080`: **GREEN**;
- `V1-05 Human Review Verification` run `33457327034`: **GREEN**;
- `V1-06 Clean Start Verification` run `33457326989`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33457327006`: **GREEN**;
- `V1-06 Expected Failure States` run `33457327110`: **GREEN**;
- `V1-07 Final Evaluations` run `33457326971`: **GREEN**;
- `V1-07 Proof Package` run `33457327050`: **GREEN**.

#### Verified

- forced post-registration storage-read failure no longer leaks raw `StorageError` through the ingestion contract;
- the registered document reaches terminal `FAILED` with `error_code=storage_failure` through the tested service path;
- completion-event regression coverage checks `status=failed` and `error_code=storage_failure` and excludes the synthetic internal exception detail;
- current exact-head backend, PostgreSQL integration, lint/format, frontend, deterministic regression, clean-start, whole-product, failure-state, evaluation, and proof-package workflows are GREEN;
- the one review blocker about misleading retry guidance was corrected and its thread resolved;
- unresolved PR review threads at merge: `0`;
- Issue #35 auto-closed as `completed` after PR #36 merge;
- frozen v1.0 Proof tag and all Sections 6–7 non-claims remain unchanged.

#### Not Verified

- this milestone does not prove recovery/reprocessing of an already-failed deduplicated document; the message explicitly leaves that as operator recovery;
- no redesign of general database persistence failures or unrelated ingestion stages was attempted;
- no new benchmark, real-local-model, legal, OCR, auth, multi-tenant, cloud, Kubernetes, or security-certification claim is made.

#### Remaining Risks

- identical-byte re-upload of an already-failed document still follows existing digest deduplication behavior rather than an automatic reprocess path;
- other post-registration failure modes remain governed by their existing contracts and were not broadened in this milestone;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P3 — Terminalize page-persistence failures during ingestion

**Status:** `ACCEPTED / MERGED`  
**Issue:** #37 — `Progression: terminalize page-persistence failures during ingestion`  
**PR:** #38  
**Accepted PR exact head:** `26adfe4f82ccc724f7e46259a1e00e0ffb073971`  
**Resulting main merge SHA:** `5fd8ed6471203e831358c56bb0e749593b2fe92e`

#### Changed

- converted a failed page/completion persistence transaction into the existing client-safe `internal_error` ingestion contract after rollback;
- preserved the atomic guarantee that partial page rows and a false `COMPLETED` state do not survive the failed transaction;
- routed the registered document through the existing `_mark_failed` path so the terminal state becomes `FAILED` instead of remaining stranded in `PROCESSING`;
- preserved `document.id` before rollback so SQLAlchemy attribute expiration cannot trigger `MissingGreenlet` while logging the failure before terminalization;
- added focused deterministic regression coverage for rollback semantics, terminal state, safe error text, and completion-event evidence;
- aligned the pre-existing page-persistence regression with the new terminal failure contract;
- no OCR, retry/resume queue, parser semantics, retrieval, ranking, grounding, comparison, review, auth, cloud, legal capability, frozen Proof asset, metric, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #38 exact head `26adfe4f82ccc724f7e46259a1e00e0ffb073971`:

- `General CI` run `33468745009`: **GREEN**;
  - database-free backend tests: **PASS**;
  - PostgreSQL integration tests without skip fallback: **PASS**;
  - Ruff lint: **PASS**;
  - Ruff format check: **PASS**;
  - frontend ESLint and TypeScript typecheck: **PASS**;
- `Progression Deterministic Regression` run `33468745036`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33468745033`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33468745015`: **GREEN**;
- `V1-04 Claim Element Verification` run `33468745002`: **GREEN**;
- `V1-05 Human Review Verification` run `33468745037`: **GREEN**;
- `V1-06 Clean Start Verification` run `33468744967`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33468744989`: **GREEN**;
- `V1-06 Expected Failure States` run `33468745053`: **GREEN**;
- `V1-07 Final Evaluations` run `33468745001`: **GREEN**;
- `V1-07 Proof Package` run `33468745011`: **GREEN**;
- prior head `0cb21d1eb5bd54934b6f6352375c93116c5888b4` exposed a stale database-free test that still expected the old raw `RuntimeError` behavior; that test was corrected inside Issue #37;
- prior head `57757a4c5cdb61f51415d73094371797d73bf442` passed database-free and PostgreSQL integration tests but failed Ruff on an unused import in the new focused regression; that lint defect was removed before the accepted exact-head run.

#### Verified

- a forced page/completion persistence failure reaches the stable `DocumentIngestionError` / `internal_error` contract rather than leaking the raw database exception;
- the registered document reaches terminal `FAILED` through the tested service path;
- the modeled failed transaction leaves no partial `DocumentPage` rows and no false `COMPLETED` state;
- completion-event coverage checks `status=failed`, the stable error code, and absence of the synthetic database detail;
- exact-head database-free tests, real PostgreSQL integration, Ruff lint/format, frontend checks, deterministic regression, clean-start, whole-product, expected-failure, evaluation, and proof-package workflows are GREEN;
- the review P1 about SQLAlchemy rollback attribute expiration was fixed by preserving the document ID before rollback, and the review thread was resolved;
- unresolved PR review threads at merge: `0`;
- Issue #37 auto-closed as `completed` after PR #38 merge;
- frozen v1.0 Proof tag and all Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- this milestone does not add or verify automatic retry, resume, or reprocessing after a database outage;
- `internal_error` remains intentionally generic; no broader database error taxonomy was introduced;
- the forced failure is synthetic regression coverage and does not prove every PostgreSQL/network outage mode;
- no new benchmark, real-local-model, legal, OCR, auth, multi-tenant, cloud, Kubernetes, or security-certification claim is made.

#### Remaining Risks

- recovery after a terminal page-persistence failure remains operator-mediated;
- future persistence failure modes outside this bounded transaction may require their own evidence-backed contracts;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P4 — Terminalize processing-transition failures during ingestion

**Status:** `ACCEPTED / MERGED`  
**Issue:** #39 — `Progression: terminalize processing-transition failures during ingestion`  
**PR:** #40  
**Accepted PR exact head:** `8802c6e907c7a6608a8a34adccfe9d625a307bd5`  
**Resulting main merge SHA:** `1c2b4e7cfd9be9082929cec95c1ff5aff6965b5d`

#### Changed

- converted a failed post-registration `UPLOADED -> PROCESSING` commit into the existing client-safe `internal_error` ingestion contract;
- after rollback, the already-registered document is terminalized through `_mark_failed` when recovery persistence succeeds;
- added focused deterministic regression coverage that fails only the second commit and verifies terminal state, safe error text, and completion-event evidence;
- preserved duplicate-race handling, initial registration cleanup, storage-read/page-persistence behavior, parser/retrieval/grounding semantics, Proof assets, frozen metrics, and `v1.0-proof`.

#### Actually Executed

On PR #40 exact head `8802c6e907c7a6608a8a34adccfe9d625a307bd5`:

- `General CI` run `33472375086`: **GREEN**;
- `Progression Deterministic Regression` run `33472375078`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33472375090`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33472375071`: **GREEN**;
- `V1-04 Claim Element Verification` run `33472375077`: **GREEN**;
- `V1-05 Human Review Verification` run `33472375081`: **GREEN**;
- `V1-06 Clean Start Verification` run `33472375069`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33472375172`: **GREEN**;
- `V1-06 Expected Failure States` run `33472375112`: **GREEN**;
- `V1-07 Final Evaluations` run `33472375088`: **GREEN**;
- `V1-07 Proof Package` run `33472375076`: **GREEN**.

#### Verified

- the focused regression forces only the post-registration processing-transition commit to fail and verifies terminal `FAILED` with `internal_error` after modeled rollback/recovery persistence;
- the client-visible error and structured completion event exclude the synthetic database detail and report `status=failed` with the stable error code;
- exact-head General CI and all ten triggered progression/v1 regression workflows are GREEN;
- unresolved PR review threads at merge: `0`;
- Issue #39 auto-closed as `completed` after PR #40 merge;
- frozen v1.0 Proof tag and all Sections 6–7 non-claims remain unchanged.

#### Not Verified

- the forced second-commit failure itself is covered by a deterministic `StubSession`; no dedicated real-PostgreSQL fault-injection test was added for this exact failure point;
- General CI's real PostgreSQL integration tier passed and protects broader SQLAlchemy/PostgreSQL compatibility, but that alone is not treated as proof that every rollback/expiration behavior at this exact injected transition failure is covered;
- no automatic retry/resume/operator UI, OCR, parser/retrieval expansion, benchmark, real-local-model, legal, auth, multi-tenant, cloud, Kubernetes, or security-certification capability is claimed.

#### Remaining Risks

- terminalization still depends on the recovery persistence performed by `_mark_failed`; a simultaneous continued database outage can prevent that recovery commit, which remains an operator-visible failure rather than a durable retry path;
- exact real-database fault injection for the processing-transition commit remains a possible future hardening milestone only if concrete use/show/delivery value justifies it;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P5 — Reconcile ingestion failure documentation with accepted runtime behavior

**Status:** `ACCEPTED / MERGED`  
**Issue:** #41 — `Progression: reconcile ingestion failure documentation with accepted runtime behavior`  
**PR:** #42  
**Accepted PR exact head:** `ec8811613c36d1dc190a3f42bff0affc2cf483f4`  
**Resulting main merge SHA:** `343b7f23a0314395b8d83aa86646a42dd9516208`

#### Changed

- reconciled `docs/ARCHITECTURE.md` ingestion flow and failure table with accepted P2/P3/P4 runtime behavior;
- documented post-registration stored-file reads and the accepted terminal failure contracts for storage-read, processing-transition, and page/completion persistence failures;
- explicitly separated verified terminalization from unverified automatic retry/resume behavior and recorded that identical-byte deduplication does not itself re-run a failed ingestion;
- recorded the P4 evidence boundary: deterministic fault injection verified the service contract, but no dedicated real-PostgreSQL commit-fault injection was executed;
- added the already-existing `storage_failure` and `internal_error` HTTP 500 mappings to the ingestion error table;
- no product/runtime code, schema, Proof asset, frozen metric, legal/non-claim boundary, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #42 exact head `ec8811613c36d1dc190a3f42bff0affc2cf483f4`:

- compared the PR head to `main`: exactly one changed file, `docs/ARCHITECTURE.md`, with `+21/-7`;
- fetched and reviewed the exact-head architecture section after the commit, including all three reconciled failure paths and the retry/resume limitation text;
- cross-checked the documentation against current `services/ingestion.py` and `core/errors.py` on `main`;
- reviewed the PR patch and recorded a bounded review; unresolved review threads at merge: `0`;
- merged PR #42 with an expected-head SHA guard;
- confirmed Issue #41 auto-closed as `completed`;
- re-fetched the annotated `v1.0-proof` tag and dereferenced it to the unchanged reviewed commit `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d`.

#### Verified

- architecture documentation no longer states that page/completion persistence failure necessarily leaves a document stranded in `processing`;
- P2 storage-read and P4 processing-transition failure semantics are now represented alongside P3 page/completion persistence semantics;
- `storage_failure` and `internal_error` remain mapped to HTTP 500 in the current error taxonomy;
- documentation explicitly avoids claiming background retry/resume or automatic identical-byte reprocessing;
- documentation explicitly avoids overstating P4 as real-PostgreSQL fault-injection evidence;
- PR scope remained documentation-only and the frozen v1.0 tag target remained unchanged.

#### Not Verified

- no new runtime test suite or PR workflow executed on PR #42 because the repository's current General CI path filter excludes `docs/**`, and no dedicated documentation-lint workflow exists;
- this milestone therefore verifies repository/document consistency, not new runtime behavior;
- no dedicated real-PostgreSQL commit-fault injection was added or run for P4;
- no automatic retry/resume/operator recovery mechanism was added or verified;
- all frozen v1.0 non-claims remain unverified.

#### Remaining Risks

- future runtime changes can make architecture text stale again unless documentation reconciliation is kept inside the same accepted change lifecycle;
- ingestion recovery after terminal failure remains operator-mediated and is not a durable retry mechanism;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P6 — Reconcile roadmap with accepted v1.0 capability state

**Status:** `ACCEPTED / MERGED`  
**Issue:** #43 — `Progression: reconcile roadmap with accepted v1.0 capability state`  
**PR:** #44  
**Accepted PR exact head:** `23363ed4848fe304f4d8202007d4579837c863b6`  
**Resulting main merge SHA:** `7230da037e9132f3ca074c7b6bddad14a8acb0fe`

#### Changed

- reconciled `docs/ROADMAP.md` so Phase 2C and Phase 5A are no longer presented as future/unimplemented despite being inside the frozen accepted v1.0 capability boundary;
- described claim decomposition, append-only review, source navigation, and target/reference comparison only within the controlled-pilot/source-verifiable/non-legal boundary;
- explicitly marked Phase 3B description retrieval/reranking as future/unverified;
- preserved OCR, auth/RBAC, multi-tenancy, cloud production readiness, legal determinations, benchmark-quality retrieval, and other frozen non-claims as unverified/out of scope;
- no runtime, schema, evaluation, Proof asset, frozen metric, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #44 exact head `23363ed4848fe304f4d8202007d4579837c863b6`:

- verified the PR changed exactly one file: `docs/ROADMAP.md`;
- reviewed the exact-head patch against the current MASTER capability and non-claim sections;
- narrowed an initially over-broad roadmap rewrite before acceptance so unrelated historical sections were not unnecessarily rewritten;
- confirmed unresolved PR review threads: `0`;
- confirmed the docs-only exact head triggered no GitHub Actions workflow under the repository's current path filters;
- merged PR #44 with expected-head SHA guard;
- confirmed Issue #43 auto-closed as `completed`.

#### Verified

- ROADMAP no longer marks accepted v1.0 claim decomposition/review or claim comparison as `next`;
- ROADMAP now keeps the accepted comparison/decomposition/review/source-navigation claims inside the same controlled-pilot and non-legal boundary as the MASTER;
- Phase 3B remains explicitly future/unverified rather than being promoted to completion;
- PR scope remained one documentation file and no runtime PASS claim was created by this milestone;
- frozen v1.0 evidence, limitations, non-claims, and tag target remain authoritative and unchanged.

#### Not Verified

- no new runtime suite or PR workflow executed for PR #44 because the docs-only change did not match current workflow path filters;
- this milestone verifies repository/document consistency only, not new executable behavior;
- no description retrieval/reranking, OCR, auth/RBAC, multi-tenancy, cloud production readiness, legal conclusion, benchmark-quality retrieval, or security certification was added or verified.

#### Remaining Risks

- roadmap text can become stale again if future accepted capability changes are not reconciled in the same lifecycle;
- documentation consistency does not replace executable verification for future runtime changes;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P7 — Remove stale duplicate Phase 5 roadmap contract

**Status:** `ACCEPTED / MERGED`  
**Issue:** #45 — `Progression: remove stale duplicate Phase 5 roadmap contract`  
**PR:** #46  
**Accepted PR exact head:** `22788c56380da6d4379fc02ac7142c1865c212b6`  
**Resulting main merge SHA:** `8bde1cd6a0d8532bbf34663f313bf4784b8992b7`

#### Changed

- removed only the stale duplicate generic `Phase 5 - Claim decomposition and evidence comparison` section from `docs/ROADMAP.md`;
- preserved completed Phase 2C / Phase 5A wording, Phase 3B future/unverified status, Phase 6, the controlled-pilot boundary, frozen non-claims, Proof evidence, metrics, and `v1.0-proof`;
- no runtime, schema, evaluation corpus, Proof asset, metric, or legal/product capability changed.

#### Actually Executed

On PR #46 exact head `22788c56380da6d4379fc02ac7142c1865c212b6`:

- confirmed the PR changed exactly one file, `docs/ROADMAP.md`, with `+0/-22`;
- reviewed the merged commit patch and verified it removes only the stale duplicate Phase 5 block;
- confirmed PR #46 merged to `main` as `8bde1cd6a0d8532bbf34663f313bf4784b8992b7`;
- confirmed Issue #45 closed as `completed`;
- no runtime/evaluation workflow evidence was promoted from this docs-only change.

#### Verified

- ROADMAP no longer represents accepted decomposition/comparison capability both as completed and as a second future generic Phase 5 contract;
- PR scope remained documentation-only and bounded to the stale duplicate block;
- Issue #45 lifecycle is complete through merge/close;
- frozen v1.0 Proof baseline and Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- no new runtime or evaluation PASS is claimed from PR #46;
- no description retrieval/reranking, OCR, auth/RBAC, multi-tenancy, cloud production readiness, legal conclusion, benchmark-quality retrieval, or security certification was added or verified;
- documentation consistency does not establish new executable behavior.

#### Remaining Risks

- roadmap/documentation can become stale again if future accepted changes are not reconciled in the same lifecycle;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P8 — Retry failed ingestion from persisted original

**Status:** `ACCEPTED / MERGED`  
**Issue:** #47 — `Progression: retry failed ingestion from the persisted original`  
**PR:** #48  
**Accepted PR exact head:** `f7b813ac0863b547ebea9ec518d908b1cc6a4642`  
**Resulting main merge SHA:** `df3c4df0d46d6e941b34e50ff421721afab69f82`

#### Changed

- added an explicit operator-driven `POST /api/v1/documents/{id}/retry` recovery endpoint for existing terminal `FAILED` documents;
- retry reuses the existing document row, SHA-256 digest, storage key, and persisted original bytes and does not accept a replacement upload;
- added stable `document_retry_not_allowed` / HTTP 409 behavior for non-failed document states;
- retry transitions the existing row through `PROCESSING` and reuses the existing parser and atomic page-persistence path; successful retry clears prior ingestion error metadata;
- added focused database-free and real-PostgreSQL integration coverage for same-row recovery, source page persistence, and non-failed rejection;
- documented the operator-driven recovery boundary without claiming a worker, queue, automatic retry policy, OCR recovery, or production resilience;
- no schema migration, retrieval/ranking, grounding/comparison/review semantics, Proof asset, frozen metric, legal claim, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #48 exact head `f7b813ac0863b547ebea9ec518d908b1cc6a4642`:

- `General CI` run `33634178261`: **GREEN**;
  - database-free backend tests: **PASS**;
  - PostgreSQL integration tests without skip fallback: **PASS**;
  - Ruff lint/format: **PASS**;
  - frontend ESLint and TypeScript typecheck: **PASS**;
- `Progression Deterministic Regression` run `33634178253`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33634178277`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33634178199`: **GREEN**;
- `V1-04 Claim Element Verification` run `33634178221`: **GREEN**;
- `V1-05 Human Review Verification` run `33634178295`: **GREEN**;
- `V1-06 Clean Start Verification` run `33634178168`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33634178222`: **GREEN**;
- `V1-06 Expected Failure States` run `33634178192`: **GREEN**;
- `V1-07 Final Evaluations` run `33634178342`: **GREEN**;
- `V1-07 Proof Package` run `33634178197`: **GREEN**;
- reviewed the exact-head five-file diff and confirmed unresolved review threads: `0`;
- merged PR #48 with expected-head SHA guard and confirmed Issue #47 auto-closed as `completed`.

#### Verified

- a supported stored text PDF can be retried from `FAILED` to `COMPLETED` without creating a second document row or accepting replacement bytes;
- real-PostgreSQL integration coverage verifies one persisted document row, unchanged digest/storage key, cleared prior error metadata, and persisted source-verifiable page rows after successful retry;
- non-failed retry is rejected with stable HTTP 409 / `document_retry_not_allowed` behavior;
- retry remains explicit/operator-driven and reuses the existing ingestion parser/page-persistence contracts;
- exact-head General CI and all ten additional triggered progression/v1 workflows are GREEN;
- frozen v1.0 Proof baseline, Sections 6–7 limitations/non-claims, and reviewed tag boundary remain unchanged.

#### Not Verified

- no background worker, automatic retry scheduling, durable retry queue, or automatic outage recovery was added or verified;
- no frontend/operator retry control was added; the accepted recovery primitive is API/service-level;
- no exhaustive fault injection proves every concurrent storage/network/database outage during retry;
- OCR/scanned-PDF recovery remains unsupported;
- no new legal, benchmark-quality retrieval, real-local-model, auth/RBAC, multi-tenant, cloud/Kubernetes, or security-certification claim is made.

#### Remaining Risks

- retry depends on the persisted original still being readable and on the underlying storage/database fault being recovered;
- the recovery action is operator-driven and API-level rather than a production job system;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P9 — Expose failed-ingestion retry in the Documents UI

**Status:** `ACCEPTED / MERGED`  
**Issue:** #49 — `Progression: expose failed-ingestion retry in the documents UI`  
**PR:** #50  
**Accepted PR exact head:** `abf99f327f106fe5665feab02d7f8bcdfd259d99`  
**Resulting main merge SHA:** `c021428639df3756346abfee81759782558a2e5c`

#### Changed

- connected the accepted P8 `POST /api/v1/documents/{id}/retry` contract to the existing Documents UI through the existing Next.js server-side API boundary;
- rendered `Retry ingestion` only for documents whose current state is `failed`;
- successful retry revalidates the documents list and document detail so the same document can render as `completed` without its prior failure metadata or retry affordance;
- retry failure surfaces only the API's client-safe `detail` and keeps the failed document retryable;
- after review, post-registration upload failures that return a persisted failed document now revalidate `/documents`, so the retry affordance appears without a manual reload;
- added a deterministic mock-API + actual Next server-action + Playwright verifier and a PR-visible `Progression Retry UI Verification` workflow;
- no schema migration, backend retry semantics, automatic/background retry policy, OCR support, retrieval/grounding/comparison/review semantics, frozen Proof asset, metric, legal claim, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #50 exact head `abf99f327f106fe5665feab02d7f8bcdfd259d99`:

- `Progression Retry UI Verification` run `33641883472`: **GREEN**;
- `General CI` run `33641883477`: **GREEN**;
  - frontend ESLint and TypeScript typecheck: **PASS**;
  - database-free backend tests: **PASS**;
  - PostgreSQL integration tests without skip fallback: **PASS**;
  - Ruff lint/format: **PASS**;
- `V1-03 Comparison UI Verification` run `33641883460`: **GREEN**;
- `V1-05 Human Review Verification` run `33641883465`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33641883385`: **GREEN**;
- `V1-07 Proof Package` run `33641883418`: **GREEN**;
- the first retry-UI verifier run exposed an incorrect test-harness API environment variable; the harness was corrected to use the application's actual `API_INTERNAL_BASE_URL` contract;
- the next verifier iteration exposed nondeterministic dev-server cleanup in the harness; it was narrowed to direct Next process spawning plus explicit mock-server connection cleanup before acceptance;
- review found that a newly persisted failed upload could return before list revalidation; that same-gap defect was fixed on the accepted exact head and the thread resolved after exact-head verification;
- PR #50 was squash-merged with an expected-head SHA guard and Issue #49 auto-closed as `completed`.

#### Verified

- deterministic browser evidence shows a failed document has the retry affordance while an already-completed document does not;
- the first modeled retry failure displays only the client-safe API detail and leaves the same failed document retryable;
- the second modeled retry succeeds on the same document, refreshes the list to `completed`, removes the prior failure message, and removes the retry affordance;
- exact-head General CI plus the relevant existing comparison, review, whole-product, and Proof-package workflows are GREEN;
- unresolved PR review threads at merge: `0`;
- Issue #49 lifecycle completed through merge/close;
- frozen v1.0 Proof boundary and Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- the new browser verifier uses a deterministic mock API; it verifies the UI/server-action contract but does not establish production infrastructure resilience;
- P8 remains the authoritative real-PostgreSQL evidence for same-row backend retry behavior;
- no background worker, automatic retry scheduling, batch recovery, OCR/scanned-PDF recovery, auth/RBAC, multi-tenancy, cloud/Kubernetes readiness, legal conclusion, benchmark-quality retrieval, or security certification was added or verified.

#### Remaining Risks

- retry remains operator-driven and depends on the persisted original plus the underlying storage/database condition being recoverable;
- repeated retry can still fail safely when the underlying cause remains unresolved;
- deterministic browser coverage does not replace production deployment/resilience evidence;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P10 — Verify failed-ingestion retry through the real web/API/PostgreSQL path

**Status:** `ACCEPTED / MERGED`  
**Issue:** #51 — `Progression: verify failed-ingestion retry through the real web/API/PostgreSQL path`  
**PR:** #52  
**Accepted PR exact head:** `198d322d8e0e66682e21f1715993c412e3074598`  
**Resulting main merge SHA:** `c1f82bba3cfe2e899939ed300d456d6e60b1c428`

#### Changed

- added a bounded deterministic integration proof for the already accepted P8/P9 retry contract;
- the verifier seeds one synthetic terminal `FAILED` document plus its persisted original into real PostgreSQL/storage, starts the real FastAPI service and Next.js UI, and drives the retry through Playwright;
- retry therefore traverses the existing Documents UI → Next.js server action → real `POST /api/v1/documents/{id}/retry` endpoint → PostgreSQL/persisted storage path → UI refresh;
- no product/runtime behavior, schema, retry policy, OCR support, retrieval/grounding/comparison/review semantics, Proof asset, metric, legal claim, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #52 exact head `198d322d8e0e66682e21f1715993c412e3074598`, all 12 triggered PR workflows completed successfully:

- `Progression Real Retry Integration` run `33648094953`: **GREEN**;
- `General CI` run `33648095211`: **GREEN**;
- `Progression Deterministic Regression` run `33648095178`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33648095118`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33648095251`: **GREEN**;
- `V1-04 Claim Element Verification` run `33648095219`: **GREEN**;
- `V1-05 Human Review Verification` run `33648095233`: **GREEN**;
- `V1-06 Clean Start Verification` run `33648095069`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33648095145`: **GREEN**;
- `V1-06 Expected Failure States` run `33648095249`: **GREEN**;
- `V1-07 Final Evaluations` run `33648094907`: **GREEN**;
- `V1-07 Proof Package` run `33648095338`: **GREEN**;
- PR #52 was merged and Issue #51 closed as `completed`.

#### Verified

- the real-stack browser proof exercises the accepted operator retry through the actual web/server-action/API/PostgreSQL/storage boundary rather than a mock API;
- successful retry keeps the same document ID, SHA-256 digest, and storage key, persists the expected source pages, clears failure metadata, reaches `COMPLETED`, and creates no duplicate document row;
- exact-head CI/regression/proof workflows are GREEN;
- this milestone adds integration evidence only and does not broaden the accepted retry feature contract;
- frozen v1.0 Proof baseline and Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- this controlled integration proof does not establish production infrastructure resilience or generalized retry reliability across arbitrary storage/network/database outages;
- no background worker, automatic retry scheduling, durable retry queue, batch recovery, OCR/scanned-PDF recovery, auth/RBAC, multi-tenancy, cloud/Kubernetes readiness, legal conclusion, benchmark-quality retrieval, or security certification was added or verified.

#### Remaining Risks

- retry still depends on a readable persisted original and a recoverable underlying failure condition;
- the proof is deterministic controlled-pilot integration evidence, not a production resilience benchmark;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P11 — Recover required evidence for the known g01 storage question

**Status:** `ACCEPTED / MERGED`  
**Issue:** #53 — `Progression: recover required evidence for the known g01 storage question`  
**PR:** #54 — `Diagnose and recover g01 required evidence`  
**Accepted PR exact head:** `3ec421b6b65ae4927f758ae61d502cdae2b4086b`  
**Resulting main merge SHA:** `17f09cc0827df8cee75cca15f32208c43c1dd866`

#### Changed

- added a conservative term-level `pg_trgm` eligibility fallback for multi-word lexical queries while preserving the existing whole-query ranking score;
- term-level similarity can admit a locally strong Korean token match into the candidate set, but it does not add a second ranking score scale;
- the accepted deterministic regression now pins the previously weak `g01-single-storage` case to include required evidence `collector#1` without changing the committed g01 question or label;
- deterministic grounded selection recall and end-to-end success are pinned at `1.0`, with forbidden cross-document citations remaining `0`;
- no case-ID special handling, hard-coded evidence injection, schema change, legal capability, Proof asset, frozen v1.0 metric rewrite, or `v1.0-proof` movement was introduced.

#### Actually Executed

On PR #54 exact head `3ec421b6b65ae4927f758ae61d502cdae2b4086b`, all 11 triggered PR workflows completed successfully:

- `Progression Deterministic Regression` run `33673845406`: **GREEN**;
- `General CI` run `33673845405`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33673845449`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33673845393`: **GREEN**;
- `V1-04 Claim Element Verification` run `33673845463`: **GREEN**;
- `V1-05 Human Review Verification` run `33673845385`: **GREEN**;
- `V1-06 Clean Start Verification` run `33673845421`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33673845555`: **GREEN**;
- `V1-06 Expected Failure States` run `33673845455`: **GREEN**;
- `V1-07 Final Evaluations` run `33673845434`: **GREEN**;
- `V1-07 Proof Package` run `33673845395`: **GREEN**;
- PR #54 was squash-merged and Issue #53 closed as `completed`.

#### Verified

- exact-head deterministic execution requires `g01-single-storage` to succeed end-to-end and cite `collector#1`;
- all committed grounded cases are required to remain end-to-end successful under the accepted deterministic fake-provider gate;
- deterministic grounded selection recall is `1.0`, end-to-end success is `1.0`, and forbidden citation count is `0`;
- retrieval correction is general query-term eligibility logic rather than case-specific behavior;
- all triggered exact-head CI, regression, review, failure-state, evaluation, and Proof-package workflows are GREEN;
- frozen v1.0 Proof baseline and Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- deterministic fake-provider success is regression/reproducibility evidence, not benchmark-quality general Korean patent retrieval accuracy;
- the term-level trigram fallback is not a Korean morphological analyser and does not establish synonym resolution or general semantic retrieval quality;
- no new real-local-model evaluation, legal conclusion, OCR support, auth/RBAC, multi-tenancy, cloud/Kubernetes readiness, or security certification was added or verified.

#### Remaining Risks

- term-level substring/trigram eligibility can admit coincidental matches; the existing ranking/fusion path remains responsible for final ordering;
- the synthetic grounded corpus remains small and regression-oriented;
- frozen Section 6 non-claims and controlled-pilot limitations remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P12 — Bound Korean term-level lexical fallback with negative regression coverage

**Status:** `ACCEPTED / MERGED`  
**Issue:** #55 — `Progression: bound Korean term-level lexical fallback with negative regression coverage`  
**PR:** #56 — `Bound Korean term-level lexical fallback`  
**Accepted PR exact head:** `b2f046928300c50ebada8ab219fe9a9a7ed4750e`  
**Resulting main merge SHA:** `07f4857ec43e2d2786528f80b75f28dc2dbabf49`

#### Changed

- added focused real-PostgreSQL regression coverage for the P11 term-level `pg_trgm` eligibility fallback;
- the positive synthetic case proves a Korean particle-variant term can meet the accepted `0.60` term-level eligibility threshold while whole-query/FTS/phrase gates remain below eligibility;
- the negative synthetic case proves an unrelated weak term below `0.60` does not admit the same candidate through the fallback;
- kept the existing deterministic g01 acceptance gate and P11 runtime/scoring behavior unchanged;
- no retrieval runtime code, ranking score, threshold, corpus label, schema, legal capability, Proof asset, frozen metric, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #56 exact head `b2f046928300c50ebada8ab219fe9a9a7ed4750e`, all 11 triggered PR workflows completed successfully:

- `V1-06 Expected Failure States` run `33702436593`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33702436511`: **GREEN**;
- `V1-06 Clean Start Verification` run `33702436447`: **GREEN**;
- `Progression Deterministic Regression` run `33702436528`: **GREEN**;
- `V1-04 Claim Element Verification` run `33702436444`: **GREEN**;
- `V1-07 Final Evaluations` run `33702436578`: **GREEN**;
- `General CI` run `33702436449`: **GREEN**;
- `V1-05 Human Review Verification` run `33702436450`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33702436517`: **GREEN**;
- `V1-07 Proof Package` run `33702436489`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33702436512`: **GREEN**;
- PR #56 was squash-merged and Issue #55 closed as `completed`.

#### Verified

- the P11 term-level fallback now has executable positive and negative PostgreSQL boundary coverage rather than only the g01 success regression;
- the negative case prevents a weak unrelated Korean term from being treated as eligible solely through the term-level fallback at the accepted threshold;
- the existing g01 deterministic acceptance remains GREEN on the accepted exact head;
- exact-head General CI, deterministic regression, comparison, review, clean-start, whole-product, failure-state, final-evaluation, and Proof-package workflows are GREEN;
- PR #56 changed one test file only (`+109/-0`), so accepted runtime retrieval/scoring/threshold behavior remained unchanged;
- frozen v1.0 Proof baseline and Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- the focused positive/negative cases do not establish general Korean morphology, synonym handling, semantic retrieval quality, or benchmark-quality patent retrieval performance;
- the `0.60` trigram threshold is preserved as an accepted regression boundary, not proven globally optimal;
- no new real-local-model evaluation, legal conclusion, OCR support, auth/RBAC, multi-tenancy, cloud/Kubernetes readiness, or security certification was added or verified.

#### Remaining Risks

- term-level trigram matching remains a bounded lexical heuristic and can still have corpus-dependent false positives/negatives outside the committed regression cases;
- the synthetic regression corpora remain intentionally small and are not a general patent-search benchmark;
- frozen Section 6 non-claims and controlled-pilot limitations remain in force.

#### Exact Next Action

`Run one bounded Progression Review from current main. If a concrete use/show/delivery milestone with executable acceptance exists, create exactly one Issue before implementation; otherwise remain enabled in lightweight HOLD/no-mutation mode.`

### Milestone P13 — Terminalize recoverable claim-graph persistence failures

**Status:** `ACCEPTED / MERGED`  
**Issue:** #57 — `Progression: terminalize claim-graph persistence failures`  
**PR:** #58 — `Terminalize recoverable claim graph persistence failures`  
**Accepted PR exact head:** `3f5df0636211d6068292bec6378346bef3868a42`  
**Resulting main merge SHA:** `00f297813f56245a0287057d38f19504dd664539`

#### Changed

- when the claim graph/final-status commit fails but recovery persistence is available, the existing parse result is terminalized as `FAILED` with stable `internal_error` semantics instead of being left in `PROCESSING`;
- the failed graph transaction is rolled back before the recovery state is persisted, so no partial successful graph is accepted;
- client-facing failure text is bounded and does not expose the synthetic database exception detail;
- preserved the parse-result ID before `AsyncSession.rollback()` so post-rollback logging does not touch an expired ORM attribute and trigger `MissingGreenlet`;
- added focused regression coverage for the recoverable persistence failure and in-place retry of the same parser-version result;
- no schema, parser-rule expansion, retrieval/ranking behavior, legal capability, Proof asset, frozen metric, or `v1.0-proof` tag changed.

#### Actually Executed

On PR #58 exact head `3f5df0636211d6068292bec6378346bef3868a42`, all 11 triggered PR workflows completed successfully:

- `V1-04 Claim Element Verification` run `33742446721`: **GREEN**;
- `Progression Deterministic Regression` run `33742446619`: **GREEN**;
- `V1-06 Clean Start Verification` run `33742446625`: **GREEN**;
- `V1-06 Expected Failure States` run `33742446706`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `33742446621`: **GREEN**;
- `V1-07 Final Evaluations` run `33742446563`: **GREEN**;
- `General CI` run `33742446571`: **GREEN**;
- `V1-05 Human Review Verification` run `33742446498`: **GREEN**;
- `V1-03 Comparison UI Verification` run `33742446599`: **GREEN**;
- `V1-07 Proof Package` run `33742446622`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `33742446598`: **GREEN**;
- review raised a P1 rollback-expiration blocker on the earlier implementation; exact head `3f5df063...` captures `result.id` before rollback, and the review thread was explicitly reconciled before merge;
- PR #58 was squash-merged with an expected-head SHA guard and Issue #57 auto-closed as `completed`.

#### Verified

- a modeled graph/final-status persistence failure no longer strands the existing parse result in `PROCESSING` when the recovery commit succeeds;
- the same parse result reaches terminal `FAILED / internal_error`, and the client-visible message excludes the synthetic database exception detail;
- the source `Document` remains `COMPLETED`, preserving separation between successful ingestion and parse persistence failure;
- the existing failed-result parser-version retry contract remains in-place and executable under the focused regression;
- exact-head General CI and all ten additional triggered progression/v1 workflows are GREEN;
- the SQLAlchemy rollback-expiration review blocker was corrected before merge;
- Issue #57 lifecycle completed through guarded merge/close;
- frozen v1.0 Proof baseline and Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- if the recovery commit also fails, durable terminalization is not claimed; continued database failure may still leave an operator-visible incomplete state;
- the forced persistence failure is bounded regression evidence, not a general PostgreSQL/network resilience benchmark;
- no background retry queue, automatic outage recovery, OCR/scanned-PDF recovery, auth/RBAC, multi-tenancy, public-cloud/Kubernetes readiness, legal conclusion, benchmark-quality retrieval, or security certification was added or verified.

#### Remaining Risks

- parser recovery still depends on the underlying database becoming writable for the recovery commit;
- this milestone closes the known claim-graph persistence blocker but does not justify further isolated persistence permutations absent a concrete pilot/handoff blocker;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Perform the required destination review for D1 before opening any new milestone. If the controlled-pilot destination is sufficiently covered, record DESTINATION REACHED — CONTROLLED PILOT and prefer coherent D2 handoff packaging over further isolated persistence/retrieval fault permutations.`

## 11. Destination Review

### D1 — L4 Controlled ClaimTrace Pilot

**Status:** `DESTINATION REACHED — CONTROLLED PILOT`

The accepted repository evidence now sufficiently covers the D1 destination for one analyst/reviewer on a trusted workstation or controlled on-premise environment:

- clean checkout / empty-database migration and deterministic whole-product execution are already verified;
- supported text-based Korean patent PDFs can be ingested into source-verifiable persisted page text;
- deterministic claim parsing/dependency handling is inside the accepted boundary, with recoverable ingestion and claim-graph persistence failures terminalized through bounded client-safe contracts;
- explicit operator retry for failed ingestion is available in the Documents UI and has real web/API/PostgreSQL/storage integration evidence;
- hybrid retrieval, grounded ask, target/reference comparison, deterministic decomposition, append-only human review, and navigation back to persisted source evidence are covered by the frozen controlled-pilot Proof and continuing regression workflows;
- deterministic one-command regression plus exact-head CI/evaluation/proof workflows provide reproducible evidence for the supported synthetic/public-safe boundary;
- proof screenshots, architecture visual, source-highlight evidence, human-review evidence, and the golden-path WebM are committed and reproducible.

This destination decision does **not** broaden the product claim boundary. OCR/scanned-PDF recovery, legal conclusions, benchmark-quality general retrieval/semantic correctness, authentication/RBAC/multi-tenancy, public-cloud/Kubernetes readiness, private/customer corpus requirements, and security/compliance certification remain unverified and out of scope.

### D2 — Delivery-ready Controlled Pilot Handoff

**Status:** `NOT YET ACCEPTED`

Current repository evidence is strong but fragmented across clean-start, retry, whole-product, evaluation, and Proof-package workflows. No repository-native single handoff/acceptance path was found that coherently guides an operator from clean setup/migration through supported ingest/recovery, retrieve/ask/compare/decompose, human review, source navigation, and a bounded reviewer-facing evidence/provenance package with explicit limitations.

That coherence gap is the next justified progression axis. It is a delivery/demo friction problem, not another ingestion/persistence fault permutation and not a request for new legal or semantic capability.

### Exact Next Action

`Open exactly one bounded D2 handoff milestone only if its acceptance reuses existing supported flows/assets and produces a coherent clean-environment operator/reviewer handoff path. Do not open another isolated persistence/retrieval proof milestone.`

### Milestone P14 — Package delivery-ready controlled pilot handoff

**Status:** `ACCEPTED / MERGED`  
**Issue:** #59 — `Progression: package a delivery-ready controlled pilot handoff`  
**PR:** #60 — `Package delivery-ready controlled pilot handoff`  
**Accepted PR exact head:** `2fa7dbefd63ea7787165c50be7c31894da358ec1`  
**Resulting main merge SHA:** `e4c21c3e5d506ab3839a071d9995884480c8355e`

#### Changed

- added a repository-native controlled-pilot handoff entry point that reuses existing clean-start, supported failed-ingestion recovery, deterministic whole-product, source-navigation, human-review, and Proof-package assets instead of adding another product/error capability;
- extracted the already-accepted real web/API/PostgreSQL retry proof into a reusable verifier and orchestrated it with clean setup/migration and deterministic whole-product verification;
- added a reviewer-facing evidence/provenance output with committed Proof-asset SHA-256 hashes and an explicit bounded limitations statement;
- added an exact-head PR workflow that executes the coherent handoff and uploads the generated evidence package;
- documented clean-host prerequisites, including Docker Compose plus Node.js 22+ and npm for the reused browser verifier;
- no OCR/scanned-PDF recovery, retrieval/parser/grounding expansion, auth/RBAC/multi-tenancy, cloud/Kubernetes, private-corpus requirement, legal conclusion capability, general semantic benchmark claim, frozen Proof rewrite, or `v1.0-proof` movement was introduced.

#### Actually Executed

On PR #60 exact head `2fa7dbefd63ea7787165c50be7c31894da358ec1`:

- `General CI` run `33770691441`: **GREEN**;
- `Progression Controlled Pilot Handoff` run `33770691476`: **GREEN**;
- the handoff job checked out the exact PR head, provisioned Node.js, executed the delivery-ready controlled-pilot handoff, verified bounded report language, uploaded the handoff evidence artifact, and tore down runtimes successfully;
- generated artifact `controlled-pilot-handoff-2fa7dbefd63ea7787165c50be7c31894da358ec1` was uploaded as artifact ID `9899812446`, digest `sha256:74a1ba0862e101104224e4f7e8091d2b94d34aa2e4f9cad79744bfeac86661ae`;
- downloaded artifact contents were inspected: `README.md`, `proof-assets.sha256`, and `handoff-report.sha256` were present; the report recorded PASS for clean setup/migration, supported failed-ingestion operator recovery, deterministic whole-product analyst/reviewer flow, and present+hashed source-navigation/human-review Proof assets;
- review raised one P2 documentation blocker because the original local prerequisite text omitted Node.js/npm; exact head `2fa7dbef...` corrected the documentation to require Node.js 22+ and npm, and the review thread was reconciled before merge;
- PR #60 was squash-merged with an expected-head SHA guard;
- Issue #59 auto-closed as `completed`.

#### Verified

- one repository-native documented command now packages the supported clean setup/migration → ingest/recovery → retrieve/ask/compare/decompose → human review → source navigation → evidence-handoff path using existing accepted public-safe/synthetic flows;
- exact-head General CI and the dedicated controlled-pilot handoff workflow are GREEN;
- the generated reviewer-facing package contains deterministic evidence hashes and explicit limitations, including that citation/source resolution is not semantic entailment or legal correctness;
- the package explicitly makes no infringement, validity, novelty, equivalence, inventive-step, patentability, or other legal determination;
- exact-head evidence artifact generation is PR-visible and tied to the accepted commit;
- Issue #59 lifecycle completed through guarded merge/close;
- frozen v1.0 Proof baseline and Sections 6–7 limitations/non-claims remain unchanged.

#### Not Verified

- the handoff does not establish OCR/scanned-PDF recovery, production infrastructure resilience, authentication/RBAC/multi-tenancy, public-cloud/Kubernetes readiness, private/customer corpus behavior, security/compliance certification, benchmark-quality general patent retrieval, semantic entailment, or legal correctness;
- the generated artifact is bounded controlled-pilot delivery evidence, not a production certification package;
- Node.js remains an explicit clean-host prerequisite rather than being containerized by this milestone.

#### Remaining Risks

- operator handoff still assumes the documented trusted-workstation/on-premise environment and supported text-based/public-safe input boundary;
- handoff reproducibility depends on the documented Docker Compose and Node.js/npm prerequisites;
- all frozen v1.0 limitations and non-claims remain in force.

#### Exact Next Action

`Perform the D2 destination review. If D2 is accepted, do not open another automatic milestone unless a farther destination can be chosen without OCR/scanned-PDF recovery, general legal/semantic claims, auth/RBAC/multi-tenancy, public cloud/Kubernetes, customer/private corpus requirements, or another major product-direction decision.`

### D2 Acceptance Update — Delivery-ready Controlled Pilot Handoff

**Status:** `DESTINATION REACHED — DELIVERY-READY CONTROLLED PILOT HANDOFF`

P14 closes the coherence gap previously recorded under D2. The repository now has a single documented, exact-head executable handoff path that reuses accepted capabilities to verify clean setup/migration, one supported operator recovery path, deterministic whole-product analyst/reviewer behavior, source navigation, human review, and a bounded evidence/provenance output with explicit non-claims.

This acceptance is intentionally limited to the same trusted-workstation/on-premise, supported text-based/public-safe boundary. It does not convert source resolvability into semantic entailment or legal correctness and does not establish production security/cloud readiness.

Further meaningful progression now requires a destination/product decision if it would involve OCR/scanned-PDF recovery, general semantic/legal accuracy claims, authentication/RBAC/multi-tenancy, public-cloud/Kubernetes, customer/private corpus requirements, or comparable scope expansion.

### Exact Next Action

`HUMAN REVIEW — NEXT DESTINATION DECISION`

Do not open another automatic ClaimTrace progression milestone until a human explicitly selects the next destination. Preserve `v1.0-proof`, the accepted D1/D2 evidence, the controlled-pilot boundary, and all legal/non-claim limitations.

## 12. D3 — Real-document Controlled Pilot

**Human Review decision date:** `2026-09-07`  
**Destination state:** `SELECTED / ACTIVE`  
**Active bounded milestone:** `D3-01 — verify a real-public-document controlled pilot corpus`  
**Issue:** #61

D3 reuses the accepted D1 Controlled Pilot and D2 Delivery-ready Controlled Pilot Handoff assets to determine whether one analyst/reviewer can repeatedly use ClaimTrace on a small bounded corpus of real public **text-based Korean patent documents** while preserving source-verifiable ingest → parse → retrieve → ask/compare/decompose → human review → source navigation behavior.

D3 is not a general patent-analysis accuracy benchmark and does not broaden the frozen legal/non-claim boundary. Real-corpus evidence supplements the accepted deterministic public-safe/synthetic evidence; it does not replace or reinterpret it.

### D3-01 acceptance boundary

D3-01 must remain one bounded real-public-document acceptance milestone. Its accepted verifier must:

- record canonical source/provenance metadata sufficient for a reviewer to retrieve/check every selected public document;
- consume locally obtained public PDFs by default rather than committing third-party PDFs unless redistribution/public-use status is clearly established and repository inclusion is necessary;
- record a stable local SHA-256 for each acquired input used in executable evidence;
- distinguish supported text-based PDFs from unsupported/scanned/image-only inputs and fail closed rather than silently converting unsupported inputs into PASS;
- execute ingestion, text extraction, and supported claim parsing against a small real Korean patent corpus;
- exercise retrieval plus at least one grounded analytical path with persisted source locators;
- exercise at least one target/reference comparison or decomposition result that can be traced back to persisted real-document source text;
- preserve human review and source navigation in the real-document analyst path;
- emit reproducible per-document/per-step PASS/FAIL evidence, including unsupported/failure states;
- rerun existing deterministic synthetic regression/evidence gates as regression protection.

Initial bounded provenance candidates recorded under Issue #61 are `KR20150055205A`, `KR20170054782A`, and `KR20180026111A`, a narrow navigation/route family suitable for source-verifiable target/reference exercise without implying legal or semantic benchmark conclusions. Candidate inclusion is not acceptance: actual PDF acquisition, checksum, text-support classification, ingest/parse, retrieval/analysis, comparison/decomposition, review/navigation, and exact-head executable evidence remain required.

### Preserved non-claims / explicitly deferred

D3-01 does not authorize or verify:

- infringement, validity, novelty, equivalence, inventive step, patentability, legal advice, or any other legal conclusion;
- benchmark-quality general retrieval, semantic accuracy, entailment, or universal Korean patent parsing correctness;
- OCR/scanned/image-only PDF recovery unless a later executed D3 acceptance run demonstrates that it is the smallest unavoidable blocker and a human separately accepts that scope;
- private/customer corpus onboarding, copying, publication, or private-data claims;
- authentication, RBAC, multi-tenancy, billing, public cloud/Kubernetes, production admin readiness, or security/compliance certification;
- broad parser/retrieval/model rewrites merely to improve corpus scores;
- model-quality expansion unless actual D3 acceptance evidence exposes a concrete blocker.

### D3-01 current evidence state

#### Changed

- Human Review selected D3 as the next product destination;
- Issue #61 records D3-01 as the first bounded milestone;
- this milestone branch reconciles the MASTER before D3 implementation by preserving frozen v1.0/D1/D2 evidence and recording D3/D3-01 active state.

#### Actually Executed

- current `main` MASTER was re-read before mutation;
- current Issue #61 and open PR state were re-fetched;
- no relevant open PR existed at reconciliation time;
- linked branch `issue-61-real-public-controlled-pilot` was confirmed;
- KIPRIS was re-confirmed as the public Korean patent-information retrieval service for domestic patent/publication checking.

#### Verified

- the frozen v1.0 baseline and accepted D1/D2 destination evidence remain preserved in this document;
- `v1.0-proof` is not rewritten, reinterpreted, or moved by this D3 selection;
- D3-01 remains bounded to public text-based Korean patent documents and source-verifiable controlled-pilot use;
- implementation/acceptance cannot be claimed until real-document and exact-head executable evidence exists.

#### Not Verified

- no selected real PDF has yet been accepted by checksum/text-support verification;
- no real-document ingest/parse/retrieve/ask/compare/decompose/review/source-navigation PASS is claimed yet;
- no exact-head D3-01 PR workflow is GREEN yet;
- all preserved non-claims above remain unverified.

#### Remaining Risks

- public availability does not by itself establish redistribution permission, so source PDFs should remain locally acquired unless repository inclusion is separately justified;
- candidate documents may expose scanned/non-text pages or parser boundaries and must fail explicitly if unsupported;
- a successful bounded real-corpus run would establish D3 controlled-pilot usability only for the executed corpus/path, not general legal or semantic accuracy.

#### Source provenance direction

KIPRIS is the preferred official/public Korean patent retrieval surface for D3-01 source checking. Manifest entries must preserve canonical Korean publication identifiers and a reviewer-usable source/acquisition reference; locally used PDF bytes must be tied to the evidence by SHA-256.

#### Exact Next Action

`Implement the smallest manifest-driven, fail-closed real-public-document verifier on Issue #61; acquire the selected public PDFs locally; record source/checksum/text-support evidence; execute at least one real-document analyst/reviewer path plus synthetic regression protection; then open one linked PR for exact-head verification.`

### D3-01 Acceptance Update — Real-public controlled pilot corpus

**Status:** `ACCEPTED / MERGED`  
**Issue:** #61 — `D3-01: verify a real-public-document controlled pilot corpus`  
**PR:** #62 — `D3-01: establish real-public corpus input gate`  
**Accepted PR exact head:** `5b3752c271283e345310f25b15e0da4941f3cb80`  
**Resulting main squash merge SHA:** `2f587a09ffac70a9c338799a782c9a069ed7dcef`

This acceptance update supersedes the earlier D3 `SELECTED / ACTIVE` evidence-state text above. The frozen v1.0/D1/D2 ledgers remain unchanged and authoritative; `v1.0-proof` is not moved or reinterpreted.

#### Changed

- accepted the bounded manifest-driven public-corpus verifier and exact-head D3 workflow already implemented in PR #62;
- accepted two public Korean text-based patent PDFs without committing third-party PDF bytes;
- preserved canonical publication identity, pinned SHA-256 provenance, fail-closed unsupported/failure evidence, synthetic regression protection, and all legal/non-claim boundaries;
- no OCR, private/customer corpus, auth/RBAC/multi-tenancy, cloud/Kubernetes, production security certification, general semantic benchmark, or legal conclusion capability was added.

#### Actually Executed

On PR #62 exact head `5b3752c271283e345310f25b15e0da4941f3cb80`:

- all 13 triggered PR workflows completed **GREEN**;
- `Progression D3 Real Public Corpus` run `34162022664`: **GREEN**;
- `General CI` run `34162022697`: **GREEN**;
- `Progression Deterministic Regression` run `34162022646`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `34162022607`: **GREEN**;
- `V1-03 Comparison UI Verification` run `34162022609`: **GREEN**;
- `V1-04 Claim Element Verification` run `34162022626`: **GREEN**;
- `V1-05 Human Review Verification` run `34162022638`: **GREEN**;
- `V1-06 Clean Start Verification` run `34162022643`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `34162022655`: **GREEN**;
- `V1-06 Expected Failure States` run `34162022637`: **GREEN**;
- `V1-07 Final Evaluations` run `34162022610`: **GREEN**;
- `V1-07 Proof Package` run `34162022671`: **GREEN**;
- `Progression Controlled Pilot Handoff` run `34162022613`: **GREEN**;
- D3 artifact `d3-real-public-corpus-5b3752c271283e345310f25b15e0da4941f3cb80` was uploaded as artifact ID `10032926414`, digest `sha256:829fa3708874325b6df8532bc66f2028cefa5f0bf34abf0b19bd8b1185bde1bd`;
- both PR review blockers—source identity/hash pinning and structured unsupported/failure evidence persistence—were corrected and resolved;
- PR #62 was squash-merged with expected-head protection and Issue #61 closed as `completed`.

#### Verified

Accepted source provenance:

- `KR20150055205A` / `10-2015-0055205` / `다중 경로 안내 텔레매틱스 시스템`, accepted input SHA-256 `e9a6cf151af6ec5e3837b9c2912f198fd937c6b29b0ed61bcb1aa79af3b80819`;
- `KR20170054782A` / `10-2017-0054782` / `내비게이션 경로 재탐색을 위한 장치 및 방법`, accepted input SHA-256 `206ed95187b78d7793753c924dfc2f3a4023ce6c6188bd75613efc57915167f5`.

For the bounded accepted corpus, executable evidence records PASS for:

- pinned hash/publication identity verification and supported text-PDF classification;
- ingestion, persisted page extraction, supported claim parsing, and indexing;
- persisted source-locator resolution;
- retrieval with source locators;
- a grounded analytical path with resolvable citations under the deterministic provider contract;
- target/reference comparison traceability to persisted source spans;
- decomposition traceability to persisted source text;
- append-only human-review workflow mechanics;
- source-navigation contract;
- existing deterministic synthetic regression/evidence protection.

Source PDFs were acquired during verification and were not committed. Unsupported/failure paths remain fail-closed and preserve structured evidence rather than silently converting to PASS.

#### Not Verified

- no legal correctness or infringement/validity/novelty/equivalence/inventive-step/patentability conclusion is claimed;
- no benchmark-quality general retrieval, semantic accuracy, entailment, universal Korean patent parsing correctness, or model-quality claim is established;
- deterministic fake embedding/LLM providers verify workflow/provenance mechanics only;
- the automated `needs_correction` review exercise verifies append-only review mechanics, not substantive analyst/legal judgement;
- OCR/scanned-image recovery, private/customer corpus behavior, authentication/RBAC/multi-tenancy, billing, public cloud/Kubernetes, production resilience, and security/compliance certification remain unverified.

#### Remaining Risks

- the accepted corpus is intentionally small and establishes only the bounded D3 controlled-pilot invariant, not general patent-analysis correctness;
- public acquisition surfaces or bytes can change, so pinned SHA-256 and publication identity remain fail-closed acceptance guards;
- deterministic fake providers do not establish real-model semantic quality;
- substantive analyst/reviewer judgement remains a human boundary;
- all frozen Sections 6–7 limitations and non-claims remain in force.

### D3 Destination Review

**Status:** `DESTINATION REACHED — REAL-DOCUMENT CONTROLLED PILOT`

D3-01 closes the demonstrated D3 gap. The accepted evidence shows that the existing D1/D2 controlled-pilot and handoff assets execute against a bounded real-public Korean patent corpus while preserving source-verifiable ingest → parse → retrieve → grounded analysis → comparison/decomposition → append-only review mechanics → source navigation, with exact-head reproducible evidence and explicit unsupported/failure handling.

No demonstrated blocker currently justifies D3-02. Opening another corpus variant, retrieval metric, parser edge-case sweep, or proof-of-proof layer solely to continue progression would violate the anti-micro-loop boundary. OCR, private/customer corpora, generalized semantic/legal accuracy, authentication/multi-tenancy, cloud/Kubernetes, or comparable scope expansion requires a separate Human Review product decision.

### Exact Next Action

`HUMAN REVIEW — NEXT DESTINATION DECISION`

Do not open another automatic ClaimTrace progression milestone. Preserve `v1.0-proof`, accepted D1/D2/D3 evidence, the controlled-pilot boundary, public-safe source handling, and all legal/non-claim limitations until a human explicitly selects a farther destination.

## 13. D4 — Description-aware Evidence Retrieval Pilot

**Human Review decision date:** `2026-09-09`  
**Destination state:** `DESTINATION REACHED — DESCRIPTION-AWARE EVIDENCE RETRIEVAL PILOT`  
**Accepted bounded milestone:** `D4-01 — description structure + retrieval`  
**Issue:** #63  
**PR:** #64  
**Accepted PR exact head:** `b786e99ade458b784f68987b7dfed69932be80b6`  
**Resulting main merge SHA:** `a6d8b4447bf251a5f0bb08465e9288f169c05622`

D4 extends the accepted D3 controlled pilot from claim-only retrieval into source-verifiable description evidence while preserving the canonical persisted document/page/span coordinate model. Description evidence is a derived/searchable representation of already persisted page text; it does not create a second source coordinate system.

### D4-01 Acceptance Update

#### Changed

- added description derivation/search persistence that anchors every accepted description segment to persisted document/page/start/end coordinates;
- added description-oriented retrieval while keeping claim and description evidence explicitly distinguished;
- added API/reviewer navigation sufficient to resolve a description result back to the exact stored source span;
- added a bounded real-public Korean patent description-evidence acceptance path and preserved existing D3 and deterministic synthetic regression gates;
- no legal conclusion, OCR, private/customer corpus, auth/RBAC/multi-tenancy, cloud/Kubernetes, production security/compliance, benchmark-quality, or production-readiness claim was added.

#### Actually Executed

On PR #64 exact head `b786e99ade458b784f68987b7dfed69932be80b6`, all 14 triggered PR workflows completed **GREEN**, including:

- `Progression D4 Description Evidence` run `34387286784`: **GREEN**;
- `General CI` run `34387286908`: **GREEN**;
- `Progression D3 Real Public Corpus` run `34387286965`: **GREEN**;
- `Progression Deterministic Regression` run `34387286828`: **GREEN**;
- `Progression Controlled Pilot Handoff` run `34387286790`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `34387286807`: **GREEN**;
- `V1-03 Comparison UI Verification` run `34387286874`: **GREEN**;
- `V1-04 Claim Element Verification` run `34387287052`: **GREEN**;
- `V1-05 Human Review Verification` run `34387286804`: **GREEN**;
- `V1-06 Clean Start Verification` run `34387287231`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `34387286882`: **GREEN**;
- `V1-06 Expected Failure States` run `34387286958`: **GREEN**;
- `V1-07 Final Evaluations` run `34387286964`: **GREEN**;
- `V1-07 Proof Package` run `34387286959`: **GREEN**.

PR #64 was merged to `main` as `a6d8b4447bf251a5f0bb08465e9288f169c05622`; Issue #63 is the completed D4-01 acceptance item.

#### Verified

- description segments are derived from already persisted page text and retain canonical page-relative source spans;
- accepted D4 evidence verifies exact stored-span source resolution and reviewer navigation for real-public Korean patent description retrieval;
- claim-only and prior D1/D2/D3 regression/proof paths remain GREEN on the accepted exact head;
- unsupported/ambiguous structure remains fail-closed rather than silently promoted to PASS;
- D4 destination review found no executed blocker requiring D4-02 or reranking.

#### Not Verified

- no benchmark-quality general patent semantic/retrieval accuracy is claimed;
- no legal correctness, infringement, validity, novelty, equivalence, inventive step, or patentability conclusion is claimed;
- OCR/scanned-image recovery, private/customer corpus behavior, authentication/RBAC/multi-tenancy, public cloud/Kubernetes, production resilience, and security/compliance certification remain unverified.

#### Remaining Risks

- D4 real-public evidence remains bounded controlled-pilot evidence, not a general retrieval benchmark;
- deterministic providers and bounded public corpus evidence do not establish general model semantic quality;
- all frozen Sections 6–7 limitations and accepted D1/D2/D3 non-claims remain in force.

### D4 Destination Review

**Status:** `DESTINATION REACHED — DESCRIPTION-AWARE EVIDENCE RETRIEVAL PILOT`

D4-01 closes the demonstrated description-aware retrieval gap. No executed D4 destination-level blocker currently justifies D4-02 mixed grounded analysis, reranking, corpus variants, parser permutations, threshold work, or retrieval-score tuning. D5 is therefore selected under the human-approved long-term destination envelope.

## 14. D5 — Persistent Analyst Case Workspace

**Human pre-authorization date:** `2026-09-09`
**Destination state:** `DESTINATION REACHED — PERSISTENT ANALYST CASE WORKSPACE`
**Accepted bounded milestones:** D5-01 and D5-02

D5 establishes a bounded persistent analyst work unit while preserving canonical source provenance. It does not expand into general case-management or productivity scope.

### D5-01 Acceptance Update

**Status:** `ACCEPTED / MERGED`
**Issue:** #66
**PR:** #67
**Accepted PR exact head:** `30aac51dbbfef13efda149130f4a6106d36c3f06`
**Resulting main merge SHA:** `8bcff96fd64461f3f46a2c9a388009fbbf7b7325`

Verified bounded capability: persistent Case identity plus association to existing documents without copying source text or creating a second evidence coordinate system. Prior D1-D4 and frozen `v1.0-proof` evidence remained preserved.

### D5-02 Acceptance Update

**Status:** `ACCEPTED / MERGED`
**Issue:** #68
**PR:** #69
**Accepted PR exact head:** `549eae12ad54a24ed476dc46619e75c24306793a`
**Resulting main merge SHA:** `e88f2913a629e2e5f334e4cc9b5c6407b897e194`

#### Changed

- persisted bounded Case-grounded analysis results and provenance snapshots;
- preserved canonical source-locator semantics across reopen;
- enforced bounded Case scope and idempotent/race-safe persistence under the accepted contract;
- added focused PostgreSQL/API acceptance coverage without broadening legal, semantic, deployment, security, or private-corpus claims.

#### Actually Executed

On PR #69 accepted exact head `549eae12ad54a24ed476dc46619e75c24306793a`, all 14 triggered workflows completed **GREEN**, including General CI, D4 Description Evidence, D3 Real Public Corpus, deterministic regression, Controlled Pilot Handoff, comparison/decomposition/review gates, clean start, whole-product golden path, expected failure states, final evaluations, and Proof Package.

#### Verified

- grounded-analysis results persist under a Case and reopen with source-verifiable canonical provenance;
- PR #69 merged to `main` as `e88f2913a629e2e5f334e4cc9b5c6407b897e194` and Issue #68 completed;
- prior D1-D4 and frozen v1.0 evidence remain preserved.

#### Not Verified

Legal conclusions, benchmark-quality general semantic/retrieval/model quality, broader Case productivity surfaces, OCR recovery, private/customer corpus behavior, authentication/RBAC/multi-tenancy, public cloud/Kubernetes, production resilience, and security/compliance certification remain unverified.

### D5 Destination Review

**Status:** `DESTINATION REACHED — PERSISTENT ANALYST CASE WORKSPACE`

Accepted D5-01 provides persistent Case identity/document association. Accepted D5-02 provides persisted/reopenable grounded-analysis results with canonical provenance. No executed destination-level blocker requires another D5 milestone, so further adjacent Case work would risk micro-loop expansion.

Under the human-approved long-term destination envelope dated `2026-09-09`, D6 is selected automatically.

## 15. D6 — Mixed-PDF Controlled Pilot

**Human pre-authorization date:** `2026-09-09`
**Destination state:** `DESTINATION REACHED AT THE FAIL-CLOSED BOUNDARY — OCR DEFERRED` (Human Review decision `2026-11-11`, recorded below)
**Accepted bounded milestone:** `D6-01 — classify mixed-PDF input and fail closed before OCR`
**Issue:** #70
**PR:** #71
**Accepted PR exact head:** `7bae45d26e44f38fb16b47be463e6e1de70c05f4`
**Resulting main squash merge SHA:** `db09b31731c5983ee1f0fc09245a53f881c7db45`

D6 improves input robustness beyond text-native PDFs while preserving truthful source provenance. D6-01 is classification/fail-closed only and does not authorize OCR implementation.

### D6-01 Acceptance Contract

The bounded slice must:

- reuse existing PDF ingestion/extraction and D3 public-document verification assets;
- distinguish supported text-native PDFs from image-only/scanned and materially mixed/ambiguous inputs using deterministic classification;
- preserve page/document provenance and canonical source-locator semantics for supported text-native evidence;
- fail closed for unsupported/ambiguous inputs instead of silently promoting missing text to source-verifiable success;
- expose a bounded machine/reviewer-visible classification or failure reason through existing surfaces where practical;
- execute synthetic text-native, image-only/scanned, and mixed/ambiguous fixtures plus at least one accepted real-public Korean patent path;
- preserve claim/description retrieval, grounded analysis, Case persistence, comparison/decomposition/review, D1-D5 evidence, and frozen `v1.0-proof`.

### OCR Gate

No OCR implementation is authorized in D6-01. Local OCR may be proposed only after executable D6-01 evidence demonstrates that classification/fail-closed behavior is insufficient and OCR is the smallest concrete remaining blocker. OCR-derived text must never be silently promoted to canonical source evidence.

### D6-01 Acceptance

Exact-head executable evidence must prove:

1. supported text-native PDFs remain accepted without source-coordinate regression;
2. image-only/scanned PDFs are explicitly classified and fail closed;
3. materially mixed/ambiguous PDFs receive an explicit bounded classification/outcome;
4. classification is reproducible for committed synthetic fixtures and at least one accepted real-public Korean patent input path;
5. no OCR-derived text is accepted as source evidence in D6-01;
6. D1-D5 regression/provenance/workspace evidence and frozen `v1.0-proof` remain preserved;
7. no legal conclusion, private/customer corpus, auth/RBAC/multi-tenancy, cloud/Kubernetes, production security/compliance, benchmark-quality general retrieval/OCR-quality, or production-readiness claim is added.

### Current Evidence State (at D6-01 selection; superseded by the D6-01 Acceptance Update below)

#### Changed

- authority reconciled from stale D5-01-active state to accepted D5 closure and D6/D6-01 selection;
- no D6 product/runtime implementation is promoted to PASS by this authority-only reconciliation.

#### Verified

- D5-01 and D5-02 accepted repository lifecycle evidence is recorded above;
- D5 is destination-level coherent under the pre-authorized bounded goal;
- D6 is inside the human-approved destination envelope;
- OCR remains gated and explicitly unimplemented.

#### Not Verified

- D6-01 classification/fail-closed implementation and exact-head acceptance evidence are not yet verified;
- OCR/scanned-image recovery quality and all broader deferred claims remain unverified.

#### Remaining Risks

- D6-01 must distinguish unsupported/mixed input truthfully without inventing source evidence;
- synthetic fixtures must not become general OCR/PDF quality claims;
- accepted real-public source identity/hash guards must remain fail-closed;
- all frozen Sections 6-7 and accepted D1-D5 non-claims remain in force.

### Exact Next Action at D6-01 selection (superseded below)

`Implement the smallest D6-01 classification/fail-closed slice on the Issue #70 branch, using this same bounded Issue/PR as the sole acceptance surface. Run exact-head executable evidence before merge or destination-level promotion.`

### D6-01 Acceptance Update — Mixed-PDF classification and fail-closed input

**Status:** `ACCEPTED / MERGED`
**Issue:** #70 — `D6-01: classify mixed-PDF input and fail closed before OCR` (closed as `completed`)
**PR:** #71 — `D6-01: classify mixed-PDF input and fail closed before OCR`
**Accepted PR exact head:** `7bae45d26e44f38fb16b47be463e6e1de70c05f4`
**Resulting main squash merge SHA:** `db09b31731c5983ee1f0fc09245a53f881c7db45`
**Reconciled:** `2026-11-08`

This update supersedes the D6-01 selection-time evidence state and next action above. It records evidence that already existed when PR #71 merged; it adds no product behavior. The frozen v1.0 and accepted D1-D5 ledgers remain unchanged and authoritative; `v1.0-proof` is not moved or reinterpreted.

#### Changed

- `apps/api/src/claimtrace_api/parsing/pymupdf_parser.py`: `classify_pdf_text_layer` labels a parsed PDF `text_native` when every page exposes extracted text, `image_only_or_no_text` when no page does, and `mixed_or_ambiguous` otherwise. The parser raises `ParserError(NO_EXTRACTABLE_TEXT)` for `mixed_or_ambiguous` input, with a detail that names the mixed/ambiguous text layer and states that OCR is not used;
- the existing minimum extracted-character gate (`services/ingestion.py`, `min_extracted_characters`, default 32) continues to reject image-only/no-text input. D6-01 does not change that path;
- deterministic synthetic fixture `build_mixed_text_pdf` (one text page plus one graphics-only page) in `apps/api/tests/pdf_factory.py`;
- parser and upload tests for text-native, graphics-only and mixed classification and fail-closed behavior;
- the D3 real-public acceptance test now asserts `text_native` for each pinned real-public PDF before upload and records `pdf_text_layer_classification` in its evidence;
- no OCR, private/customer corpus, auth/RBAC/multi-tenancy, cloud/Kubernetes, production security/compliance, benchmark, or legal-conclusion capability was added.

#### Actually Executed

On PR #71 exact head `7bae45d26e44f38fb16b47be463e6e1de70c05f4`, all 14 triggered PR workflows completed **GREEN** (`success`):

- `Progression D3 Real Public Corpus` run `34719156419`: **GREEN**. The real-document step `pytest tests/d3_acceptance/test_real_public_corpus.py -m integration` reported 1 passed (job `103621686765`). The evidence artifact `d3-real-public-corpus-7bae45d26e44f38fb16b47be463e6e1de70c05f4` was uploaded as artifact ID `10306022711`, zip digest `sha256:2a24681647f8f71295a5adb40ae44f7c1febfa0905a780e2a8820a025133e3af`, with 14-day retention, so it is no longer downloadable;
- `Progression D4 Description Evidence` run `34719156408`: **GREEN**;
- `General CI` run `34719156390`: **GREEN** (backend database-free tests, PostgreSQL integration tests without skip fallback, Ruff, ESLint, TypeScript);
- `Progression Deterministic Regression` run `34719156421`: **GREEN**;
- `Progression Controlled Pilot Handoff` run `34719156393`: **GREEN**;
- `V1-02 Claim Comparison Verification` run `34719156407`: **GREEN**;
- `V1-03 Comparison UI Verification` run `34719156429`: **GREEN**;
- `V1-04 Claim Element Verification` run `34719156410`: **GREEN**;
- `V1-05 Human Review Verification` run `34719156418`: **GREEN**;
- `V1-06 Clean Start Verification` run `34719156398`: **GREEN**;
- `V1-06 Whole-Product Golden Path` run `34719156381`: **GREEN**;
- `V1-06 Expected Failure States` run `34719156399`: **GREEN**;
- `V1-07 Final Evaluations` run `34719156379`: **GREEN**;
- `V1-07 Proof Package` run `34719156438`: **GREEN**.

Reconciliation-time checks on `2026-11-08`:

- the `main` tree at `db09b31731c5983ee1f0fc09245a53f881c7db45` is byte-identical to the accepted PR head tree (`1f7463b4bf6a8c74faa266c85268f2c7e571fa11`), so the exact-head evidence above applies to the merged product without reinterpretation;
- on that `main` tree, the local database-free backend suite (`pytest -m "not integration"`) reported **798 passed, 144 deselected**. The focused D6-01 parser/upload tests reported **5 passed**. `ruff check` and `ruff format --check` passed. PostgreSQL integration and real-public acquisition were not rerun locally. The reconciliation PR's own exact-head workflow results are recorded on that PR, not in this file;
- `v1.0-proof` still resolves to tag object `19260bff8e90be7eda23fcef88ef1950a83cce65` → commit `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d`, and `docs/proof/` is unchanged since the tag.

#### Verified

Against the D6-01 Acceptance list above:

1. **Text-native accepted without source-coordinate regression:** `PASS`. The classifier raises only for `mixed_or_ambiguous`, and the parsed pages/offsets of text-native input are unchanged. Unit coverage: `test_text_native_pdf_is_classified_deterministically` and the existing upload/parse tests. Real-public coverage: both pinned PDFs (`KR20150055205A`, `KR20170054782A`) are classified `text_native` and pass ingest/parse/index/source-locator resolution in run `34719156419`. The D4 description-span gate and the D5 Case-provenance integration tests (`test_analyst_cases_integration.py`, run by General CI) are GREEN on the same head.
2. **Image-only/scanned classified and fail closed:** `PASS`. Graphics-only input is classified `image_only_or_no_text` (`test_graphics_only_pdf_parses_but_yields_no_text`). Upload is rejected with 422 `NO_EXTRACTABLE_TEXT`, document `failed`, no page counts (`test_pdf_without_extractable_text_is_rejected`). The rejection itself comes from the pre-existing minimum-character gate.
3. **Mixed/ambiguous explicit bounded outcome:** `PASS`. The input is classified `mixed_or_ambiguous` and the parser raises `NO_EXTRACTABLE_TEXT`. Upload is rejected with 422, document `failed`, no page counts, and a detail naming the mixed/ambiguous text layer and stating that OCR is not used (`test_mixed_text_layer_pdf_fails_closed`, at both the parser and the upload level).
4. **Reproducible classification:** `PASS`. The synthetic fixtures are generated deterministically by committed code. The real-public path asserts `text_native` for SHA-256-pinned inputs on the exact head.
5. **No OCR-derived text accepted by ClaimTrace:** `PASS`. The product code, dependencies and image contain no OCR path. The mixed-input failure explicitly states that OCR is not used. This does not cover an embedded text layer the uploaded PDF already carries; see Not Verified.
6. **D1-D5 and frozen `v1.0-proof` preserved:** `PASS`. All 14 triggered workflows are GREEN on the exact head, the merged tree is identical to that head, and the tag is unchanged.
7. **No added claim:** `PASS`. No legal, private-corpus, auth/RBAC/multi-tenancy, cloud/Kubernetes, security/compliance, benchmark/OCR-quality, or production-readiness claim was added.

#### Not Verified

- **Classification is a per-page text-presence check, not an image or OCR analysis.**
  - A scanned document whose every page already carries an embedded text layer (for example, a third-party OCR layer or per-page stamps) is classified `text_native`. That text is extracted as-is.
  - D6-01 does not determine whether an embedded text layer is native or OCR-derived.
- The classification label is not persisted on document records and is not a distinct API field:
  - mixed input shares error code `NO_EXTRACTABLE_TEXT` with image-only input and is distinguished only by its `detail`;
  - the label appears as structured evidence only in the D3 verifier output.
- No real-public mixed or image-only Korean patent PDF was exercised. Mixed and image-only behavior is proven on synthetic fixtures only.
- The exact-head D3 evidence artifact has expired. The run conclusion, step results and logged pytest result remain the retained evidence.
- OCR/scanned-image recovery or quality, legal correctness, benchmark-quality retrieval/semantic accuracy, private/customer corpus behavior, authentication/RBAC/multi-tenancy, public cloud/Kubernetes, production resilience, and security/compliance certification remain unverified.

#### Remaining Risks

- **Conservative false rejection (medium, usability):** a text-native PDF containing even one text-empty page, such as a blank or drawing-only page, now fails closed as `mixed_or_ambiguous`. This is the accepted D6-01 trade-off: it never produces false source-verifiable success. It may still reject documents analysts expect to work.
- **Embedded-OCR blind spot (medium, provenance):** see Not Verified. Pre-existing text layers are trusted as PDF text, as in v1.0.
- **Synthetic-only negative evidence (low):** synthetic fixtures must not be generalized into PDF/OCR quality claims.
- All frozen Sections 6-7 limitations and accepted D1-D5 non-claims remain in force.

### D6 Destination Review (held 2026-11-08; superseded by the Human Review decision below)

**Status at 2026-11-08:** `HOLD — HUMAN REVIEW REQUIRED`

D6-01 closes the classification/fail-closed gap: unsupported and ambiguous text layers are now explicit and never promoted to source-verifiable success. D6's stated purpose, however, is to improve input robustness *beyond* text-native PDFs. D6-01 makes no mixed or scanned input usable; it rejects such input truthfully.

Whether that satisfies the D6 destination is a product decision that this reconciliation does not make:

- under the OCR Gate, OCR may be proposed only after executable evidence shows that classification/fail-closed behavior is insufficient and that OCR is the smallest remaining blocker;
- no such evidence exists, because no real-public mixed or scanned input has been exercised.

This reconciliation therefore does **not** declare D6 reached, does **not** open D6-02, does **not** authorize OCR, and does **not** select D7.

### Exact Next Action at 2026-11-08 (superseded below)

`HUMAN REVIEW — D6 DESTINATION DECISION`

Decide whether D6 is reached with truthful fail-closed handling of mixed and image-only input, or whether a further bounded D6 milestone is warranted. Any further milestone must first be justified by executable evidence under the OCR Gate. Until then, preserve `v1.0-proof`, accepted D1-D5 evidence, D6-01 fail-closed behavior, and all legal and non-claim limitations.

### D6 Human Review Decision — 2026-11-11

**Status:** `DESTINATION REACHED AT THE FAIL-CLOSED BOUNDARY — OCR DEFERRED`
**Decided by:** Human Review (repository owner), `2026-11-11`
**Decision:** close D6 with D6-01 as its only milestone; defer OCR/scanned-input recovery to a separately selected future destination.

This decision answers the question the 2026-11-08 review left open. It is a product decision, not new evidence: no code, test, fixture, or workflow changed because of it.

#### What the decision accepts

- D6 is closed in the narrowed sense that D6-01 actually delivered: text-native PDFs are accepted unchanged, and image-only and mixed/ambiguous text layers are classified and rejected explicitly, so missing text is never promoted to source-verifiable success.
- D6-01's Verified, Not Verified, and Remaining Risks entries above stand exactly as recorded. This decision does not upgrade any of them.

#### What the decision does not accept or claim

- D6 as originally worded aimed to improve input robustness *beyond* text-native PDFs. That broader aim is **not** met: no mixed, scanned, or image-only input is usable. The destination is closed at the fail-closed boundary, not at input recovery.
- No OCR is implemented, authorized, or evaluated. No D6-02 is opened.
- The two medium risks recorded under D6-01 remain open and accepted as-is: conservative false rejection of text-native PDFs that contain a text-empty page, and the embedded-OCR blind spot.

#### OCR deferral

OCR/scanned-input recovery is recorded as a **candidate** future destination, not a selected one. The OCR Gate above remains the entry condition: a proposal must first show, with executable evidence on real-public mixed or scanned input, that fail-closed handling is insufficient and that OCR is the smallest remaining blocker. OCR-derived text must never be silently promoted to canonical source evidence.

#### Exact Next Action

`FIRST WRAP-UP CHECKPOINT — see Section 16.`

No D6 milestone is active. Do not open another automatic progression milestone; the next destination requires a new Human Review decision.

## 16. First Wrap-up Checkpoint — 2026-11-11

**Status:** `CHECKPOINT RECORDED — NO ACTIVE MILESTONE`
**Base commit:** `main` at `f59f4df1587233dda7efaba2d4a3e053ff8e760d`
**Scope:** documentation reconciliation and re-verification only. No product code, migration, test, fixture, workflow, script, or Proof asset changed.
**Dates:** the D6 decision and the local verification below are dated 2026-11-11, which is the checkpoint date used throughout the reconciled documents. The document reconciliation itself was completed on 2026-11-12.

This section is the current-state entry point. It summarizes what the ledger above already records and adds only what the wrap-up itself did. Where this summary and a detailed ledger entry differ, the ledger entry is authoritative.

### State at the checkpoint

| Item | State | Recorded in |
| --- | --- | --- |
| v1.0 Proof | Closed and frozen. Tag `v1.0-proof` → `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d` | Sections 1-9 |
| P1-P13 | Accepted and merged | Section 10 |
| D1 — Controlled pilot | Reached | Section 11 |
| D2 — Delivery-ready handoff (P14) | Reached | Section 11 |
| D3 — Real-document controlled pilot | Reached | Section 12 |
| D4 — Description-aware evidence retrieval | Reached | Section 13 |
| D5 — Persistent analyst Case workspace | Reached | Section 14 |
| D6 — Mixed-PDF controlled pilot | Closed at the fail-closed boundary; OCR deferred | Section 15 |
| Next destination | Not selected. Requires Human Review | — |

### What `main` contains beyond the frozen v1.0 Proof

Each line is a pointer, not a new claim. Limits and non-claims are those of the cited ledger entry.

- failed-ingestion terminalization and operator retry from the persisted original, in the API and the Documents UI (P2-P4, P8-P10);
- recovered g01 evidence and a bounded Korean term-level lexical fallback (P11, P12);
- terminalized recoverable claim-graph persistence failures (P13);
- a one-command controlled-pilot handoff verifier (P14);
- a manifest-driven real-public corpus verifier over two hash-pinned public Korean patent PDFs that are downloaded at run time and not committed (D3-01);
- description-evidence derivation, indexing, and retrieval, migration `0007` (D4-01);
- persistent analyst Cases and persisted, reopenable Case-grounded results, migrations `0008` and `0009` (D5-01, D5-02);
- PDF text-layer classification that fails closed for mixed or ambiguous input (D6-01).

Alembic head is `0009`.

### Changed by the wrap-up

- this file: the header, the D6 Human Review decision in Section 15, and this section;
- outward-facing documents reconciled with current `main`: `README.md`, `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`, `docs/CONTROLLED_PILOT_HANDOFF.md`, `docs/D4_DESCRIPTION_AWARE_EVIDENCE.md`, `apps/api/README.md`, `apps/api/evals/README.md`, `tests/README.md`, `infra/README.md`, `packages/README.md`;
- comment and help text only in `.env.example`, `docker-compose.yml`, and `Makefile`. No key, value, port mapping, target, or recipe changed.

The v1.0 evidence numbers quoted in those documents are kept and labelled as recorded at the freeze. They were not re-measured and are not presented as current.

`docs/proof/` was deliberately left untouched, including `docs/proof/README.md`. The directory is the reviewed v1.0 Proof package and stays byte-identical to the tag. That README's references to "current application code" are therefore tag-time wording; the application has changed since, as this section and `README.md` record.

### Actually executed in the wrap-up

On the `f59f4df` tree, locally, on 2026-11-11:

- backend database-free tier, `pytest -m "not integration"`: **798 passed, 144 deselected**;
- `ruff check` and `ruff format --check`: **passed** (178 files);
- web `eslint`: **0 errors, 2 warnings** (two unused parameters);
- web `tsc --noEmit`: **passed**;
- `git diff v1.0-proof -- docs/proof`: **empty**, so the committed Proof package, its README included, is byte-identical to the tag;
- remote `refs/tags/v1.0-proof` still resolves to tag object `19260bff8e90be7eda23fcef88ef1950a83cce65` → commit `bcb37b1a86ae70e2f35cdab6708da9310d7e9e2d`.

The reconciled documents were checked against the code by a read-only audit before editing and by an independent review pass after editing. That review ran `make help` and `docker compose config`; it ran no test suite, script, evaluation, or stack, so every runtime statement in the reconciled documents rests on reading code and configuration. The wrap-up PR's own exact-head workflow results are recorded on that PR, not in this file.

### Not executed / not verified in the wrap-up

- **PostgreSQL integration tier (144 tests): not run locally.** The wrap-up environment had no Docker daemon and no pgvector. That tier runs in General CI on the wrap-up PR.
- No browser golden path, handoff verifier, clean-start, real-public corpus acquisition, or evaluation was run locally.
- No evaluation was re-measured. See the evaluation-artifact item below.
- Every item under Section 6 and every Not Verified entry in Sections 10-15 remains unverified.

### Open items carried forward

These are recorded so they are not mistaken for closed work. None is a selected milestone.

1. **Issue #65 — Firebat Proof runtime host exposure: open.** PRs #72 and #73 pin the Proof runtime's host ports to loopback, but they were merged into the deployment-lineage branch `agent/proof-dataset-spec`, not `main`. The issue's host-side acceptance criteria (backup, exact-SHA apply, listener check, smoke, fleet audit) cannot be checked from the repository and are not verified here.
2. **Development Compose publishes on all interfaces.** `docker-compose.yml` on `main` publishes the postgres, api, web, and (under the `llm` profile) ollama ports without a host address. It is a local-development stack with no authentication. This is documented, not changed.
3. **Cases and description retrieval are API-only.** No page, component, or browser test in `apps/web` calls the Case or description endpoints. A description result is navigable only through the `source_url` deep link into the existing document page.
4. **Grounded answers remain claim-only.** Description evidence is retrievable but is not an input to grounded generation. D4-02 was never opened. No reranker exists.
5. **Committed evaluation result files predate a retrieval change.** `apps/api/evals/results/results.json` and `apps/api/evals/results/grounded/results-deterministic.json` were generated on 2026-07-26 with the `multilingual-e5-small` profile. `retrieval/lexical.py` changed afterwards (P11, P12). The enforced gate, `make verify-deterministic-regression`, pins a fake-provider baseline in which g01 succeeds. Current real-embedding numbers were not re-measured, so the v1.0 figures in Section 4 are tag-time figures.
6. **Real-local-model quality: not rerun since v1.0.** Unchanged from Section 6.
7. **D6-01 accepted risks: open.** Conservative false rejection of text-native PDFs that contain a text-empty page, and the embedded-OCR blind spot.
8. **Migration tooling gap (by inspection, not executed).** The tables created by migrations `0007`-`0009` have no ORM model, while `alembic/env.py` autogenerates against `Base.metadata` with no include filter, and Compose mounts `apps/api/alembic` read-only. `make migration` should therefore not be relied on without first checking its output.
9. **Workflow hygiene.** The D3 and D4 workflows list the path filter `scripts/verify-deterministic-regression.sh`, a file that does not exist (the gate is a Makefile target). A change limited to `README.md` or `docs/**` does not trigger General CI. D5 and D6 have no dedicated workflow; their tests run inside General CI.
10. **Expired evidence artifacts.** Exact-head artifacts for D3-01 and D6-01 have passed their retention period. Run conclusions and logged results remain the retained evidence.
11. **Stale remote branches.** Merged milestone branches remain on the remote. None was deleted by the wrap-up.
12. **Code-level findings from the documentation review (by reading; not executed, not fixed).** Checking the documents against the code surfaced behaviour that differs from what the API declares or what code comments say. Each was confirmed by reading the source only. None was changed, because the wrap-up changes no product code.
    - `EmbeddingError` is caught only in `services/claim_indexing.py`. On the claim search, claim comparison, and description search paths, which declare `503` in their OpenAPI responses, an embedding-provider failure at query time would reach the generic handler and return `500`. No test drives that path through HTTP.
    - The description routes take `document_id` as a string and parse it by hand, so a malformed id raises `ValueError` and returns the generic `500` instead of a `422`.
    - Running `make verify-deterministic-regression` locally rewrites the committed files under `apps/api/evals/results`, because the recipe runs both evaluations with the fake provider against a writable mount.
    - Two code comments are stale: the `db/models.py` module docstring still says description sections and claim elements are out of scope, and the weight comment in `retrieval/lexical.py` says exact containment is weighted highest while the constants weight it lowest.

### Candidate next destinations (not selected)

Listed without order or commitment. Each needs its own Human Review decision and bounded acceptance contract.

- OCR / scanned-input recovery, behind the OCR Gate in Section 15;
- a web surface for Cases and description retrieval;
- description evidence in grounded analysis, with or without reranking;
- real-local-model quality re-measurement and refreshed evaluation artifacts;
- relaxing the conservative mixed-PDF rejection for text-native PDFs with blank or drawing-only pages;
- deployment hardening for a shared-network host, starting from Issue #65.

Authentication, RBAC, multi-tenancy, public cloud, Kubernetes, private or customer corpora, and any legal-conclusion capability remain out of scope unless a human explicitly brings them in.

### Preserved boundary

The wrap-up adds no capability and no claim. ClaimTrace still provides no legal advice and determines nothing about infringement, validity, novelty, equivalence, inventive step, or patentability. Citation resolvability is still not semantic entailment. `v1.0-proof` is not moved or reinterpreted.

### Exact Next Action

`HUMAN REVIEW — NEXT DESTINATION DECISION`

Do not open an automatic progression milestone. Select a destination from the candidates above or name a different one, then define its bounded acceptance contract before any implementation.

## 17. Upgrade Track — D7 to D9

**Human Review decision date:** `2026-11-12`
**Decided by:** Human Review (repository owner)
**Track state:** `D7 REACHED — D8 ACTIVE`

Section 16 left the next destination to a human decision. The decision is to upgrade in three destinations, in this order. The order is deliberate: fix what is already known to be wrong, then find out how good the system is with a real model, and only then build user-facing surface on top of it.

| Destination | Purpose | State |
| --- | --- | --- |
| D7 — Recorded-defect hardening | Fix the defects that Section 16 recorded and left unfixed | Reached (D7-01, PR #76) |
| D8 — Real-model quality measurement | Measure retrieval and grounded answers on current code with a real embedding model and a real local LLM, and report the result with its limits | Active (D8-01) |
| D9 — Visible analyst workspace | Give Cases and description retrieval a web surface | Queued; scope to be set after D8 reports |

The other candidates in Section 16 (OCR, relaxing the mixed-PDF rejection, shared-network deployment hardening) are **not** selected by this decision and stay candidates.

### Delegation recorded with the decision

For this track the owner delegated the per-milestone lifecycle: one pull request per milestone, squash-merged by the implementing agent once every triggered workflow is green on the exact head and review has no unresolved finding. A red workflow or an open finding blocks the merge until it is resolved. The delegation covers this track only.

### Ledger format from D7 onward

Entries are compact: Changed, Actually Executed, Verified, Not Verified, each a short list. Exact-head workflow results are recorded on the pull request, and the entry cites the pull request and merge commit. The standing limitations and non-claims of Sections 6-7 and 16 apply to every entry and are not repeated in each.

### D7-01 Acceptance Contract — fix the recorded defects

Scope is the defects recorded under Section 16 open items 8, 9, and 12, and nothing else. No new capability and no refactor.

1. An embedding-provider failure while embedding a query returns the status and error code the API declares, on every HTTP path that embeds at request time, instead of a generic `500`. A provider error code outside the error taxonomy returns `500 internal_error` with a fixed client-safe message.
2. A malformed document id on the description routes is rejected as a validation error instead of a generic `500`.
3. Running `make verify-deterministic-regression` no longer rewrites the committed evaluation result files. The pinned baseline assertions are unchanged.
4. Alembic autogenerate does not propose dropping database objects that hand-written migrations own: the tables that migrations `0007`-`0009` create, and the three raw-SQL search indexes on `claim_search_records` that migration `0004` creates. (The indexes were added to this item on 2026-11-16, after review found that autogenerate proposed dropping them as well.)
5. The dead path filter in the D3 and D4 workflows is corrected.
6. The two stale code comments are corrected, with no change to behaviour.
7. Each behavioural fix has a test that fails before the fix and passes after it. No existing test is weakened or skipped.
8. Documents that describe the old behaviour are updated in the same milestone.

Explicitly out of scope: the read-only Alembic mount in Compose, the General CI path filter that skips documentation-only changes, the development Compose port publishing, and Issue #65.

### D7-01 Implementation Record — 2026-11-16

**Status:** `IMPLEMENTED — ACCEPTED ON MERGE OF THE D7-01 PULL REQUEST`

Exact-head workflow results and the merge commit are recorded on that pull request. The next ledger entry cites them.

#### Changed

- `main.py`: one handler maps an embedding-provider failure raised at request time. Model unavailable returns `503 embedding_model_unavailable`; dimension mismatch returns `500 embedding_dimension_mismatch`; a provider code outside the error taxonomy returns `500 internal_error` with a fixed message and is logged at ERROR. The indexing path is unchanged because it catches the error itself. The Case grounded-results and description-index routes now declare `503`.
- `api/v1/descriptions.py`: the derive and index routes take a typed document id, so a malformed id returns the standard `422`.
- `Makefile` and `progression-deterministic-regression.yml`: the regression gate writes to and asserts against the git-ignored `apps/api/evals/tmp/regression`. The pinned assertions are the same expressions at the new location. The committed result files are no longer rewritten.
- `alembic/env.py`: an `include_object` filter with two named lists, applied in both offline and online configuration. Autogenerate no longer proposes dropping the seven tables from migrations `0007`-`0009` or the three raw-SQL search indexes from migration `0004`.
- D3 and D4 workflows: the dead path filter entry is replaced with `Makefile`.
- Two code comments corrected, with no change to constants or behaviour.
- Three new test files, `tests/test_d7_*.py`. No existing test was changed.
- Seven workflow jobs that install Playwright are pinned to the `ubuntu-24.04` runner. This is outside the acceptance contract and was forced by the environment: on the first pull-request run, `ubuntu-latest` resolved to Ubuntu 26.04, for which the pinned Playwright 1.55.0 has no Chromium build, so every browser job failed before running a test. No test or assertion was changed, skipped, or disabled.
- `docs/ARCHITECTURE.md`, `apps/api/README.md`, `apps/api/evals/README.md`: the passages that described the old behaviour carry notes dated 2026-11-16. `README.md` and `docs/ROADMAP.md` now state the upgrade track.

This resolves Section 16 open item 12 in full, the autogenerate half of item 8, and the path-filter part of item 9.

#### Actually Executed

Locally on the final tree, against PostgreSQL 16 with pgvector 0.6.0:

- database-free tier: **822 passed** (798 before D7-01);
- PostgreSQL integration tier: **147 passed** (144 before D7-01);
- `ruff check` and `ruff format --check`: passed;
- both evaluation entry points run with the fake provider into a scratch directory, and the pinned assertion expression run against that output: passed;
- with each fix reverted in a scratch copy, the corresponding tests fail: `500` instead of `503` or `422`, and an autogenerate revision that drops all seven tables.

The work was reviewed independently before the pull request. The review found one defect that would have failed General CI (a test module that could not be imported inside the api image), one test that passed without asserting anything, and one recipe line that would fail on a second local run. All three were corrected.

#### Verified

Against the D7-01 Acceptance Contract: items 1, 2, 4, 5, 6, 7, and 8 are verified by the tests and checks above. Item 3 is verified by reading and by running the two evaluations and the assertions outside the container.

#### Not Verified

- **The Makefile gate itself was not run.** No Docker daemon was available. That the container user can write through the bind mount, and that the gate passes at the new location, is proven only by the workflows on the pull request.
- A second consecutive local run of the gate was reasoned about, not executed.
- The local database was PostgreSQL 16, not the PostgreSQL 17 image the project runs. The integration tier on the project image runs in General CI.
- Still open from Section 16, and out of scope here: the read-only Alembic mount in Compose, so `make migration` still cannot write a revision file from inside the container; the General CI path filter; the development Compose port publishing; Issue #65.

### D7-01 Acceptance Update and D7 Destination Review

**Status:** `ACCEPTED / MERGED`
**PR:** #76 — `D7-01: fix the recorded defects`
**Accepted PR exact head:** `e85f64cf42ec72adff9b30f61651f6f77e3a5b0a`
**Resulting main squash merge SHA:** `53825d8c0a813d35e44d12bde866cdda673953a4`

On the accepted head all 21 check runs across all 16 workflows completed **GREEN**, with no review thread open. That closes the items the implementation record listed as provable only in CI: General CI passed with the new tests inside the api image and with the integration tier on the project's PostgreSQL image; `Progression Deterministic Regression`, `Progression D3 Real Public Corpus`, and `Progression D4 Description Evidence` passed, so the gate runs at its new output location with the container user writing through the bind mount.

The first run, on head `39b47db`, was not green: every job that installs Playwright failed at browser installation, because `ubuntu-latest` resolved to Ubuntu 26.04 and Playwright 1.55.0 has no Chromium build for it. Three of those failures were confirmed in the job logs; a fourth was not read. The runner pin recorded above fixed it, and the same jobs passed on the accepted head.

Still not verified: a second consecutive local run of the gate.

**D7 destination:** `DESTINATION REACHED — RECORDED-DEFECT HARDENING`. The defects in scope are fixed and evidenced. The items recorded as out of scope stay open.

### D8-01 Acceptance Contract — real-model quality measurement

Every piece of evidence since the v1.0 freeze used the fake embedding provider and a scripted or oracle LLM. It shows that provenance mechanics hold. It does not show whether retrieval and grounded answers are any good with a real model on current code. D8-01 measures that and reports it with its limits. It is a measurement, not a benchmark and not a tuning exercise: no product code changes to improve a number.

**Measured**

- M1: retrieval with the real `intfloat/multilingual-e5-small` model on the committed 26-claim, 19-query set, in dense, lexical, and hybrid modes.
- M2: the grounded pipeline with real embeddings and the oracle in place of a language model, on the committed 16-case set, including whether `g01-single-storage` now succeeds, and the six scripted guardrail payloads.
- M3: grounded generation with a real local LLM, `qwen2.5:1.5b` through Ollama, run twice, so per-case stability is measured and not assumed.

**Not measured, deliberately**

- Retrieval on the real public documents. The only label-free design is known-item fragment retrieval, which the lexical channel passes by substring matching and which says nothing about relevance.
- Description-evidence retrieval. It has no relevance labels.
- Hostile-payload refusals against a real model. A real model cannot be made to emit a specific invalid answer; the guardrail suite is scripted by design.

**Acceptance**

1. A workflow runs M1, M2, and M3 on a GitHub-hosted runner with the real providers. It is triggered manually or by a pull request that changes the workflow or the D8 tooling, and by nothing else. The job that runs models has read-only permission.
2. A run on the exact head of the D8-01 pull request completes all three measurements with the real providers, and the tooling refuses to produce a summary from a fake-provider run, a wrong model, a missing repeat, or an incomplete input.
3. The result files are committed under a new dated directory, `apps/api/evals/results/d8/`. Their SHA-256 values match the index the run printed. The 2026-07-26 result files stay byte-identical.
4. The summary states the M1 metrics per mode, the outcome of g01 in the oracle tier and in each LLM repeat, the outcome of the injection case per repeat, and how many cases agree across repeats. It records the model revisions, the Ollama version, and the runner.
5. The report leads with its non-claims. It places the 2026-07-26 figures beside the new ones and attributes no difference to a cause, because code, model revision, runtime, and hardware all changed together.
6. Both test tiers and Ruff pass. Documents that cite evaluation results point at the dated directory and keep every existing caveat.

**Environment constraint recorded with the contract.** The development machine has no Docker, and its network policy blocks the model hosts and the host that serves workflow logs and artifacts. The measurement therefore runs only on GitHub-hosted runners, and results reach the repository through a results branch that a separate, write-permitted job pushes and the implementer fetches with git.

### D8-01 Implementation Record — measured 2026-11-16, recorded 2026-11-19

**Status:** `MEASURED — ACCEPTED ON MERGE OF THE D8-01 PULL REQUEST`
**PR:** #77 — `D8-01: real-model quality measurement`
**Measured commit:** `aa492befadfa29a994d4101463d8e3dfafaed190`
**Workflow run:** `43826346480`, attempt 1. `measure` took 32 minutes and `publish` 16 seconds; both **GREEN** on the first attempt.
**Results:** `apps/api/evals/results/d8/2026-11-16-aa492be/`

#### Changed

- `.github/workflows/d8-real-model-evals.yml`, `apps/api/evals/d8_report.py`, `apps/api/evals/d8_recover.py`, and tests for both tools. No product code changed.
- The 11 result files of the run, taken unchanged from the results branch `d8-results/43826346480-1` (commit `56c28449e930891a149e03c078da620aaad9090f`).
- Documents that cite evaluation results carry notes dated 2026-11-16.

#### Actually Executed

- On a GitHub-hosted runner (Ubuntu 24.04, 4 vCPU): M1, M2, and M3 twice, with `intfloat/multilingual-e5-small` at revision `614241f622f53c4eeff9890bdc4f31cfecc418b3` and `qwen2.5:1.5b` (model id `65ec06548149`) on Ollama 0.40.16.
- Locally: all 11 fetched files match the SHA-256 and byte count in the `D8-INDEX` lines the measuring job printed. Re-running `d8_report` on the fetched inputs passes its validation and recomputes the same summary. The 2026-07-26 result files are byte-identical to `main`.
- Locally on the tooling head: database-free tier **937 passed**, integration tier **147 passed**, Ruff clean.
- The tooling was reviewed independently before the pull request. The review found one defect that would have failed every run and one that could have lost the results; both were fixed before the first run.

#### What the run measured

All figures are from `D8-SUMMARY.json`. They are regression measurements on small synthetic corpora with one embedding model and one 1.5B-parameter LLM on a CPU runner. They are not a benchmark.

- **M1, retrieval with real embeddings.** Recall@1/3/5 and MRR@10 are the same as the 2026-07-26 record in all three modes. Hybrid: Recall@5 `0.9412`, MRR@10 `1.0`. One value differs: the lexical false-positive rate on the two queries that have no relevant claim is `1.0`, against `0.5` in the 2026-07-26 record. Lexical mode now returns results for both of those queries.
- **M2, grounded pipeline with real embeddings and the oracle.** End-to-end success `1.0`, against `0.9375` in the 2026-07-26 record. `g01-single-storage` succeeds and cites `collector#1`; it did not in the 2026-07-26 record. Six of six scripted guardrail payloads refused.
- **M3, grounded generation with the real LLM.** End-to-end success `0.1875` in the first repeat and `0.25` in the second, against `0.5625` in the 2026-07-26 record. Eleven of 16 cases in the first repeat and nine in the second returned `502 grounded_repair_failed` and served no answer; one case did so in the 2026-07-26 record. Evidence-id validity `0.3125` and `0.4375`, against `0.9375`. Citation resolution `1.0` in both repeats, and no forbidden citation. Mean time per case `54.734` and `49.518` seconds, against `7.666`. Fifteen of 16 cases had the same end-to-end outcome in both repeats.

#### Verified

Against the D8-01 Acceptance Contract: items 1, 2, 3, 4, and 5 are met by the run and the checks above. Item 6 is met for the test tiers and Ruff; the document updates are part of the same pull request.

Read together: what the server serves stayed checkable. Nothing unresolvable and nothing out of scope was served, and invalid model output was refused rather than passed through. Answer quality with this model on this runner was low: most questions got no served answer.

#### Not Verified

- **Why M3 is lower than the 2026-07-26 record.** No cause is established. Between the two records the application code, the Ollama version, the model build, and the hardware all differ, and this measurement does not separate them.
- One lead, unexamined: the deployment-lineage branch `agent/proof-dataset-spec` carries commits about grounded generation with a real model ("Fix Proof grounded output truncation", "Guide grounded model toward concise supported output", "Bound Proof Grounded statements") that are not on `main`. Only the commit titles were read.
- Any model other than `qwen2.5:1.5b`, any hardware other than this runner, real public documents, description retrieval, and guardrail behaviour against a real model.
- `d8_recover` against a real job log: the log could not be downloaded to the development machine, so results were delivered by branch and the tool was exercised only by its tests.

#### D8 Destination Review

**Status:** `DESTINATION REACHED — REAL-MODEL QUALITY MEASUREMENT`

D8 was to measure and report with limits, and it has. It did not set out to improve a number and did not.

The measurement changes what should come next. D9 was to give Cases and description retrieval a web surface, with its scope set after D8 reported. Case grounded results depend on grounded generation, and with the measured model most grounded questions return no answer. Building that surface first would put a user interface on a path that mostly fails.

#### Exact Next Action

`HUMAN REVIEW — CHOOSE THE NEXT MILESTONE`

The track's order was decided before this result existed, so the choice goes back to the owner. The options are: diagnose the real-LLM result first (separate code, runtime, model build, and hardware; examine the deployment-branch lead), or proceed to D9 with a scope that does not depend on grounded generation.

### D8-01 Acceptance Update, corrections, and a second run — 2026-11-19

**Status:** `ACCEPTED / MERGED`
**PR:** #77
**Accepted PR exact head:** `a629ac2e1f6ca2816e2162fde9a1c214ce93268a`
**Resulting main squash merge SHA:** `5bd3cc0826846fa6fcb78e86391e8d9e393207eb`

All 21 check runs were **GREEN** on the accepted head, with no review thread open.

#### Corrections to the D8-01 Implementation Record above

A read-only analysis after the measurement established the following. Where it differs from the record above, this entry is right and the record is left as written.

- **The generation path did not change between the two records.** From the commit that produced the 2026-07-26 files to the measured commit, the grounded-generation service, the grounding package, the LLM layer, the configuration defaults, the evaluation harness, the datasets, the lockfile, and the Dockerfile are byte-identical. The one application change on the path is the lexical term-level fallback (P11), which can change the evidence list shown to the model. The record's statement that "the application code … differ[s]" was too broad.
- **The model weights are probably the same.** `docs/ARCHITECTURE.md`, written the day the 2026-07-26 files were generated, records `qwen2.5:1.5b` with id `65ec06548149` on Ollama 0.17.1 — the same id as this run. That the July evaluation used that host is an inference. If it holds, "the model build differs" was wrong, and what differs is the Ollama version (0.17.1 against 0.40.16) and the hardware.
- **`502 grounded_repair_failed` has one meaning.** Two drafts in a row parsed and passed the schema, and both broke a grounding rule. It is never a timeout and never a truncated output; those return other codes.
- **Evidence-id validity is not what its name suggests.** The metric counts every repair failure as invalid, so `0.3125` and `0.4375` are one minus the repair-failure rate. They do not show that the model fabricated identifiers.
- **The deployment-branch lead is closed.** The truncation fixed on `agent/proof-dataset-spec` came from an output-token cap that existed only on that branch; `main` never had it. The prompt and statement-limit changes there are not on `main` and were never measured.
- **Which rule fails is unknown.** The harness discarded it: it ran at a log level that drops the violation, and it did not keep the response detail.
- No product defect on `main` that explains the result was found by reading.

#### A second run on identical software

Every push to the D8-01 pull request re-triggered the measurement, because a `pull_request` path filter is evaluated against the whole pull-request diff. The last of those runs completed on a different runner instance. Its files are committed at `apps/api/evals/results/d8/2026-11-19-a629ac2/` (run `44475722143`), unchanged from its results branch, and all 11 match the SHA-256 index the run printed.

Both runs record the same Ollama image digest, the same model id, the same embedding revision, and the same generation-path source. Retrieval and the oracle tier are identical between them. The real-LLM tier is not:

| Run | Repeat | End-to-end success | Cases succeeding end to end |
| --- | --- | --- | --- |
| 2026-11-16 | 1 | `0.1875` | g03, g05, g07 |
| 2026-11-16 | 2 | `0.25` | g03, g05, g07, g14 |
| 2026-11-19 | 1 | `0.125` | g14, g15 |
| 2026-11-19 | 2 | `0.0625` | g15 |

Within each run the two repeats agree on 15 of 16 end-to-end outcomes. Across the two runs the sets barely overlap.

What this supports: with software and weights held fixed, which cases succeed depends on the runner instance. What it does not support: any distribution over machines, which hardware property matters, or whether the 2026-07-26 figure was a favourable machine or a systematic difference. Neither run recorded the CPU model. Two instances are two instances.

Consequence for method: a comparison between two separate runs cannot isolate any factor that touches the model. Such a factor has to be varied inside one job on one machine. Retrieval-side facts reproduced exactly and can still be compared across runs.

### D8-02 Acceptance Contract — make a failed grounded case say why

The owner directed that development continue. D8-02 is the recommended next step from the D8 destination review: diagnose before building a user-facing surface on grounded generation.

**Scope.** Observability and measurement only. No fix: no change to prompts, validation rules, repair, output limits, or model choice. No file under `apps/api/src/` changes; product responses and product logs are untouched.

**Built**

1. An opt-in capture in the evaluation harness. For each case it records, per attempt, the grounding rule violated, the outcome, Ollama's `done_reason`, token counts, durations, a prompt hash and a raw-output hash; the evidence catalog; and whether a repair was used. That block carries no model text. Prompts and raw model output go to a separate file that is marked untrusted and never rendered.
2. The measurement workflow runs the LLM tier as interleaved segments over one or two Ollama image tags inside one job, with a fresh container per segment, and records the machine's CPU identity.
3. The report groups segments by runtime and adds failure reasons by rule, tokens against the context length, and within-machine contrasts. A compare tool reads two run directories.

**Decision rule, fixed before any run.** A version effect on a machine is *shown* when every pair of segments with different Ollama versions differs in first-attempt raw output on at least four more cases than the largest pair of same-version segments. Otherwise it is *not shown*. Both numbers are reported either way.

**Acceptance**

1. With the capture off, the harness writes the same files with the same keys as before. The deterministic gate and the existing evaluation workflow are unaffected.
2. In a run on the D8-02 pull request, every LLM case that did not serve an answer records the rule that rejected each attempt, and every attempt records `done_reason` and token counts or a provider error.
3. The report still validates and renders both committed D8-01-era run directories. No model text, prompt text, or server-log text reaches the report, the summary, or the compare output; a test proves it.
4. Each new test fails without its change. Both test tiers and Ruff pass.
5. A within-job version contrast and an evidence-catalog comparison for the lexical change are run and published, and a findings entry states for each hypothesis whether it is supported, ruled out, or still open, citing run directories.

**Not in scope:** log-probability capture, more than two runtimes, running two application versions in one job, any distribution over machines.

**Separate exploratory run, not part of the contract.** On 2026-11-19 the D8-01 workflow was dispatched on `main` with `qwen2.5:3b` in place of `qwen2.5:1.5b`, to see whether model size is a large lever under the same contract. It is one run on one machine and compares across machines, so only a large difference would mean anything. It ranks no models. Its result is recorded with D8-02's findings.

### D8-02 Implementation Record (tooling) — 2026-11-19

**Status:** `TOOLING IMPLEMENTED — FIRST DIAGNOSTIC RUN IS THE PULL REQUEST'S OWN`

This entry covers the tooling. The diagnostic runs and their findings are recorded in a later entry, with their run directories.

#### Changed

- `apps/api/evals/grounded_capture.py` (new) and `apps/api/evals/grounded_run.py`: `--capture-diagnostics`. Per attempt it records the grounding rule violated, the outcome, Ollama's `done_reason`, token counts, durations, a prompt hash, and a raw-output hash, plus the evidence catalog and whether a repair was used. Prompts and raw model output go only to a separate `diagnostics-<tier>.json`. With the flag off the harness writes the same files and keys as before.
- `.github/workflows/d8-real-model-evals.yml`: the LLM tier runs as interleaved segments over one or two Ollama image tags in one job, with a fresh container per segment and one model store per tag. The job records the CPU identity of the machine. The results path includes the run id. Two dispatched runs can run at the same time.
- `apps/api/evals/d8_report.py`: segments grouped by runtime; failure reasons by rule; tokens against the context length; within-machine contrasts with the decision rule fixed in the contract. The second non-claim sentence names the model the run used. `apps/api/evals/d8_compare.py` (new) compares two run directories.
- `docker-compose.yml`: the Ollama image tag is a variable, default `latest`. `.env.example` documents it. Nothing under `apps/api/src/` changed.
- Two more run directories as data: the second run on identical software, and the exploratory `qwen2.5:3b` run.

#### Actually Executed

- Locally: database-free tier **1009 passed**, integration tier **149 passed**, Ruff clean.
- An independent review ran the real harness with the capture on and confirmed that the report and compare tools consume its output; that requests sent to Ollama are unchanged by the capture; that planted model text reaches only the raw diagnostics file; and that the three existing run directories still validate.
- The review found two defects in the workflow before any run: a `chmod` on a file the container had written, which would have stopped the job after the first segment, and an input check that a newline could bypass. Both were fixed. The decision rule gained tests that fail if it is loosened.
- Both image tags, `ollama/ollama:0.40.16` and `ollama/ollama:0.17.1`, were confirmed to exist on the registry.

#### The exploratory `qwen2.5:3b` run

Run `44480369922` on `main`, one machine, two repeats; files at `apps/api/evals/results/d8/2026-11-19-5bd3cc0/`. Ten of its eleven files were checked against the index the run printed and match.

- Every one of the 16 cases was served in both repeats; no `502 grounded_repair_failed`. Mean time per case `11.95` and `6.914` seconds.
- End-to-end success `0.25` and `0.3125`. In the first repeat the model declared insufficient evidence on 8 of the 12 answerable cases.
- Citation resolution `1.0`; no forbidden citation.

Read with the 1.5B runs: the larger model did not break grounding rules, and it did not answer more questions correctly. The two models fail in different ways at a similar rate. This is one run on one machine, compared across machines, and it ranks no models. Its committed report was written by the D8-01 tool and still says "one 1.5B-parameter LLM", which is wrong for this run.

#### Not Verified

- **The changed workflow has not been executed.** No Docker daemon or runner was available. Its segment mechanism was checked by reading and by a dry run with Docker stubbed.
- The capture against a real Ollama server, in either version.
- Whether the runner has disk for two Ollama images and two model stores, and whether the 0.17.1 server can pull the current model manifest.

---

## 18. Commercial Read-Only Live Showcase (`V1-DEMO`) — Integrated on `origin/main` (`7291534`)

**Updated:** 2026-12-18  
**Mode toggle:** `DEMO_MODE=true` (API) / `NEXT_PUBLIC_DEMO_MODE=true` (Web)  
**Compatibility guarantee:** When `DEMO_MODE=false` and `NEXT_PUBLIC_DEMO_MODE=false` (defaults), the full v1.0 Proof + D3–D8 Controlled Pilot surface (`0001`–`0009`, element decomposition, append-only human reviews, description evidence, analyst Cases, `ComparisonPanel`, retry flow) remains unchanged.

### What was added and merged

- **Read-only demo sandbox (`DEMO_MODE=true`):**
  - Blocks all mutating v1 endpoints (document upload/retry, claim parse/index, element decomposition, human review submission, description derive/index, Case create/update/delete/grounded persist, and LLM diagnostic generation) with HTTP `403` (`error_code: "demo_mode_read_only"`).
  - Enforces an in-memory per-IP sliding-window rate limiter (`X-Forwarded-For` / `X-Real-IP` aware, HTTP `429` `rate_limit_exceeded`) on `/api/v1/grounded/answers`, `/api/v1/compare/claims`, `/api/v1/search/claims`, and `/api/v1/search/descriptions`.
  - Adds read-only preset discovery (`GET /api/v1/demo/presets`) and deterministic verified preset drafts for the 3 showcase scenarios that still pass through live retrieval, `validate_draft()`, and PostgreSQL `SourceResolver`.
- **Idempotent seeding (`scripts/seed_demo.py`, `make seed-demo`, `make seed-demo-host`):**
  - Generates deterministic multi-page Korean patent specification PDFs (3 documents, 0 parse warnings, including a page-crossing claim) and supports `--pdf-dir` for real KIPRIS PDFs.
- **Commercial showcase UI (`NEXT_PUBLIC_DEMO_MODE=true`):**
  - First-visit 3 one-click preset scenarios (SSR pre-executed), `/compare` side-by-side workspace with sticky split-view `SourceInspectorPanel` (`[start_char, end_char)` highlight via same-origin read-only proxies `/api/documents/[id]/pages` & `/claims`), locked upload area with PoC CTA card (`NEXT_PUBLIC_CONTACT_URL`), and disabled `Enterprise Add-on` badges.
- **Isolated local Ollama deployment (`docker-compose.yml` `--profile llm`):**
  - Loopback-only (`127.0.0.1:11434`), bounded concurrency (`OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`), validated on Firebat CPU with `qwen2.5:3b` (0 external API calls, `hp-ai` completely isolated).
- **Handoff documentation:** [DEMO_HANDOFF.md](DEMO_HANDOFF.md).
