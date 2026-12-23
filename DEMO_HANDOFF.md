# ClaimTrace Commercial Live Demo (`V1-DEMO`) Handoff Guide

**Last updated:** 2026-12-19  
**Target:** B2B 온프레미스 AI 구축 외주·PoC 수주용 Read-only 라이브 쇼케이스 (`V1-DEMO`)  
**Mode toggle:** `DEMO_MODE=true` (API) / `NEXT_PUBLIC_DEMO_MODE=true` (Web)  
> `DEMO_MODE=false` 및 `NEXT_PUBLIC_DEMO_MODE=false`로 설정하면 기존의 단일 사용자 온프레미스 파일럿 동작을 그대로 유지합니다.

---

## 1. Phase 1~4 실행 결과 및 검증 요약

### Phase 1 — V1-02 청구항 비교 백엔드 런타임 검증 마감 (`CLOSED`)
- **결함 수정 (최소 범위):**
  - `apps/api/tests/test_claim_comparison_api.py`: 미사용 `Settings` import 제거
  - `ruff format` 적용 (`deps.py`, `comparison.py`, `test_claim_comparison_integration.py`)
  - `apps/api/tests/test_llm_api.py`: 비루트 Linux 호스트 테스트 시 `/data/uploads` 권한 오류 방지를 위해 `build_client()` 기본 `storage_root`를 임시 디렉터리로 격리
- **실행 검증:**
  - `make lint` (`uv run ruff check .`): **PASS** (0 errors)
  - `make fmt-check` (`uv run ruff format --check .`): **PASS**
  - PostgreSQL 17 + pgvector 기동 및 `alembic upgrade head` → **`0004 (head)`** 적용 완료
  - V1-02 비교 전용 테스트 (`test_claim_comparison_*.py`): **25/25 PASS** (Schema 6, Service 4, API 4, Edge 8, PostgreSQL Integration 3)
  - 전체 백엔드 스위트: **901/901 PASS** (0 failed, 0 skipped)
- `CLAIMTRACE_V1_MASTER.md`에 V1-02 `CLOSED` 및 `V1-DEMO` 마일스톤 기록 완료.

### Phase 2 — Read-only 데모 샌드박스 & 멱등 샘플 시딩 (`apps/api`, `scripts/`)
- **보안·안정성 제어 (`DEMO_MODE=true`):**
  - 쓰기/생성 변이 엔드포인트(`POST /api/v1/documents`, `POST /api/v1/documents/{id}/claims/parse`, `POST /api/v1/documents/{id}/claims/index`, `POST /api/v1/llm/diagnostics/generate`, `POST /api/v1/llm/diagnostics/structured`)를 **HTTP `403`** (`error_code: "demo_mode_read_only"`)으로 차단하고 PoC 안내 메시지 반환.
  - IP 슬라이딩 윈도우 Rate Limiter (`claimtrace_api/demo/rate_limit.py`)를 `/api/v1/grounded/answers`, `/api/v1/compare/claims`, `/api/v1/search/claims`에 적용 (`X-Forwarded-For` / `X-Real-IP` 지원, 초과 시 **HTTP `429`**, `error_code: "rate_limit_exceeded"`).
  - 3대 프리셋 시나리오 중 Grounded Q&A 2종은 `DEMO_MODE=true`에서 실시간 하이브리드 검색으로 생성된 요청 단위 `EvidenceCatalog`(`EV-xxx`)의 실제 ID만 참조하는 결정론적 Draft를 생성한 뒤, 기존 `validate_draft()`와 PostgreSQL `SourceResolver`를 **100% 동일하게 통과**하여 원문 텍스트 무결성을 유지합니다.
  - 읽기 전용 프리셋 탐색 엔드포인트 `GET /api/v1/demo/presets` 추가.
- **멱등 시드 스크립트 (`scripts/seed_demo.py`, `make seed-demo`, `make seed-demo-host`):**
  - 다중 페이지 한국어 특허 명세서 PDF 3종(기준 배터리 특허 3p/6항·페이지 경계 걸침 청구항 포함, 유사 기술 참조 배터리 특허 2p/5항, 이종 도메인 반도체 특허 2p/3항)을 결정론적 SHA-256으로 생성해 `ingest → parse → index` 전 구간 적재.
  - `--pdf-dir` 옵션으로 실제 KIPRIS 공개특허 PDF 디렉터리 적재 지원.
