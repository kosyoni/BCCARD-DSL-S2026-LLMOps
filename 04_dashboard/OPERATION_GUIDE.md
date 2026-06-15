# Quick Start

저장소 루트에서 실행합니다.

의존성을 먼저 설치합니다.

```bash
python -m pip install -r requirements.txt
```

로컬 대시보드를 실행합니다.

```bash
python scripts/run_final_ui.py --port 8512 --stop-existing
```

브라우저에서 다음 주소로 접속합니다.

```text
http://localhost:8512
```

---

## External Access

다른 기기에서 UI에 접속해야 하는 경우 공개 바인딩으로 실행할 수 있습니다.

공개 바인딩을 사용할 때는 반드시 인증 정보를 먼저 설정합니다.

먼저 `.env` 파일에 로그인 정보를 설정합니다.

```env
FINAL_UI_AUTH_USERS=admin:your-password:admin
```

그 다음 UI를 공개 바인딩으로 실행합니다.

```bash
python scripts/run_final_ui.py --port 8512 --host 0.0.0.0 --stop-existing
```

브라우저에서 서버 IP와 포트를 사용해 접속합니다.

```text
http://{server-ip}:8512
```

---

## Environment Variables

API key와 접속 정보는 `.env` 또는 실행 환경 변수로 관리합니다.

| 이름                       | 용도                                                      |
| ------------------------ | ------------------------------------------------------- |
| `FINAL_UI_AUTH_USERS`    | UI 로그인 계정. 예: `admin:password:admin,user:password:user` |
| `FINAL_UI_AUTH_TOKEN`    | 토큰 기반 관리자 접근                                            |
| `FINAL_UI_AUTH_DISABLED` | 로컬 개발용 인증 비활성화                                          |
| `OLLAMA_BASE_URL`        | Ollama 서버 주소. 기본값: `http://afsd.iptime.org:11434`       |
| `CLOVA_STUDIO_API_KEY`   | CLOVA Studio 모델 또는 Judge 호출용 API key                    |
| `OPENAI_API_KEY`         | OpenAI 모델 또는 Judge 호출용 API key                          |

예시는 다음과 같습니다.

```env
OLLAMA_BASE_URL=http://<ollama-server-ip>:11434
OPENAI_API_KEY=your-openai-api-key
CLOVA_STUDIO_API_KEY=your-clova-api-key
FINAL_UI_AUTH_USERS=admin:your-password:admin
```

---

## Evaluation Workflow

### 1. Generate Model Answers

먼저 평가 대상 모델의 답변을 생성합니다.

```bash
python scripts/eval/run_multi_model_eval.py \
  --cases-file questionlist/benchmark/benchmark_dataset_test.csv \
  --config your_model_config \
  --run-id BENCHMARK_ANSWERS_YYYYMMDD \
  --skip-scoring \
  --answer-cache \
  --resume
```

Regression 데이터셋으로 실행하는 예시는 다음과 같습니다.

```bash
python scripts/eval/run_multi_model_eval.py \
  --cases-file questionlist/regression/regression_golden_set.csv \
  --config internal_llm_v2 \
  --run-id REGRESSION_ANSWERS_YYYYMMDD \
  --skip-scoring \
  --answer-cache \
  --resume
```

### 2. Score Saved Answers with Judge

생성된 답변을 Judge 모델로 채점합니다.

```bash
python scripts/eval/judge_saved_answers.py \
  --source-run-id BENCHMARK_ANSWERS_YYYYMMDD \
  --run-id BENCHMARK_JUDGE_YYYYMMDD \
  --complete-only \
  --judge-config your_judge_config \
  --workers 2 \
  --resume
```

### 3. Run Independent Judge Pipeline

서로 다른 Judge 결과를 함께 생성하고, 충돌 케이스를 검토할 수 있습니다.

```bash
python scripts/eval/run_independent_judge_pipeline.py \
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

CLI에서 `run_multi_model_eval.py`를 직접 실행할 때는 다음 옵션을 사용할 수 있습니다.

```bash
python scripts/eval/run_multi_model_eval.py \
  --cases-file questionlist/benchmark/benchmark_dataset_test.csv \
  --config your_model_config \
  --judge-config judge_config_1 \
  --judge-config judge_config_2 \
  --judge-config judge_config_3 \
  --judge-mode override \
  --judge-aggregation-method trimmed_mean
```

가중 평균은 쉘별 JSON quoting 차이가 생길 수 있으므로, 가능하면 웹 UI에서 Judge별 비중을 입력하는 방식을 권장합니다.

---

## Dashboard

평가 결과는 로컬 웹 대시보드에서 확인할 수 있습니다.

```bash
python scripts/run_final_ui.py --port 8512 --stop-existing
```

접속 주소는 다음과 같습니다.

```text
http://localhost:8512
```

---

## Example: Compare Two Models

### Generate Answers for Model v1

```bash
python scripts/eval/run_multi_model_eval.py \
  --cases-file questionlist/benchmark/benchmark_dataset_test.csv \
  --config model_v1 \
  --run-id BENCHMARK_MODEL_V1_YYYYMMDD \
  --skip-scoring \
  --answer-cache \
  --resume
```

### Generate Answers for Model v2

```bash
python scripts/eval/run_multi_model_eval.py \
  --cases-file questionlist/benchmark/benchmark_dataset_test.csv \
  --config model_v2 \
  --run-id BENCHMARK_MODEL_V2_YYYYMMDD \
  --skip-scoring \
  --answer-cache \
  --resume
```

### Score Model v1

```bash
python scripts/eval/judge_saved_answers.py \
  --source-run-id BENCHMARK_MODEL_V1_YYYYMMDD \
  --run-id JUDGE_MODEL_V1_YYYYMMDD \
  --complete-only \
  --judge-config your_judge_config \
  --workers 2 \
  --resume
```

### Score Model v2

```bash
python scripts/eval/judge_saved_answers.py \
  --source-run-id BENCHMARK_MODEL_V2_YYYYMMDD \
  --run-id JUDGE_MODEL_V2_YYYYMMDD \
  --complete-only \
  --judge-config your_judge_config \
  --workers 2 \
  --resume
```

---

## Example: Run Regression Test Before Deployment

배포 전 회귀테스트는 다음과 같이 실행할 수 있습니다.

```bash
python scripts/eval/run_multi_model_eval.py \
  --cases-file questionlist/regression/regression_golden_set.csv \
  --config release_candidate_model \
  --run-id REGRESSION_RC_YYYYMMDD \
  --skip-scoring \
  --answer-cache \
  --resume
```

```bash
python scripts/eval/judge_saved_answers.py \
  --source-run-id REGRESSION_RC_YYYYMMDD \
  --run-id REGRESSION_RC_JUDGE_YYYYMMDD \
  --complete-only \
  --judge-config your_judge_config \
  --workers 2 \
  --resume
```

---

## Tests

주요 단위 테스트는 다음 명령으로 실행할 수 있습니다.

```bash
python -m unittest tests.test_regression_pipeline
```
