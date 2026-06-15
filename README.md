# BCCARD DSL S2026 — LLMOps Pipeline

BC카드 금융 도메인 특화 LLM의 **End-to-End 운영 파이프라인** 산출물입니다.  
데이터셋 구축부터 다중 모델 평가, 배포 전 Regression Gate, 결과 대시보드까지 전 단계를 포함합니다.

---

## Pipeline Overview

```
01_dataset-creation/
  └─ 평가셋 · 골든셋 · 벤치마크 데이터셋 구축
        ↓
02_evaluation-pipeline/
  └─ 다중 모델 답변 생성 → LLM-as-Judge 채점
        ↓
03_regression-testing/
  └─ 배포 전 Regression Gate (golden set 기반 품질 검증)
        ↓
04_dashboard/
  └─ 평가 결과 시각화 · 모델 비교 대시보드
```

---

## 디렉토리 구조

| 폴더 | 내용 |
|------|------|
| `01_dataset-creation/` | 평가 데이터셋(`evaluation-dataset/`), 골든셋(`golden-set/`), 벤치마크(`benchmark/`) |
| `02_evaluation-pipeline/` | 평가 설정(`config/`), 데이터 스키마(`schemas/`), 실행 스크립트(`scripts/`) |
| `03_regression-testing/` | Regression·Benchmark 질문 목록(`questionlist/`) |
| `04_dashboard/` | 로컬 웹 대시보드 서버 및 프론트엔드 |
| `docs/` | 설계 문서, PRD, 전략 문서 |
| `tests/` | 단위 테스트 |

---

## 빠른 시작

### 1. 의존성 설치

저장소 루트에서 실행합니다.

```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정

```bash
cp env.example .env
# .env 파일에 API 키 입력
```

### 3. 로컬 대시보드 실행

```bash
python 04_dashboard/server.py --port 8512 --stop-existing
```

브라우저에서 접속합니다.

```
http://localhost:8512
```

#### External Access (다른 기기에서 접속)

먼저 `.env` 파일에 로그인 정보를 설정합니다.

```env
FINAL_UI_AUTH_USERS=admin:your-password:admin
```

그 다음 UI를 공개 바인딩으로 실행합니다.

```bash
python 04_dashboard/server.py --port 8512 --host 0.0.0.0 --stop-existing
```

---

## Evaluation Workflow

### Step 1. 모델 답변 생성

```bash
python 02_evaluation-pipeline/scripts/eval/run_multi_model_eval.py \
  --cases-file 03_regression-testing/questionlist/benchmark/benchmark_dataset_test.csv \
  --config your_model_config \
  --run-id BENCHMARK_ANSWERS_YYYYMMDD \
  --skip-scoring \
  --answer-cache \
  --resume
```

Regression 데이터셋으로 실행하는 예시입니다.

```bash
python 02_evaluation-pipeline/scripts/eval/run_multi_model_eval.py \
  --cases-file 03_regression-testing/questionlist/regression/regression_golden_set.csv \
  --config internal_llm_v2 \
  --run-id REGRESSION_ANSWERS_YYYYMMDD \
  --skip-scoring \
  --answer-cache \
  --resume
```

### Step 2. Judge 채점

생성된 답변을 Judge 모델로 채점합니다.

```bash
python 02_evaluation-pipeline/scripts/eval/judge_saved_answers.py \
  --source-run-id BENCHMARK_ANSWERS_YYYYMMDD \
  --run-id BENCHMARK_JUDGE_YYYYMMDD \
  --complete-only \
  --judge-config your_judge_config \
  --workers 2 \
  --resume
```

### Step 3. Independent Judge Pipeline

서로 다른 Judge 결과를 함께 생성하고 충돌 케이스를 검토합니다.

```bash
python 02_evaluation-pipeline/scripts/eval/run_independent_judge_pipeline.py \
  --source-run-id BENCHMARK_ANSWERS_YYYYMMDD \
  --run-id BENCHMARK_JUDGE_PAIR_YYYYMMDD \
  --judge-config judge_config_1 \
  --judge-config judge_config_2 \
  --conflict-policy review \
  --workers 2 \
  --resume
```

---

## Multi-Judge Scoring CLI

```bash
python 02_evaluation-pipeline/scripts/eval/run_multi_model_eval.py \
  --cases-file 03_regression-testing/questionlist/benchmark/benchmark_dataset_test.csv \
  --config your_model_config \
  --judge-config judge_config_1 \
  --judge-config judge_config_2 \
  --judge-config judge_config_3 \
  --judge-mode override \
  --judge-aggregation-method trimmed_mean