- **실행 검증:**
  - 신규 `apps/api/tests/test_demo_mode.py`: **5/5 PASS** (403 차단, IP Rate Limit 429, PDF 결정론, 2회 연속 시드 멱등성 + 3대 프리셋 실 DB `SourceLocator` 인용 검증)
  - 전체 백엔드 스위트: **906/906 PASS** (0 failed, 0 skipped)

### Phase 3 — `/compare` UI + 원클릭 원문 하이라이트 + 상업용 프레이밍 (`apps/web`)
- **`/compare` 워크스페이스 (V1-03):** `POST /api/v1/compare/claims` 연동, 기준 특허/기준 청구항 동적 선택, 단일 참조 특허 Side-by-Side 대조, `reference_not_indexed`/`no_matches`/오류 상태 명시.
- **원클릭 분할 원문 하이라이트 (`SourceInspectorPanel`):**
  - `/grounded`의 `[EV-xxx]` 근거 태그 및 `/compare`의 기준/참조 청구항 구간 버튼 클릭 시 우측 고정 원문 뷰어에서 해당 페이지로 스크롤되고 `(start_char, end_char)` 정확한 문장 구간이 즉시 하이라이트됨.
  - Same-origin 읽기 전용 프록시(`/api/documents/[id]/pages`, `/api/documents/[id]/claims`)를 통해 브라우저에 백엔드 내부 주소를 노출하지 않음.
- **첫 30초 무마찰 데모 진입 (`NEXT_PUBLIC_DEMO_MODE=true`):**
  - 로그인/빈 업로드 화면 대신 **원클릭 체험 시나리오 3종**(근거 추적 Q&A / 환각 차단 실증 / 청구항 교차 비교)을 최상단 배치하고 SSR 사전 실행으로 클릭 즉시 결과 확인 가능.
  - 개발자 은어를 제거한 B2B 의사결정권자용 한국어 카피, 잠긴 업로드 영역 대체 **PoC 문의 CTA 카드**(`NEXT_PUBLIC_CONTACT_URL`, 기본값 `https://problemsolver-jeon.com`), 클릭 불가 `Enterprise Add-on` 배지(청구항 구성요소 자동 분해, 검토자 승인·이력 영속 관리) 적용.
  - 문서 상세 페이지(`/documents/[id]`)에 `/grounded`, `/compare`, `/search` 맥락 링크 추가.
- **실행 검증:** `npm run lint` (0 errors, 0 warnings), `npm run typecheck` (0 errors), `npm run build` (**PASS**).

### Phase 4 — Docker Compose 풀스택 라이브 스모크 테스트 (`DEMO_MODE=true`)
- 실제 `intfloat/multilingual-e5-small` 임베딩 모델 + PostgreSQL 17 + FastAPI + Next.js 풀스택 기동 검증:
  - `make migrate` (`0004 (head)`) 및 `make seed-demo` 1회차(`created`)·2회차(`existing`, 멱등성) 통과
  - `GET /health`, `GET /ready`, `GET /api/v1/demo/presets` (`demo_mode: true`, 3개 시나리오 `ready: true`) 통과
  - `POST /api/v1/documents` → **403 `demo_mode_read_only`** 확인
  - 시나리오 1 (Grounded Q&A): 200 OK, 검증 문장 3건 / 인용 근거 5건, 전 인용문 DB 원문 슬라이스 100% 일치
  - 시나리오 2 (Hallucination Guard): 200 OK, `insufficient_evidence: true`, 생성 문장 0건
  - 시나리오 3 (Claim Compare): 200 OK, 참조 특허 내부 매칭 5건 (타 문서 누출 0건)
  - 웹 라우트 전수 검증: `/`, `/documents`, `/documents/{id}`, `/grounded?preset=grounded-qa`, `/grounded?preset=hallucination-guard`, `/compare?preset=claim-compare`, `/api/documents/{id}/pages`, `/api/documents/{id}/claims` 모두 **200 OK** 및 핵심 UI 마커 확인.

