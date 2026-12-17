# ClaimTrace v1.0 Master

> **Authoritative execution document for ClaimTrace v1.0.**
>
> Read this file before every implementation batch. `README.md` is external-facing, `docs/ARCHITECTURE.md` explains system design, and `docs/ROADMAP.md` records broader possibilities. **This file controls what ClaimTrace v1.0 is actually finishing now.**

**Last execution update:** 2026-12-17  
**Current target:** V1-DEMO Commercial Live Showcase (en route to L4 Controlled Pilot)  
**Current active batch:** V1-DEMO — Commercial Read-Only Live Showcase (after V1-02 CLOSED)

---

## 1. Goal

Turn ClaimTrace from a strong late-L3 Functional MVP into a **single-user controlled-pilot product that can be operated, reviewed, reproduced, and shown as credible delivery proof**.

Frozen v1.0 flow:

**ingest → parse → index → retrieve → ask → compare → decompose → review → verify source evidence**

The v1.0 goal is **not** production SaaS and **not** automated legal judgement.

---

## 2. Target User / Product Boundary

Target user:

- one analyst, engineer, researcher, or reviewer;
- trusted workstation or controlled on-premise environment;
- text-based Korean patent PDFs;
- needs retrieval/comparison output that can be checked against original source text.

> **ClaimTrace v1.0 is a single-user, on-premise patent analysis pilot for text-based Korean patent PDFs. It structures claims, retrieves related evidence, produces evidence-grounded answers, supports bounded document/claim comparison, decomposes claims into reviewable source-backed elements, preserves human review separately from machine output, and exposes limitations instead of inventing certainty.**

| Level | Meaning | Status |
| --- | --- | --- |
| L1 | Idea / PoC | Passed |
| L2 | Technical demo | Passed |
| L3 | Functional MVP | **Current baseline** |
| L4 | Controlled pilot | **v1.0 target** |
| L5 | Production SaaS / enterprise operations | Out of scope |

---

## 3. Current State

### Existing engine — already implemented

- FastAPI + Next.js, PostgreSQL 17 + pgvector + pg_trgm.
- PDF validation/persistence, SHA-256 identity, explicit ingestion failures.
- Page-level text with canonical `SourceLocator` provenance.
- Deterministic Korean claim parsing, dependencies, and page-relative claim spans.
- Dense, lexical, and RRF hybrid retrieval with exact source links.
- Local/self-hosted LLM boundary: Ollama, OpenAI-compatible local endpoint, deterministic fake provider.
- Strict structured-output validation and evidence-grounded Q&A using server-issued evidence IDs.
- Server-side citation resolution, explicit `insufficient_evidence`, grounded UI/source navigation.
- Deterministic + real-local-model evaluation tiers and hostile-evidence guardrails.
- Docker Compose development environment.

### Historical evidence before v1 hardening

- 876 backend tests recorded after Phase 4A-2.
- Deterministic grounded citation resolution: `1.000`.
- `qwen2.5:1.5b` grounded citation resolution: `1.000`.
- Real-model statement citation coverage: `1.000`.
- Forbidden cross-document citations: `0` in the committed evaluation.

These are **historical/committed evidence**, not a current v1 release-candidate rerun.

### Golden-path gap state

| Stage | Status | v1 delta |
| --- | --- | --- |
| 1–10: ingest through grounded Q&A | READY | Runtime re-verification only |
| 11: target/reference selection | PARTIAL | Backend contract exists; UI is V1-03 |
| 12: claim comparison | PARTIAL | Backend verified (V1-02 CLOSED); UI in V1-03 / V1-DEMO |
| 13: element decomposition | MISSING | V1-04 |
| 14: persisted human review | MISSING | V1-05 |
| 15: source verification on all analytical surfaces | PARTIAL | Search/Q&A ready; new surfaces must inherit guarantee |

**Do not rebuild stages 1–10.**

---

## 4. Frozen v1.0 Workflow

1. Upload text-based patent PDF.
2. Validate and persist document.
3. Extract page text with canonical source locators.
4. Parse claim structure and dependencies.
5. Inspect claims and jump to exact source spans.
6. Index claims.
7. Search with dense / lexical / hybrid retrieval.
8. Open search result at original source location.
9. Ask evidence-grounded question.
10. Receive cited statements or explicit insufficient evidence.
11. Select target and reference documents.
12. Select target claim and compare against related claims in the reference document.
13. Decompose claim into reviewable source-backed elements.
14. Persist reviewer judgement separately from machine output.
15. Verify every rendered analytical assertion against persisted source evidence.

**When this workflow is complete, reproducible, validated, and packaged, feature development for v1.0 stops.**

---

## 5. Scope

### In scope