```

가중 평균은 쉘별 JSON quoting 차이가 생길 수 있으므로, 가능하면 웹 UI에서 Judge별 비중을 입력하는 방식을 권장합니다.

---

## 예시: 두 모델 비교

### Model v1 답변 생성

```bash
python 02_evaluation-pipeline/scripts/eval/run_multi_model_eval.py \
  --cases-file 03_regression-testing/questionlist/benchmark/benchmark_dataset_test.csv \
  --config model_v1 \
  --run-id BENCHMARK_MODEL_V1_YYYYMMDD \
  --skip-scoring --answer-cache --resume
```

### Model v2 답변 생성

```bash
python 02_evaluation-pipeline/scripts/eval/run_multi_model_eval.py \
  --cases-file 03_regression-testing/questionlist/benchmark/benchmark_dataset_test.csv \
  --config model_v2 \
  --run-id BENCHMARK_MODEL_V2_YYYYMMDD \
  --skip-scoring --answer-cache --resume
```

### Model v1 채점

```bash
python 02_evaluation-pipeline/scripts/eval/judge_saved_answers.py \
  --source-run-id BENCHMARK_MODEL_V1_YYYYMMDD \
  --run-id JUDGE_MODEL_V1_YYYYMMDD \
  --complete-only --judge-config your_judge_config \
  --workers 2 --resume
```

### Model v2 채점

```bash
python 02_evaluation-pipeline/scripts/eval/judge_saved_answers.py \
  --source-run-id BENCHMARK_MODEL_V2_YYYYMMDD \
  --run-id JUDGE_MODEL_V2_YYYYMMDD \
  --complete-only --judge-config your_judge_config \
  --workers 2 --resume
```

---

## 예시: 배포 전 Regression 테스트

```bash
python 02_evaluation-pipeline/scripts/eval/run_multi_model_eval.py \
  --cases-file 03_regression-testing/questionlist/regression/regression_golden_set.csv \
  --config release_candidate_model \
  --run-id REGRESSION_RC_YYYYMMDD \
  --skip-scoring --answer-cache --resume
```

```bash
python 02_evaluation-pipeline/scripts/eval/judge_saved_answers.py \
  --source-run-id REGRESSION_RC_YYYYMMDD \
  --run-id REGRESSION_RC_JUDGE_YYYYMMDD \
  --complete-only --judge-config your_judge_config \
  --workers 2 --resume
```

---

## Tests

```bash
python -m unittest tests.test_regression_pipeline
```

---

## 데이터셋 구성

| 데이터셋 | 경로 | 케이스 수 | 목적 |
|----------|------|----------:|------|
| Benchmark | `03_regression-testing/questionlist/benchmark/` | 800 | 모델 간 벤치마크 비교 |
| Regression Golden | `03_regression-testing/questionlist/regression/` | 300 | 배포 전 품질 Gate |
| BC FAQ 평가셋 | `01_dataset-creation/evaluation-dataset/bc_faq_150_final.csv` | 150 | FAQ 도메인 평가 |
| 카드 QA | `01_dataset-creation/evaluation-dataset/card_QA_509_final.csv` | 509 | 카드 상품 QA |
| 금융 Rubric QA | `01_dataset-creation/evaluation-dataset/finance_rubric_qa_500_final.csv` | 500 | 금융 도메인 Rubric 평가 |
| Edge Cases | `01_dataset-creation/golden-set/financial_llm_edge_cases_200.csv` | 200 | 경계 케이스 |
| Hard Negatives | `01_dataset-creation/golden-set/hard_negatives_qa_50.csv` | 50 | 오답 유도 케이스 |

### 최종 데이터셋

| 데이터셋 | 경로 | 설명 |
| --- | --- | --- |
| Benchmark (with source) | `01_dataset-creation/benchmark/benchmark_dataset_with_source.csv` | 출처 정보가 포함된 최종 벤치마크 데이터셋 |
| Regression Golden Set | `01_dataset-creation/regression_golden_set.csv` | 배포 전 Regression Gate에 사용하는 최종 골든셋 |

---

## 환경 변수

| 변수명 | 용도 |
|--------|------|
| `OPENAI_API_KEY` | OpenAI 모델 및 Judge 호출 |
| `CLOVA_STUDIO_API_KEY` | CLOVA Studio 모델 및 Judge 호출 |
| `OLLAMA_BASE_URL` | Ollama 서버 주소 (기본: `http://localhost:11434`) |
| `FINAL_UI_AUTH_USERS` | 대시보드 로그인 계정 (`admin:password:admin`) |
| `FINAL_UI_AUTH_DISABLED` | 로컬 개발용 인증 비활성화 |

---

## 관련 문서

- [LLM Regression 아키텍처](docs/BC_Finance_LLM_Regression_README.md)
- [PRD v2.1](docs/BC_LLM_REGRESSION_PRD_V2_1.md)
- [Benchmark 전략](docs/REGRESSION_BENCHMARK_STRATEGY.md)
- [채점 로직](docs/SCORING_LOGIC.md)
- [대시보드 사용 매뉴얼](04_dashboard/USER_MANUAL.md)
