import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "answers.jsonl"
OUT = Path(__file__).resolve().parents[1] / "results" / "claim_table.csv"

def split_claims(answer):
    """Simple baseline splitter. Review its output manually before scoring."""
    parts = re.split(r'(?<=[.!?])\s+|;\s*', answer.strip())
    return [p.strip() for p in parts if p.strip()]

def is_supported(claim, contexts):
    """Keyword-overlap helper, NOT a reliable entailment judge.
    Human reviewer must make the final supported/not-supported decision.
    """
    words = {w.lower() for w in re.findall(r"[A-Za-z0-9]+", claim) if len(w) > 3}
    context_words = {w.lower() for c in contexts for w in re.findall(r"[A-Za-z0-9]+", c)}
    return bool(words) and len(words & context_words) / len(words) >= 0.5

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows, per_answer = [], []
    for line in DATA.read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        claims = split_claims(item["answer"])
        supported_count = 0
        for i, claim in enumerate(claims, 1):
            auto = is_supported(claim, item["contexts"])
            # Replace this provisional value after checking the context yourself.
            status = "supported" if auto else "not_supported"
            supported_count += status == "supported"
            rows.append((item["id"], item["question"], claim, status, "REVIEW_MANUALLY"))
        score = supported_count / len(claims) if claims else 0
        per_answer.append((item["id"], score, supported_count, len(claims)))
    import csv
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["answer_id","question","claim","provisional_status","review_required"])
        w.writerows(rows)
    avg = sum(x[1] for x in per_answer) / len(per_answer) if per_answer else 0
    print("Per-answer faithfulness (provisional; review CSV):")
    for x in per_answer: print(f"{x[0]}: {x[1]:.2f} ({x[2]}/{x[3]})")
    print(f"Average faithfulness: {avg:.2f}")
    print(f"Claim table: {OUT}")

if __name__ == "__main__": main()
