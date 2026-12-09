"""Evaluate extraction accuracy (Field-Level Precision, Recall, F1) and Latency."""

import asyncio
import json
import time
from decimal import Decimal
from pathlib import Path

from app.extractor import extract_invoice_from_markdown
from app.parser import parse_document_to_markdown

DATASET_DIR = Path(__file__).resolve().parent / "dataset"
FIELDS = (
    "vendor_name",
    "invoice_number",
    "invoice_date",
    "subtotal",
    "tax",
    "total_amount",
)


def _norm(field: str, val: object) -> str:
    if field in {"subtotal", "tax", "total_amount"}:
        return f"{Decimal(str(val)):.2f}"
    return str(val).strip().lower()


async def run_eval() -> None:
    pdfs = sorted(DATASET_DIR.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(
            "No PDFs found in evals/dataset/. Run `python evals/generate_data.py` first."
        )

    counts = {f: {"tp": 0, "fp": 0, "fn": 0} for f in FIELDS}
    latencies: list[float] = []

    for pdf in pdfs:
        truth = json.loads(pdf.with_suffix(".json").read_text(encoding="utf-8"))
        t0 = time.perf_counter()
        md = parse_document_to_markdown(pdf)
        pred = (await extract_invoice_from_markdown(md)).model_dump(mode="json")
        latencies.append(time.perf_counter() - t0)

        for f in FIELDS:
            if _norm(f, pred.get(f, "")) == _norm(f, truth[f]):
                counts[f]["tp"] += 1
            else:
                counts[f]["fp"] += 1
                counts[f]["fn"] += 1

    print("| Field | Precision | Recall | F1 |")
    print("| --- | ---: | ---: | ---: |")
    for f in FIELDS:
        tp, fp, fn = counts[f]["tp"], counts[f]["fp"], counts[f]["fn"]
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        print(f"| {f} | {p:.3f} | {r:.3f} | {f1:.3f} |")

    avg_s = sum(latencies) / len(latencies)
    print(f"\nDocuments: {len(pdfs)} | Avg Latency: {avg_s:.2f}s")


if __name__ == "__main__":
    asyncio.run(run_eval())