---

## 2. `problemsolver-jeon.com` 배포 환경변수 체크리스트

서브도메인(예: `https://claimtrace.problemsolver-jeon.com`) 또는 리버스 프록시(Nginx / Caddy / Traefik) 뒤에서 운영할 때 필수 설정입니다.

### 필수 환경변수 (`.env` 또는 배포 시크릿)

| 변수명 | 권장 운영값 | 설명 |
| --- | --- | --- |
| `ENVIRONMENT` | `production` | `/docs`, `/openapi.json` 및 개발용 LLM 진단 엔드포인트 자동 비활성화 |
| `DEMO_MODE` | `true` | API 쓰기 엔드포인트 403 차단, IP Rate Limit 활성화, 3대 프리셋 검증 캐시 활성화 |
| `DEMO_RATE_LIMIT_MAX_REQUESTS` | `30` (필요 시 `15~20`으로 하향) | IP당 허용 요청 수 (윈도우 내) |
| `DEMO_RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate Limit 슬라이딩 윈도우(초) |
| `NEXT_PUBLIC_DEMO_MODE` | `true` | 상업용 라이브 쇼케이스 UX(3대 원클릭 시나리오, 업로드 잠금, PoC CTA, Add-on 배지) 활성화 |
| `NEXT_PUBLIC_CONTACT_URL` | `https://problemsolver-jeon.com` | PoC/외주 문의 CTA 링크 (필요 시 문의 폼 앵커/서브페이지 지정) |
| `CORS_ALLOW_ORIGINS` | `https://claimtrace.problemsolver-jeon.com` | 실제 서비스 도메인만 허용 |
| `POSTGRES_PASSWORD` | *(강력한 랜덤 비밀번호 생성)* | `.env.example` 기본값(`change-me-local-only`) 절대 사용 금지 |
| `API_INTERNAL_BASE_URL` | `http://api:8000` | Docker 내부 네트워크용 Next.js → FastAPI 주소 |
| `NEXT_PUBLIC_API_BASE_URL` | `https://claimtrace.problemsolver-jeon.com` | 브라우저 폴백 주소 (API 포트를 외부에 직접 열지 않는 구성을 권장) |
| `EMBEDDING_PROVIDER` | `sentence-transformers` | 실제 한국어 의미 검색(`intfloat/multilingual-e5-small`, 384d CPU) 사용 |
| `LLM_PROVIDER` | 아래 §3 참고 | 기본 `fake`로도 3대 프리셋은 고품질 동작; 자유 질문 대응 시 실제 LLM 설정 필요 |
| `LLM_DIAGNOSTICS_ENABLED` | `false` | 공개 데모에서 임의 프롬프트 진단 엔드포인트 완전 차단 |

### 근거 검색 전용 데모 (생성형 Q&A 비활성화)
`docker-compose.demo.yml`을 함께 지정하면 `/search`, `/compare`, `/documents`는 그대로 두고 생성형 Q&A만 끕니다. 홈·메뉴·문서 화면에서 Q&A 안내가 빠지고, `/grounded`는 안내 배너를 표시하며, `POST /api/v1/grounded/answers`는 `503 grounded_generation_unavailable`을 반환합니다. `EMBEDDING_PRELOAD=true`라서 API는 임베딩 모델을 불러온 뒤 요청을 받습니다. 기동 순서는 파일 상단 주석을 참고하세요.