- bounded target-claim vs one-reference-document comparison;
- reference-document-only retrieval and target/reference canonical source locators;
- explicit `reference_not_indexed` / `no_matches` states;
- claim element decomposition anchored to canonical claim source;
- versioned/idempotent machine output plus persisted `accepted` / `needs_correction` human review;
- clean checkout/start, empty-DB migration reproduction, deterministic demo data, CI quality gates;
- proof-oriented README, architecture visual, screenshots, demo asset, evaluation summary, visible CI, limitations, v1.0 release/tag.

### Explicit non-goals

Do not add these unless this master is deliberately re-scoped:

- OCR / scanned-PDF recovery;
- authentication / RBAC / multi-tenancy;
- public cloud hosting / Kubernetes / production deployment pipelines;
- billing / admin console / team workspace;
- chat history / memory / streaming / general tool calling / notifications;
- broad observability platform work;
- full multilingual support;
- hosted third-party LLM APIs as the default path;
- legal advice or determinations of infringement, validity, novelty, equivalence, inventive step, or patentability.

---

## 6. Execution Plan

### V1-00 — Master Freeze
**Status:** CLOSED

### V1-01 — Golden Path Gap Audit
**Status:** CLOSED

### V1-02 — Claim Comparison Backend
**Status:** **CLOSED**

Goal: smallest source-backed two-document claim comparison capability.

Acceptance:

- [x] comparison request/response contract exists;
- [x] target and reference documents must be distinct;
- [x] target claim text is the comparison query, not arbitrary caller text;
- [x] target comparison requires a completed claim parse result;
- [x] unknown target/reference document handling is explicit in database-free edge coverage;
- [x] retrieval is scoped to exactly one reference document;
- [x] service performs a defensive second scope-leak check;
- [x] target and reference results carry canonical source spans;
- [x] `reference_not_indexed` and `no_matches` are distinguishable;
- [x] API response has no legal-conclusion field;
- [x] response model enforces reference scope and coherent match/no-correspondence state;
- [x] database-free service tests added for scope/no-index/same-document behavior;
- [x] API contract tests added;
- [x] PostgreSQL-backed integration tests added for strict reference scope and source-span resolution;
- [x] edge-state tests added for missing target/reference documents, `no_matches`, missing/incomplete target parse, and missing target claim;
- [x] pure response-invariant tests added;
- [x] comparison pytest tests actually executed successfully (25/25 passed across schema/service/API/edge/integration; 901/901 full backend suite passed);
- [x] Ruff/format checks actually executed successfully (`uv run ruff check .` and `uv run ruff format --check .` both passed);
- [x] live PostgreSQL-backed scoped retrieval actually executed successfully (`alembic upgrade head` -> `0004 (head)` and `test_claim_comparison_integration.py` 3/3 passed).

### V1-DEMO — Commercial Read-Only Live Showcase (Short-Term North Star)
**Status:** **CLOSED**

Goal: Deliver a read-only B2B commercial live showcase (`DEMO_MODE=true` / `NEXT_PUBLIC_DEMO_MODE=true`) for on-premise AI PoC / contract acquisition while keeping `DEMO_MODE=false` fully compatible with the single-user controlled-pilot engine.

Scope:

- `DEMO_MODE=true` backend sandbox: block mutating endpoints (upload/parse/index writes) with structured `403`, enforce IP-based rate limiting on free-form grounded/comparison requests, and serve deterministic high-quality preset responses verified against live DB `SourceLocator` spans without violating grounding invariants;
- idempotent demo seeding (`scripts/seed_demo.py` and `make seed-demo`) ingesting, parsing, and indexing realistic multi-page Korean patent PDFs;
- `/compare` side-by-side workspace (V1-03), contextual navigation from document detail to `/search`, `/grounded`, and `/compare`, and one-click split-view source highlighting (`[EV-xxx]` and comparison spans);
- frictionless 30-second first-visit demo landing (`NEXT_PUBLIC_DEMO_MODE=true`) with 3 one-click preset scenarios (grounded Q&A, hallucination-rejection `insufficient_evidence`, cross-patent claim comparison), business-decision-maker Korean copy, PoC CTA card (`NEXT_PUBLIC_CONTACT_URL`), and disabled `Enterprise Add-on` badges for V1-04 / V1-05;
- full quality gates, live `DEMO_MODE=true` Docker Compose smoke verification, and `DEMO_HANDOFF.md`.

Strict non-goals for V1-DEMO:

- no V1-04 (claim element decomposition) backend/DB implementation;
- no V1-05 (human review persistence) backend/DB implementation;
- no weakening of `EV-xxx` opaque grounding, canonical `SourceLocator`, or non-logging privacy invariants.

### V1-03 — Comparison UI + Flow Stitching
**Status:** PLANNED

