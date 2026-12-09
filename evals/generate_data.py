"""Generate 30 synthetic labelled invoice PDFs + ground truth JSONs in evals/dataset/."""

import json
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

DATASET_DIR = Path(__file__).resolve().parent / "dataset"
VENDORS = [
    "Acme Cloud Systems",
    "Northwind Logistics",
    "Globex Industrial",
    "Initech Software",
    "Umbrella BioLabs",
    "Stark Components",
]
ITEMS_POOL = [
    ("API Hosting Tier", Decimal("120.00")),
    ("Dedicated GPU Hours", Decimal("45.50")),
    ("Enterprise Support", Decimal("250.00")),
    ("Data Storage (TB)", Decimal("30.00")),
    ("Security Audit", Decimal("400.00")),
]


def _render_pdf(pdf_path: Path, payload: dict) -> None:
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    y = 750
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, f"INVOICE - {payload['vendor_name']}")
    y -= 24
    c.setFont("Helvetica", 11)
    c.drawString(50, y, f"Invoice Number: {payload['invoice_number']}")
    c.drawString(350, y, f"Date: {payload['invoice_date']}")
    y -= 32
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Description")
    c.drawString(280, y, "Qty")
    c.drawString(340, y, "Unit Price")
    c.drawString(440, y, "Total")
    y -= 18
    c.setFont("Helvetica", 10)
    for item in payload["items"]:
        c.drawString(50, y, item["description"])
        c.drawString(280, y, str(item["quantity"]))
        c.drawString(340, y, f"${item['unit_price']}")
        c.drawString(440, y, f"${item['total_price']}")
        y -= 16
    y -= 16
    c.drawString(340, y, f"Subtotal: ${payload['subtotal']}")
    y -= 16
    c.drawString(340, y, f"Tax: ${payload['tax']}")
    y -= 18
    c.setFont("Helvetica-Bold", 11)
    c.drawString(340, y, f"Total: ${payload['total_amount']}")
    c.save()


def generate(count: int = 30, seed: int = 42) -> None:
    rng = random.Random(seed)
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    base_date = date(2026, 1, 1)

    for i in range(1, count + 1):
        chosen = rng.sample(ITEMS_POOL, k=rng.randint(1, 3))
        items = []
        subtotal = Decimal("0.00")
        for desc, price in chosen:
            qty = Decimal(rng.randint(1, 5))
            total = (qty * price).quantize(Decimal("0.01"))
            subtotal += total
            items.append(
                {
                    "description": desc,
                    "quantity": str(qty),
                    "unit_price": f"{price:.2f}",
                    "total_price": f"{total:.2f}",
                }
            )
        tax = (subtotal * Decimal("0.10")).quantize(Decimal("0.01"))
        total_amount = (subtotal + tax).quantize(Decimal("0.01"))
        payload = {
            "vendor_name": rng.choice(VENDORS),
            "invoice_number": f"INV-2026-{i:04d}",
            "invoice_date": (base_date + timedelta(days=i * 3)).isoformat(),
            "items": items,
            "subtotal": f"{subtotal:.2f}",
            "tax": f"{tax:.2f}",
            "total_amount": f"{total_amount:.2f}",
        }
        stem = f"invoice_{i:02d}"
        _render_pdf(DATASET_DIR / f"{stem}.pdf", payload)
        (DATASET_DIR / f"{stem}.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )

    print(f"Generated {count} synthetic invoices in {DATASET_DIR}")


if __name__ == "__main__":
    generate()
