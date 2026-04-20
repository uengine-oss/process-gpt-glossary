# ROBO Data Glossary Standalone

Neo4j 기반 용어집 기능을 분리해, 로컬 self-hosted Supabase/Postgres와 FastAPI 백엔드, Vue 프론트엔드로 다시 구성한 standalone 프로젝트입니다.

## 포함 범위

- 용어집 CRUD
- 용어 CRUD
- 메타데이터 조회/생성: `domains`, `owners`, `tags`
- 벌크 업로드 / 추출 / 가져오기 / 롤백
- 백엔드 business calendar API 유지

## 제외 범위

- 프론트 `BusinessDayCalendar` 화면
- 별도 인증/세션 시스템
- 프론트의 Supabase 직접 접근

프론트는 `backend` REST만 호출하고, 실제 저장은 Supabase Postgres가 담당합니다.

## 프로젝트 구조

```text
.
|-- docker-compose.yaml             # 로컬 Supabase 스택
|-- supabase/
|   |-- init/                       # DB 초기화 SQL
|   `-- nginx/                      # local gateway 설정
|-- backend/                        # FastAPI backend
|   `-- p_temp_scripts/             # 단발성 검증 스크립트
|-- frontend/                       # Vue 3 glossary standalone UI
|-- p_refs/                         # 원본 참조 코드
`-- p_local/supabse_migration_report.md
```

## 기본 포트

- Supabase gateway: `http://127.0.0.1:54321`
- Supabase Studio: `http://127.0.0.1:54323`
- Supabase Postgres: `127.0.0.1:54322`
- Backend API: `http://127.0.0.1:5504`
- Frontend dev server: `http://127.0.0.1:5173`

## 사전 준비

- Docker Desktop 또는 Docker Engine + Compose
- Python 3.11+
- Node.js 20+

## 1. Supabase 실행

프로젝트 루트에서 실행합니다.

```bash
docker compose up -d
```

접근 확인:

```bash
curl http://127.0.0.1:54321/health
curl http://127.0.0.1:54323/api/platform/profile
docker exec robo-supabase-db psql -U postgres -d postgres -c "select count(*) from public.glossaries;"
```

현재 compose는 로컬 개발용 기본값을 사용합니다.

- DB password: `postgres`
- local anon key / service role key: compose 내부 기본값 사용

## 2. 환경 변수 준비

루트 `.env.example`를 참고해 `.env`를 준비합니다.

```bash
cp .env.example .env
```

프론트엔드에서 API base URL을 바꾸고 싶다면 `frontend/.env.local`에 아래를 추가하세요.

```bash
VITE_ROBO_API_BASE_URL=http://127.0.0.1:5504/robo
```

## 3. Backend 실행

의존성 설치:

```bash
python -m pip install -r backend/requirements.txt
```

서버 실행:

```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 5504
```

헬스 체크:

```bash
curl http://127.0.0.1:5504/health
curl http://127.0.0.1:5504/robo/glossary/
```

## 4. Backend 검증 스크립트 실행

서비스 계층이 실제 Supabase/Postgres에 붙는지 단발성으로 검증합니다.

```bash
python backend/p_temp_scripts/verify_supabase_backend.py
```

이 스크립트는 아래를 확인합니다.

- glossary 생성
- metadata 조회
- term 생성
- bulk import
- bulk rollback
- business calendar smoke

## 5. Frontend 실행

의존성 설치:

```bash
cd frontend
npm install
```

개발 서버:

```bash
npm run dev -- --host 127.0.0.1 --port 5173
```

프로덕션 빌드:

```bash
npm run build
```

## 6. 현재 동작 방식

- `frontend`는 `backend` REST만 호출합니다.
- `backend`는 Supabase Postgres에 직접 연결합니다.
- bulk AI enrichment는 기본적으로 서버 `.env`의 `LLM_API_KEY` 또는 `OPENAI_API_KEY`를 사용합니다.

## 참고 사항

- `p_local/supabse_migration_report.md`에 전체 마이그레이션 설계와 검토 내용이 정리되어 있습니다.
- backend는 `relatedTerms`를 저장하도록 확장되어 있지만, 현재 standalone 프론트 UI에서는 관련 용어 편집을 별도 화면으로 노출하지 않습니다.
- business calendar API는 backend 런타임 안정성을 위해 유지되지만, standalone 프론트에서는 제외되었습니다.
