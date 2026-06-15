"""
card_QA_509_final.csv에서 문제유형별 균등 샘플링으로 150개 추출
각 유형당 30개 (5개 유형 × 30 = 150)
"""

import csv
import random
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).parent
SEED = 42
PER_TYPE = 30

CATEGORY_ORDER = [
    "사실추출(single-hop)",
    "비교대조",
    "복합추론(multi-hop)",
    "수치추론/계산형",
    "민감형",
]

def main():
    with open(BASE / "card_QA_509_final.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 유형별로 분류
    buckets: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        buckets[r["category"]].append(r)

    # 유형별 분포 출력
    print("[원본 유형별 분포]")
    for cat in CATEGORY_ORDER:
        print(f"  {cat}: {len(buckets[cat])}개")

    # 유형별 30개 랜덤 샘플링
    rng = random.Random(SEED)
    sampled = []
    for cat in CATEGORY_ORDER:
        pool = buckets[cat]
        if len(pool) < PER_TYPE:
            raise ValueError(f"{cat}: 샘플 수 부족 ({len(pool)} < {PER_TYPE})")
        sampled.extend(rng.sample(pool, PER_TYPE))

    # 원본 순서대로 정렬 (유형 순서 유지)
    out_path = BASE / "card_QA_150_sampled.csv"
    fieldnames = list(rows[0].keys())
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sampled)

    print(f"\n[샘플링 결과] 총 {len(sampled)}개 → {out_path}")
    for cat in CATEGORY_ORDER:
        cnt = sum(1 for r in sampled if r["category"] == cat)
        print(f"  {cat}: {cnt}개")


if __name__ == "__main__":
    main()
