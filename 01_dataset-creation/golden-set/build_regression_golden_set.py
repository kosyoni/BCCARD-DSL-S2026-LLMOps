"""
회귀 테스트 regression golden set 생성 스크립트

구성:
  - general      (200개): financial_qa_200_each8_full_all_types.xlsx
  - hard_negative  (50개): 재무회계.csv (40) + numeric_qa_20 (1).csv (10 랜덤)
  - edge_case      (50개): financial_llm_edge_cases_50.csv

출력: ../regression_golden_set.csv  (총 300개)
id 형식: {대분류}-{금융토픽}-{문제유형}-{seq:03d}  (그룹 내 순번)
"""

import os
import pandas as pd

GOLDEN_SET_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(os.path.dirname(GOLDEN_SET_DIR), "regression_golden_set.csv")
RANDOM_STATE = 42

# 명칭 정규화 매핑
QUESTION_TYPE_MAP = {
    "사실추출(Single-hop)":      "단일추론",
    "비교대조(Comparison)":      "비교대조",
    "복합추론(Multi-hop)":       "복합추론",
    "수치추론/계산형(Numerical)": "수치추론및계산",
    "민감형(Sensitive)":         "민감",
}

TOPIC_MAP = {
    "투자/펀드": "투자및펀드",
    "예/적금":  "예적금",
    "예및적금":  "예적금",
    "대출/여신": "대출및여신",
    "카드/결제": "카드및결제",
    "일반 금융": "일반금융",
}


def normalize_col(series: pd.Series, mapping: dict) -> pd.Series:
    return series.map(lambda x: mapping.get(x, x))


def make_ids(df: pd.DataFrame) -> pd.Series:
    """대분류-금융토픽-문제유형 그룹 내 순번으로 id 생성."""
    counters: dict = {}
    ids = []
    for _, row in df.iterrows():
        key = (row["대분류"], row["금융토픽"], row["문제유형"])
        counters[key] = counters.get(key, 0) + 1
        ids.append(f"{row['대분류']}-{row['금융토픽']}-{row['문제유형']}-{counters[key]:03d}")
    return pd.Series(ids, index=df.index)


# ── 1. General samples (200) ─────────────────────────────────────────────────
df_gen = pd.read_excel(
    os.path.join(GOLDEN_SET_DIR, "financial_qa_200_each8_full_all_types.xlsx")
)
assert len(df_gen) == 200, f"general 샘플 수 불일치: {len(df_gen)}"

df_gen_out = pd.DataFrame({
    "대분류":        "general",
    "금융토픽":      df_gen["금융토픽"],
    "문제유형":      df_gen["문제유형"],
    "question":     df_gen["질문"],
    "ground_truth": df_gen["답변"],
    "split_type":   "general",
})


# ── 2. Hard negatives (50) ───────────────────────────────────────────────────
# 2-a. 재무회계.csv (30개) — 번호 1-20이 두 세트로 중복되어 있으므로 row 인덱스로 처리
df_hw = pd.read_csv(os.path.join(GOLDEN_SET_DIR, "재무회계.csv")).reset_index(drop=True)
df_hw = df_hw.sample(n=30, random_state=RANDOM_STATE).reset_index(drop=True)

df_hw_out = pd.DataFrame({
    "대분류":        "hard_negative",
    "금융토픽":      "재무회계",
    "문제유형":      "수치추론및계산",
    "question":     df_hw["질문"],
    "ground_truth": df_hw["답변"],
    "split_type":   "hard_negative",
})

# 2-b. numeric_qa_20 (20개 랜덤 샘플)
df_num = pd.read_csv(os.path.join(GOLDEN_SET_DIR, "numeric_qa_20 (1).csv"))
df_num_sample = df_num.sample(n=20, random_state=RANDOM_STATE).reset_index(drop=True)

df_num_out = pd.DataFrame({
    "대분류":        "hard_negative",
    "금융토픽":      df_num_sample["topic"],
    "문제유형":      df_num_sample["qtype"],
    "question":     df_num_sample["input"],
    "ground_truth": df_num_sample["output"],
    "split_type":   "hard_negative",
})

df_hn = pd.concat([df_hw_out, df_num_out], ignore_index=True)
assert len(df_hn) == 50, f"hard_negative 샘플 수 불일치: {len(df_hn)}"


# ── 3. Edge cases (50) ───────────────────────────────────────────────────────
df_edge = pd.read_csv(os.path.join(GOLDEN_SET_DIR, "financial_llm_edge_cases_50.csv"))
assert len(df_edge) == 50, f"edge_case 샘플 수 불일치: {len(df_edge)}"

df_edge_out = pd.DataFrame({
    "대분류":        "edge_case",
    "금융토픽":      df_edge["금융토픽"],
    "문제유형":      df_edge["문제유형"],
    "question":     df_edge["question"],
    "ground_truth": df_edge["ground_truth"],
    "split_type":   "edge_case",
})


# ── 4. 병합 → 정규화 → id 생성 ───────────────────────────────────────────────
df_final = pd.concat([df_gen_out, df_hn, df_edge_out], ignore_index=True)

df_final["문제유형"] = normalize_col(df_final["문제유형"], QUESTION_TYPE_MAP)
df_final["금융토픽"]  = normalize_col(df_final["금융토픽"],  TOPIC_MAP)

df_final.insert(0, "no", range(1, len(df_final) + 1))
df_final.insert(1, "id", make_ids(df_final))

assert len(df_final) == 300, f"최종 샘플 수 불일치: {len(df_final)}"

col_order = ["no", "id", "대분류", "금융토픽", "문제유형", "question", "ground_truth", "split_type"]
df_final = df_final[col_order]

df_final.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")


# ── 5. 요약 출력 ─────────────────────────────────────────────────────────────
print("=" * 50)
print("Regression Golden Set 생성 완료")
print("=" * 50)
print(f"총 샘플 수: {len(df_final)}")
print()
print("[split_type 분포]")
print(df_final["split_type"].value_counts().to_string())
print()
print("[문제유형 분포]")
print(df_final["문제유형"].value_counts().to_string())
print()
print("[금융토픽 분포]")
print(df_final["금융토픽"].value_counts().to_string())
print()
print("[id 샘플 (각 split 첫 2개)]")
for st in ["general", "hard_negative", "edge_case"]:
    print(df_final[df_final["split_type"] == st]["id"].head(2).to_list())
print()
print(f"저장 경로: {OUTPUT_PATH}")
