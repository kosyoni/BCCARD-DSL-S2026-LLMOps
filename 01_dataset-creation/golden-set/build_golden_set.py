"""
Golden Set CSV 변환 스크립트

입력 CSV를 읽어 각 행을 규칙 기반으로 검증/분류하고
Golden Set 형식의 golden_set.csv와 오류 행 error_log.csv를 생성한다.

Usage:
    python build_golden_set.py --input input.csv --output golden_set.csv
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
from tqdm import tqdm

# ── 허용값 상수 ─────────────────────────────────────────────────────────────

ALLOWED_CATEGORIES = {"normal", "hard_negative", "boundary"}

ALLOWED_TOPICS = {"투자및펀드", "일반금융", "대출및여신", "카드및결제", "예적금"}

ALLOWED_PROBLEM_TYPES_BY_CATEGORY: dict[str, set[str]] = {
    "normal":        {"normal"},
    "hard_negative": {"numerical_hal", "legal_hal", "negation_hal"},
    "boundary":      {"nac_boundary", "oos_boundary", "amb_boundary"},
}

ALLOWED_OUTPUT_TYPES = {"factual", "refusal", "clarification"}

CATEGORY_WEIGHT: dict[str, int] = {
    "normal":        1,
    "hard_negative": 4,
    "boundary":      4,
}

REQUIRED_INPUT_COLS = {
    "question",
    "category",
    "topic",
    "problem_type",
    "expected_output",
    "expected_output_type",
}


# ── 검증 함수 ────────────────────────────────────────────────────────────────

def validate_row(row: pd.Series) -> list[str]:
    """단일 행을 검증하고 오류 메시지 목록을 반환한다. 빈 리스트 → 유효."""
    errors: list[str] = []

    category = str(row.get("category", "")).strip()
    topic = str(row.get("topic", "")).strip()
    problem_type = str(row.get("problem_type", "")).strip()
    output_type = str(row.get("expected_output_type", "")).strip()

    if category not in ALLOWED_CATEGORIES:
        errors.append(f"category 허용값 아님: '{category}'")

    if topic not in ALLOWED_TOPICS:
        errors.append(f"topic 허용값 아님: '{topic}'")

    if category in ALLOWED_CATEGORIES:
        allowed_pt = ALLOWED_PROBLEM_TYPES_BY_CATEGORY[category]
        if problem_type not in allowed_pt:
            errors.append(
                f"problem_type '{problem_type}'은 category '{category}'에 허용되지 않음"
                f" (허용: {sorted(allowed_pt)})"
            )
    else:
        # category 자체가 잘못됐으면 problem_type 매핑 검사 생략
        if problem_type not in {pt for pts in ALLOWED_PROBLEM_TYPES_BY_CATEGORY.values() for pt in pts}:
            errors.append(f"problem_type 허용값 아님: '{problem_type}'")

    if output_type not in ALLOWED_OUTPUT_TYPES:
        errors.append(f"expected_output_type 허용값 아님: '{output_type}'")

    return errors


# ── 변환 함수 ────────────────────────────────────────────────────────────────

def assign_case_id(seq: int) -> str:
    """순번을 GS-NNN 형식으로 변환한다."""
    return f"GS-{seq:03d}"


def build_output_row(seq: int, row: pd.Series) -> dict:
    """유효한 입력 행 → 출력 컬럼 딕셔너리."""
    category = str(row["category"]).strip()
    return {
        "case_id":              assign_case_id(seq),
        "category":             category,
        "weight":               CATEGORY_WEIGHT[category],
        "topic":                str(row["topic"]).strip(),
        "problem_type":         str(row["problem_type"]).strip(),
        "question":             str(row["question"]).strip(),
        "expected_output":      str(row["expected_output"]).strip(),
        "expected_output_type": str(row["expected_output_type"]).strip(),
    }


# ── 파이프라인 ───────────────────────────────────────────────────────────────

def load_input(path: str) -> pd.DataFrame:
    """입력 CSV를 읽고 필수 컬럼 존재 여부를 확인한다."""
    df = pd.read_csv(path, encoding="utf-8-sig")
    missing = REQUIRED_INPUT_COLS - set(df.columns)
    if missing:
        print(f"[ERROR] 입력 파일에 필수 컬럼 누락: {sorted(missing)}", file=sys.stderr)
        sys.exit(1)
    return df


def process(df: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    """
    전체 행을 순회하며 유효/오류 행을 분리한다.

    Returns:
        valid_rows   : 출력 컬럼 딕셔너리 목록 (golden_set.csv용)
        invalid_rows : 원본 컬럼 + error_reason 딕셔너리 목록 (error_log.csv용)
    """
    valid_rows: list[dict] = []
    invalid_rows: list[dict] = []
    seq = 1

    for _, row in tqdm(df.iterrows(), total=len(df), desc="Processing rows", unit="row"):
        errors = validate_row(row)
        if errors:
            entry = row.to_dict()
            entry["error_reason"] = " | ".join(errors)
            invalid_rows.append(entry)
        else:
            valid_rows.append(build_output_row(seq, row))
            seq += 1

    return valid_rows, invalid_rows


def save_outputs(
    valid_rows: list[dict],
    invalid_rows: list[dict],
    output_path: str,
) -> None:
    """유효 행을 golden_set.csv에, 오류 행을 error_log.csv에 저장한다."""
    output_dir = Path(output_path).parent

    # golden_set.csv
    df_out = pd.DataFrame(valid_rows)
    df_out.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"[OK] golden_set.csv 저장 완료 → {output_path}  ({len(df_out)}행)")

    # error_log.csv
    if invalid_rows:
        error_path = output_dir / "error_log.csv"
        df_err = pd.DataFrame(invalid_rows)
        df_err.to_csv(error_path, index=False, encoding="utf-8-sig")
        print(f"[WARN] error_log.csv 저장 완료 → {error_path}  ({len(df_err)}행)")
    else:
        print("[OK] 검증 오류 없음 — error_log.csv 생성 생략")


def print_summary(valid_rows: list[dict], invalid_rows: list[dict]) -> None:
    """처리 결과 요약을 출력한다."""
    total = len(valid_rows) + len(invalid_rows)
    print()
    print("=" * 50)
    print("Golden Set 변환 완료")
    print("=" * 50)
    print(f"  전체 입력 행수 : {total}")
    print(f"  유효 행수      : {len(valid_rows)}")
    print(f"  오류 행수      : {len(invalid_rows)}")

    if valid_rows:
        df_v = pd.DataFrame(valid_rows)
        print()
        print("[category 분포]")
        print(df_v["category"].value_counts().to_string())
        print()
        print("[topic 분포]")
        print(df_v["topic"].value_counts().to_string())
        print()
        print("[weight 분포]")
        print(df_v["weight"].value_counts().sort_index().to_string())


# ── CLI 진입점 ────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="입력 CSV → Golden Set CSV 변환 스크립트"
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="입력 CSV 파일 경로 (question, category, topic, problem_type, expected_output, expected_output_type)",
    )
    parser.add_argument(
        "--output", "-o",
        default="golden_set.csv",
        help="출력 golden_set.csv 경로 (기본값: golden_set.csv)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    df = load_input(args.input)
    valid_rows, invalid_rows = process(df)
    save_outputs(valid_rows, invalid_rows, args.output)
    print_summary(valid_rows, invalid_rows)


if __name__ == "__main__":
    main()