### 리버스 프록시 및 컨테이너 배포 시 주의사항
1. **실제 클라이언트 IP 전달 필수:** Rate Limiter가 프록시 IP 하나로 묶이지 않도록 Nginx/Caddy에서 `X-Forwarded-For` 또는 `X-Real-IP` 헤더를 `api` 컨테이너까지 전달하세요.
2. **Next.js 프로덕션 이미지 전환:** `apps/web/Dockerfile`은 `dev`와 `production`(`next build` + `output: "standalone"` → `node server.js`) 멀티스테이지를 지원합니다. 공개/라이브 데모 배포 시에는 `WEB_BUILD_TARGET=production`으로 빌드하며, `NEXT_PUBLIC_DEMO_MODE=true`와 `NEXT_PUBLIC_CONTACT_URL`을 빌드 `ARG`로 함께 주입하세요. 개발용 `next dev`를 Tailscale/리버스 프록시 뒤에서 띄울 때는 `NEXT_ALLOWED_DEV_ORIGINS`에 외부 호스트명을 등록해야 `/_next/static/chunks/*.js` 403 차단을 방지할 수 있습니다.
3. **최초 기동 순서 (Production Standalone):**
   ```bash
   WEB_BUILD_TARGET=production DEMO_MODE=true NEXT_PUBLIC_DEMO_MODE=true \
     NEXT_PUBLIC_CONTACT_URL=https://problemsolver-jeon.com \
     docker compose up --build -d
   make migrate
   DEMO_MODE=true make seed-demo
   ```

---

## 3. 실서비스 공개 시 주의사항 & 권장 LLM 설정

### 현재 기본 모델(`fake` / `qwen2.5:1.5b`)의 한계
- **`LLM_PROVIDER=fake`:**
  - **3대 프리셋 시나리오**는 `DEMO_MODE=true`에서 실시간 하이브리드 검색 + `validate_draft()` + PostgreSQL `SourceResolver`를 거친 결정론적 검증 경로로 동작하므로, 지연 없이(수십 ms) 고품질 한국어 근거 답변 및 환각 차단이 완벽히 시연됩니다.
  - 단, 방문자가 **프리셋 외 자유 질문**을 직접 입력할 경우 `fake` 프로바이더는 스키마 충족용 영문 더미 문장(`"example"`)을 생성합니다.
- **`LLM_PROVIDER=ollama` + `qwen2.5:1.5b`:**
  - 1.5B 소형 모델은 CPU 파이프라인 스모크 테스트용입니다. 커밋된 평가(`apps/api/evals/results/grounded/REPORT-ollama.md`) 기준 인용 해석률은 `1.000`이나, 답변 가능성 정확도(`0.625`) 및 최종 성공률(`0.562`)이 낮아 고객 앞 자유 질문 시연용으로는 부족합니다.