- `/compare` workspace;
- target/reference selectors and target-claim selector;
- side-by-side results with direct source navigation;
- no-match/error/loading states;
- contextual links from document detail to search, grounded Q&A, comparison.

### V1-04 — Claim Element Decomposition
**Status:** PLANNED

- element schema/persistence;
- deterministic decomposition boundary;
- source sub-spans;
- versioned/idempotent run;
- warnings for resistant claims;
- API + tests.

### V1-05 — Human Review Boundary
**Status:** PLANNED

- review record separate from machine output;
- `accepted` / `needs_correction`;
- review survives reprocessing;
- review UI + source navigation;
- persistence tests.

### V1-06 — Operational Hardening
**Status:** PLANNED

- clean clone/start;
- empty-DB migration;
- deterministic demo data;
- golden-path procedure;
- CI backend/integration/lint/frontend gates;
- failure-state validation.

### V1-07 — Final Validation + Wishket Proof
**Status:** PLANNED

- final test/evaluation run;
- README restructure;
- architecture visual;
- ≥4 useful screenshots;
- demo asset;
- limitations snapshot;
- v1.0 release/tag.

---

## 7. v1.0 Acceptance Criteria

### Functional

- [ ] Full stages 1–15 workflow usable from supported UI.
- [ ] Search/Q&A/comparison/decomposition analytical output has source navigation.
- [ ] Comparison strictly respects reference document scope and exposes no-correspondence state.
- [ ] Decomposition yields source-backed elements.
- [ ] Human review is persisted separately from machine output.

### Operational

- [ ] Clean checkout documented and verified.
- [ ] Docker Compose path starts.
- [ ] Empty-DB migrations apply.
- [ ] Demo/sample material reproduces golden path.
- [ ] CI runs backend tests, PostgreSQL integration, lint/format, frontend lint/typecheck.

### Validation

- [ ] Full automated suite passes on v1 candidate.
- [ ] Retrieval evaluation reproducible.
- [ ] Grounded deterministic evaluation reproducible.
- [ ] Real local-model validation rerun or explicitly marked not rerun.
- [ ] Citation resolution verified.
- [ ] Scope-leak and hostile-evidence guards pass.
- [ ] Comparison provenance checks pass.
- [ ] Decomposition/review persistence checks pass.
- [ ] Model-quality limitations remain visible.

### Proof

- [ ] README leads with problem → solution → demo → evidence.
- [ ] Architecture visual exists.
- [ ] At least four useful screenshots exist.
- [ ] Concise demo asset exists.
- [ ] CI status visible.
- [ ] Metrics linked to reproducible evidence.
- [ ] Limitations visible.
- [ ] v1.0 release/tag exists.

---

## 8. Execution Rules

Every batch defines: **Goal / Scope / Acceptance / Non-goals**.

Every batch update records:

### What changed
Concrete source/schema/document changes.

### What was actually executed
Commands, tests, migrations, evaluations, or inspected runtime behavior actually performed.

### What was not verified
Anything not executed.

### Remaining risks
Known uncertainty or follow-up work.

**Implementation-agent self-report is not final verification. `Tests should pass` is not evidence.**

---

## 9. Batch Closure Record — V1-02 (CLOSED)

### What changed

- comparison schema/service/dependency/API router and `POST /api/v1/compare/claims` exist;
- target persisted claim text is the only comparison query;
- retrieval is forced to `[reference_document_id]` with a defensive second scope-leak check;
- target/reference results preserve canonical source spans;
- explicit `reference_not_indexed` vs `no_matches` state exists;
- response-model invariants reject target/reference collapse, cross-reference matches, count disagreement, and contradictory no-correspondence states;
- hardened target-side lifecycle handling: `PROCESSING`, `NO_CLAIMS_FOUND`, and `FAILED` produce `claim_parse_not_completed`;
- verification fixes applied during closure:
  - removed unused `Settings` import in `apps/api/tests/test_claim_comparison_api.py`;
  - formatted `apps/api/src/claimtrace_api/api/deps.py`, `apps/api/src/claimtrace_api/api/v1/comparison.py`, and `apps/api/tests/test_claim_comparison_integration.py` with `ruff format`;
  - isolated `storage_root` to a temporary directory in `apps/api/tests/test_llm_api.py` so host non-root Linux test runs do not attempt `mkdir /data/uploads`.

### What was actually executed

- `cd apps/api && uv sync --extra dev`
- `make lint` (`uv run ruff check .`): **PASS** (0 errors)
- `make fmt-check` (`uv run ruff format --check .`): **PASS** (141 files formatted)
- `docker compose up -d postgres` + `cd apps/api && uv run alembic upgrade head` (`0004 (head)`): **PASS**
- `cd apps/api && uv run pytest tests/test_claim_comparison_*.py -v`: **PASS** (25 passed: 6 schema, 4 service, 4 API, 8 edge cases, 3 PostgreSQL integration)
- `cd apps/api && uv run pytest`: **PASS** (**901 passed, 0 failed, 0 skipped**)

