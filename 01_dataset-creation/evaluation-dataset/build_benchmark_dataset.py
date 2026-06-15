"""
벤치마크 데이터셋 통합 변환 스크립트

source files:
  - bc_faq_150_source_added.csv   → 대분류: 사내FAQ  (전체 150개)
  - finance_rubric_qa_500.csv     → 대분류: 금융정보 (전체 500개)
  - card_QA_150_sampled.csv       → 대분류: 카드상품 (유형별 30개 × 5 = 150개)

target columns: no, id, 대분류, 금융토픽, 문제유형, question, ground_truth, source_tag
id format: {대분류}-{문제유형}-{금융토픽}-{번호:03d}  (번호는 조합별 1부터)
총 800개
"""

import csv
from collections import defaultdict, Counter
from pathlib import Path

BASE = Path(__file__).parent

# ── 매핑 테이블 ──────────────────────────────────────────────────────────────

TOPIC_MAP = {
    "투자/펀드": "투자및펀드",
    "카드/결제": "카드및결제",
    "대출/여신": "대출및여신",
    "예/적금": "예적금",
    "일반금융": "일반금융",
    "일반 금융": "일반금융",
    "": "",
    "투자및펀드": "투자및펀드",
    "카드및결제": "카드및결제",
    "대출및여신": "대출및여신",
    "예적금": "예적금",
}

QTYPE_MAP = {
    # card_QA_150_sampled
    "사실추출(single-hop)": "단일추론",
    "복합추론(multi-hop)": "복합추론",
    "수치추론/계산형": "수치추론및계산",
    "민감형": "민감",
    "비교대조": "비교대조",
    # bc_faq_150_source_added
    "사실추출": "단일추론",
    "복합추론": "복합추론",
    "수치추론": "수치추론및계산",
    "민감형(Sensitive)": "민감",
    # finance_rubric_qa_500
    "사실추출(Single-hop)": "단일추론",
    "비교대조(Comparison)": "비교대조",
    "복합추론(Multi-hop)": "복합추론",
    "수치추론/계산형(Numerical)": "수치추론및계산",
}


def map_topic(raw: str) -> str:
    key = raw.strip()
    if key not in TOPIC_MAP:
        raise ValueError(f"알 수 없는 금융토픽: {key!r}")
    return TOPIC_MAP[key]


def map_qtype(raw: str) -> str:
    key = raw.strip()
    if key not in QTYPE_MAP:
        raise ValueError(f"알 수 없는 문제유형: {key!r}")
    return QTYPE_MAP[key]


# ── 소스별 로더 ───────────────────────────────────────────────────────────────

def load_bc_faq_150() -> list[dict]:
    rows = []
    with open(BASE / "bc_faq_150_source_added.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            raw_source = r["출처"].strip().replace(" > ", "_")
            if raw_source.startswith("BC"):
                raw_source = raw_source[2:]
            source_tag = "BC카드_FAQ_" + raw_source
            rows.append({
                "대분류": "BC카드FAQ",
                "금융토픽": map_topic(r["토픽 분류"]),
                "문제유형": map_qtype(r["유형"]),
                "question": r["질문"].strip(),
                "ground_truth": r["정답"].strip(),
                "source_tag": source_tag,
            })
    return rows


def load_finance_rubric_500() -> list[dict]:
    rows = []
    with open(BASE / "finance_rubric_qa_500.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            raw_tag = r["source_tag"].strip().strip('"')
            rows.append({
                "대분류": "금융정보",
                "금융토픽": map_topic(r["금융토픽"]),
                "문제유형": map_qtype(r["문제유형"]),
                "question": r["질문"].strip(),
                "ground_truth": r["답변"].strip(),
                "source_tag": raw_tag,
            })
    return rows


def load_card_qa_150() -> list[dict]:
    rows = []
    with open(BASE / "card_QA_150_sampled.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rows.append({
                "대분류": "카드상품",
                "금융토픽": "카드및결제",
                "문제유형": map_qtype(r["category"]),
                "question": r["question"].strip(),
                "ground_truth": r["answer"].strip(),
                "source_tag": r["card"].strip(),
            })
    return rows


# ── ID 생성 (조합별 1부터) ────────────────────────────────────────────────────

def assign_ids(rows: list[dict]) -> list[dict]:
    counters: dict[tuple, int] = defaultdict(int)
    result = []
    for no, r in enumerate(rows, start=1):
        key = (r["대분류"], r["문제유형"], r["금융토픽"])
        counters[key] += 1
        row_id = f"{r['대분류']}-{r['문제유형']}-{r['금융토픽']}-{counters[key]:03d}"
        result.append({"no": no, "id": row_id, **r})
    return result


# ── 메인 ─────────────────────────────────────────────────────────────────────

def main():
    all_rows: list[dict] = []
    all_rows.extend(load_bc_faq_150())
    all_rows.extend(load_finance_rubric_500())
    all_rows.extend(load_card_qa_150())

    all_rows = assign_ids(all_rows)

    out_path = BASE / "benchmark_dataset.csv"
    fieldnames = ["no", "id", "대분류", "금융토픽", "문제유형", "question", "ground_truth", "source_tag"]
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"저장 완료: {out_path}")
    print(f"총 {len(all_rows)}행")

    by_source = Counter(r["대분류"] for r in all_rows)
    by_topic  = Counter(r["금융토픽"] for r in all_rows)
    by_qtype  = Counter(r["문제유형"] for r in all_rows)
    print("\n[대분류별]")
    for k, v in sorted(by_source.items()): print(f"  {k}: {v}")
    print("[금융토픽별]")
    for k, v in sorted(by_topic.items()):  print(f"  {k}: {v}")
    print("[문제유형별]")
    for k, v in sorted(by_qtype.items()):  print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