### Firebat 단독 100% 온프레미스 실측 구성 (현재 적용 완료 — 상용 API 0%, `hp-ai` 완전 격리)
`docker-compose.yml`의 `--profile llm` (`ollama` 컨테이너, `127.0.0.1:11434` 루프백 전용, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`)에 **`qwen2.5:3b` (1.9 GB)**를 연결해 실측 검증 완료:

- **기동 명령어:**
  ```bash
  API_PORT=8100 WEB_PORT=3100 \
  DEMO_MODE=true NEXT_PUBLIC_DEMO_MODE=true \
  NEXT_PUBLIC_CONTACT_URL=https://problemsolver-jeon.com \
  CORS_ALLOW_ORIGINS="https://joey-dev.tail6bd8d2.ts.net:8462,http://localhost:3100" \
  LLM_PROVIDER=ollama LLM_OLLAMA_BASE_URL=http://ollama:11434 LLM_OLLAMA_MODEL=qwen2.5:3b \
  docker compose --profile llm up -d
  ```
- **실측 결과 (Ryzen 7 7735HS CPU / RAM 14 GiB):**
  - 3대 원클릭 프리셋: **`0.042s`** (`demo_preset_verified`, 실 DB `SourceLocator` 검증 통과)
  - 자유 질문 #1 (답변 가능 — 보안 통신 모듈 질의): **`31.84s` (콜드 스타트 포함)**, `ollama/qwen2.5:3b`, 한국어 근거 답변 + `[EV-001]` 정상 인용
  - 자유 질문 #2 (문서 외 정보 — 중량·가격 질의): **`13.18s` (웜)**, `ollama/qwen2.5:3b`, **`insufficient_evidence: true`**로 환각 차단 성공
  - 모델 상주 후 가용 RAM: **5.4 GiB 여유**

### 고객 실전 도입 시(GPU 서버) 권장 LLM 구성
- **자체 GPU 서버 (권장):** `LLM_PROVIDER=openai_compatible` + vLLM 또는 `LLM_PROVIDER=ollama`에 `Qwen/Qwen2.5-14B-Instruct` ~ `32B` (`LLM_STRUCTURED_OUTPUT_MODE=native_json_schema`) 적용 시 자유 질문 응답 속도와 한국어 특허 정밀도를 프로덕션 수준으로 끌어올릴 수 있습니다.

---

## 4. 실제 KIPRIS 공개특허 PDF 교체 절차

현재 시드된 3건은 저작권 이슈가 없는 합성 한국어 특허 PDF입니다. 실제 KIPRIS 공개특허 PDF(텍스트 레이어가 포함된 디지털 PDF)로 교체하려면 다음 절차를 따르세요.

1. **KIPRIS에서 텍스트 기반 공개특허 PDF 2~3건 준비**
   - 주의: 스캔 이미지 PDF(텍스트 레이어 없음)는 의도적으로 `no_extractable_text`로 거부됩니다. 반드시 텍스트 선택·복사가 가능한 디지털 PDF를 사용하세요.
   - `【청구범위】` / `【청구항 1】` 등 한국어 표준 청구항 표기가 포함된 명세서가 가장 깔끔하게 파싱됩니다.
2. **전용 데모 DB 사용 권장 (기존 데이터 보존):**
   - 혼재 DB에서 `TRUNCATE`나 삭제 명령을 실행하지 마세요. `DEMO_MODE=true`는 백엔드 허용 목록(`claimtrace_api/demo/scope.py`)으로 비데모 문서를 삭제 없이 격리합니다.
   - 실제 KIPRIS 공개특허 PDF로 교체할 때는 전용 데모 DB를 사용하거나, 아래 `--pdf-dir`로 적재된 문서 UUID를 `DEMO_ALLOWED_DOCUMENT_IDS` 환경변수에 쉼표로 지정하세요.
3. **PDF 디렉터리 마운트 후 `--pdf-dir`로 비파괴 시딩 실행**
   ```bash
   # 예: 호스트의 ./kipris_pdfs 디렉터리에 PDF 2~3건 배치 후
   docker compose run --rm -v "$(pwd)/kipris_pdfs:/tmp/kipris_pdfs:ro" \
     api python /app/scripts/seed_demo.py --pdf-dir /tmp/kipris_pdfs
   ```
   (호스트 virtualenv 실행 시: `cd apps/api && uv run python ../../scripts/seed_demo.py --pdf-dir /path/to/kipris_pdfs`)
4. **허용 목록 및 프리셋 동작 확인:**
   - `DEMO_ALLOWED_DOCUMENT_IDS=<uuid1>,<uuid2>,<uuid3>`을 설정하면 `DEMO_MODE=true`가 해당 완료 문서만 fail-closed로 노출합니다. 미설정 시에는 내장 합성 샘플 3건의 SHA-256과 일치하는 문서만 허용합니다.

---

## 5. 미해결 이슈 및 대형님이 직접 결정해야 할 사항

1. **공개 데모의 자유 질문 LLM 전략 선택:**
   - `LLM_PROVIDER=fake` 유지(비용 0원, 3대 프리셋·비교·검색 완벽 시연, 단 자유 질문은 더미 텍스트 출력) vs GPU/호환 엔드포인트 연결(자유 질문까지 고품질 한국어 응답) 중 운영 예산에 맞춰 결정이 필요합니다.
2. **프로덕션 Web Standalone 배포:**
   - `apps/web/Dockerfile`의 `production` 타겟(`WEB_BUILD_TARGET=production`)으로 `next build` + `node server.js` standalone 빌드를 사용하세요. `NEXT_PUBLIC_DEMO_MODE`, `NEXT_PUBLIC_CONTACT_URL`, `NEXT_PUBLIC_API_BASE_URL`이 `docker-compose.yml`의 `build.args`를 통해 번들에 주입됩니다.
3. **도메인 경로 및 리버스 프록시 구성:**
   - 서브도메인(`claimtrace.problemsolver-jeon.com`) 권장. 만약 서브패스(`/claimtrace`)로 배포하려면 `apps/web/next.config.ts`에 `basePath: "/claimtrace"` 설정 및 내부 링크 검증이 추가로 필요합니다.
4. **실제 KIPRIS 공개특허 PDF 선정:**
   - 타깃 영업 업종(예: 2차전지, 반도체, 바이오, AI 소프트웨어 등)에 가장 설득력 있는 KIPRIS 공개특허 2~3건을 선정해 교체하면 세일즈 임팩트가 더 높아집니다.
5. **로컬 포트 참고:**
   - 이번 검증 머신에서는 호스트 `8000` 포트가 다른 프로세스에 점유되어 있어 `API_PORT=8100 WEB_PORT=3100`으로 스모크 테스트를 완료했습니다. 배포 서버에서는 기본 `8000`/`3000` 또는 내부 Docker 네트워크 전용(리버스 프록시만 외부 노출) 구성을 권장합니다.

---

## 6. 2026-12-19 Blind User Test 상용 준비 개선 사항 (Commercial Readiness)

2026-12-19 블라인드 사용자 테스트에서 식별된 핵심 결함을 다음 범위로 수정했습니다.

1. **원문 뷰어/클라이언트 인터랙션 복구 (Priority 1):**
   - `apps/web/next.config.ts`에 `allowedDevOrigins` 및 `output: "standalone"` 추가, `apps/web/Dockerfile`에 `production` 멀티스테이지 타겟 추가 (`/_next/static/chunks/*.js` HTTP 403으로 인한 React 미하이드레이션 근본 해소).
   - `SourceInspectorPanel`에 SSR 페이지 초기 주입(`initialPagesByDoc`), 10초 fetch 타임아웃, 재시도 버튼, 검증 원문 인용 폴백 표시, 모바일 클릭 시 뷰어 자동 스크롤 추가.
2. **검증 신뢰성 표현 교정 (Priority 2):**
   - 홈·근거 Q&A·청구항 비교 UI에서 절대적 표현("환각 0%", "근거 없는 답변 0%", "모든 문장 원문 근거 검증 통과")을 제거하고, 사전 검증 예시(`demo_preset_verified`)와 실시간 로컬 AI 생성(`ollama/...`)을 명확히 구분.
   - `EV-xxx`의 요청 단위 ID 성격과 비교 점수의 후보 순위 성격(기술적 균등·법률 판단 아님)을 명시하고, 인용 범위 주의사항을 한국어로 일관 안내.
3. **답변 보류 사유 정합성 보정 (Priority 3):**
   - `grounding/validation.py`에서 검색된 청구항 후보가 1건 이상(`len(catalog) > 0`)인데 모델이 `no_retrieved_evidence`를 선택한 경우 `evidence_not_specific_enough`로 자동 정규화하여, 화면의 검색 후보 수와 보류 사유가 모순되지 않도록 수정.
4. **PoC 문의 동선 및 백엔드 데모 격리 (Priority 4 / WP1):**
   - 인앱 `/poc` 브리핑 페이지 신설(샘플 문서 수·기간은 확정 계약 조건이 아닌 협의 가능 예시로 명시, 온프레미스 설치 요건, NDA/외부 API 비의존 원칙, 원클릭 복사 + 상담 양식 열기 동선).
   - 백엔드 `claimtrace_api/demo/scope.py`에서 `DEMO_MODE=true` 시 SHA-256 검증 내장 샘플(또는 명시적 `DEMO_ALLOWED_DOCUMENT_IDS`)만 fail-closed 허용. `scripts/seed_demo.py`는 비파괴 전용(`claimtrace_api.demo.seeder` 위임)으로 정리.
5. **보안 격리 참고 (Tailscale ACL):**
   - `hp-ai → firebat:8462` 차단은 제품 결함이 아니라 Tailscale ACL의 의도된 서버 격리 정책(`06. HP-AI → Firebat Service Isolation`)입니다. 외부 데모 테스트 시에는 허용된 관리자 단말 또는 별도 승인된 경로를 사용하세요.