### What was not verified

- CI workflow execution (deferred to V1-06);
- `/compare` UI interaction (next in V1-DEMO / V1-03).

### Remaining risks

- comparison is textual correspondence only and must never be presented as legal equivalence or infringement analysis;
- persistent CI remains deferred to V1-06.

---

## 10. Verification Evidence

| Evidence | State | Note |
| --- | --- | --- |
| Phase 4A-2 engine | VERIFIED BY REPO INSPECTION | existing implementation |
| Historical backend tests: 876 | HISTORICAL EXECUTED EVIDENCE | rerun required |
| Deterministic citation resolution 1.000 | COMMITTED EVALUATION | pre-v1 baseline |
| Ollama citation resolution 1.000 | COMMITTED EVALUATION | synthetic corpus |
| Forbidden scoped citations 0 | COMMITTED EVALUATION | grounded baseline |
| Existing stages 1–10 | VERIFIED BY STATIC INSPECTION | V1-01 |
| Comparison contract/service/API | VERIFIED (25/25 COMPARISON, 901/901 TOTAL) | V1-02 CLOSED |
| Missing comparison documents | VERIFIED BY PYTEST | `test_claim_comparison_edge_cases.py` |
| Completed target parse guard | VERIFIED BY PYTEST | `test_claim_comparison_edge_cases.py` |
| Comparison database-free tests | VERIFIED BY PYTEST | schema/service/API/edge passed |
| Comparison PostgreSQL integration coverage | VERIFIED BY LIVE POSTGRES PYTEST | `0004 (head)`, 3/3 passed |
| Comparison response invariant logic | VERIFIED BY PYTEST | `test_claim_comparison_schema.py` 6/6 passed |
| Ruff lint & format | VERIFIED BY EXECUTION | `ruff check .` & `ruff format --check .` passed |
| Current CI green | NOT PRESENT | latest source commit has no status checks |
| Clean checkout reproduction | NOT VERIFIED | V1-06 |
| Golden-path browser run | NOT VERIFIED | V1-06 |
| Current target | V1-DEMO CLOSED; ready for deployment handoff (`DEMO_HANDOFF.md`) | — |
| V1-DEMO read-only sandbox & rate limit | VERIFIED BY PYTEST + LIVE DOCKER SMOKE | 403 write block, 429 IP rate limit |
| V1-DEMO idempotent seed (`scripts/seed_demo.py`) | VERIFIED BY PYTEST + LIVE DOCKER (`multilingual-e5-small`) | 3 multi-page Korean patents, 0 warnings |
| V1-DEMO `/compare` UI + split source highlight + presets | VERIFIED BY ESLINT, TSC, NEXT BUILD, LIVE DOCKER SMOKE | All routes 200 OK |
| Full backend suite post-V1-DEMO | VERIFIED BY EXECUTION | **906/906 passed** (0 failed, 0 skipped) |
| Element decomposition | NOT IMPLEMENTED (Enterprise Add-on badge only) | V1-04 deferred |
| Persisted human review | NOT IMPLEMENTED (Enterprise Add-on badge only) | V1-05 deferred |

---

## 11. Known Risks / Unverified

- Citation resolvability is not semantic entailment.
- Current real-model evidence uses a small `qwen2.5:1.5b` model and synthetic data.
- OCR is intentionally unsupported.
- Korean rule-based claim parsing supports bounded patterns, not all patents.
- Comparison quality depends on retrieval quality and is **not legal similarity**.
- Element decomposition is a domain-judgement boundary and requires human review.
- Current test/evaluation evidence must be refreshed before release closure.
- No public multi-user security model belongs to v1.0.

---

## 12. Closure Condition

ClaimTrace v1.0 is **CLOSED** only when all three are true:

### Done enough to use

- full frozen workflow usable by a single user;
- expected failures explicit;
- source verification available for analytical output;
- comparison + decomposition/review usable at controlled-pilot level.

### Done enough to trust

- clean checkout + migrations reproduced;
- CI green;
- automated tests pass;
- retrieval/grounding evaluations reproducible;
- comparison/decomposition provenance checks pass;
- scope and hostile-evidence guards pass;
- unverified areas explicitly recorded.

### Done enough to show

- proof-oriented README;
- architecture visual;
- screenshots;
- concise demo evidence;
- visible metrics and limitations;
- v1.0 release/tag.

**When these conditions are met, stop adding features to v1.0.**