"""Record the LedgerGate demo: Playwright screencast + in-page captions.

Usage (repo root, server already running on :8000):
    python demo/record_demo.py

Produces:
    demo/raw/session.webm   raw 1920x1080 recording (25 fps)
    demo/raw/timing.json    scene timestamps for post-production
    docs/demo_poster.png    still frame used as the video poster
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import time
from pathlib import Path

from playwright.async_api import Page, async_playwright

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "demo" / "raw"
DATASET = ROOT / "evals" / "dataset"
INVOICES = ["invoice_19.pdf", "invoice_22.pdf", "invoice_25.pdf"]

BASE_URL = "http://127.0.0.1:8000"

INJECT_JS = r"""
(() => {
  if (window.__lgReady) return;
  window.__lgReady = true;
  window.__cx = innerWidth / 2;
  window.__cy = innerHeight / 2;

  const style = document.createElement('style');
  style.textContent = `
    #lg-cursor {
      position: fixed; left: 0; top: 0; width: 20px; height: 20px; z-index: 2147483647;
      pointer-events: none; transform: translate(-100px, -100px);
      filter: drop-shadow(0 2px 3px rgba(0,0,0,.45)); transition: transform .06s linear;
    }
    #lg-cap {
      position: fixed; left: 48px; bottom: 24px; transform: translateY(12px);
      z-index: 2147483646; max-width: 54%; opacity: 0; pointer-events: none;
      background: rgba(9,9,11,.92); color: #fafafa; border-radius: 10px;
      padding: 10px 18px; font: 500 17px/1.35 Inter, system-ui, sans-serif;
      letter-spacing: -0.01em; text-align: left; box-shadow: 0 12px 32px rgba(9,9,11,.28);
      transition: opacity .22s ease, transform .22s ease; backdrop-filter: blur(6px);
    }
    #lg-cap.on { opacity: 1; transform: translateY(0); }
    #lg-cap b { color: #fff; font-weight: 600; }
    #lg-cap span.k { font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 15px;
      background: rgba(255,255,255,.12); padding: 1px 6px; border-radius: 5px; }
    #lg-ring {
      position: fixed; z-index: 2147483645; pointer-events: none; border-radius: 10px;
      border: 2px solid rgba(24,24,27,.9); box-shadow: 0 0 0 6px rgba(24,24,27,.10);
      opacity: 0; transition: opacity .18s ease;
    }
    #lg-ring.on { opacity: 1; }
    #lg-csv {
      position: fixed; inset: 0; z-index: 2147483640; background: #fff; display: none;
      flex-direction: column; padding: 44px 56px;
      font: 400 14px/1.6 "JetBrains Mono", ui-monospace, monospace;
    }
    #lg-csv.on { display: flex; }
    #lg-csv .bar { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
    #lg-csv .dot { width: 8px; height: 8px; border-radius: 999px; background: #10b981; }
    #lg-csv .path { font-weight: 600; color: #18181b; font-size: 15px; }
    #lg-csv .meta { color: #71717a; font-size: 12px; }
    #lg-csv pre {
      flex: 1; overflow: hidden; margin: 0; padding: 22px 24px; border: 1px solid #e4e4e7;
      border-radius: 12px; background: #fafafa; color: #27272a; white-space: pre; font-size: 14px;
    }
    #lg-csv pre .h { color: #18181b; font-weight: 600; }
  `;
  document.head.appendChild(style);

  const cursor = document.createElement('div');
  cursor.id = 'lg-cursor';
  cursor.innerHTML = '<svg viewBox="0 0 20 20" xmlns="http://www.w3.org/2000/svg"><path d="M3 2l11.2 8.3-4.7.6 2.6 5.2-2.2 1.1-2.6-5.2-3.4 3.2z" fill="#fff" stroke="#18181b" stroke-width="1.35" stroke-linejoin="round"/></svg>';
  document.body.appendChild(cursor);

  const cap = document.createElement('div');
  cap.id = 'lg-cap';
  cap.innerHTML = '<span></span>';
  document.body.appendChild(cap);

  const ring = document.createElement('div');
  ring.id = 'lg-ring';
  document.body.appendChild(ring);

  const csv = document.createElement('div');
  csv.id = 'lg-csv';
  document.body.appendChild(csv);

  addEventListener('mousemove', (e) => {
    window.__cx = e.clientX;
    window.__cy = e.clientY;
    cursor.style.transform = `translate(${e.clientX - 2}px, ${e.clientY - 2}px)`;
  }, { passive: true });

  window.__caption = (html) => {
    cap.querySelector('span').innerHTML = html;
    cap.classList.add('on');
  };
  window.__captionOff = () => cap.classList.remove('on');
  window.__ring = (rect) => {
    if (!rect) { ring.classList.remove('on'); return; }
    ring.style.left = (rect.x - 4) + 'px';
    ring.style.top = (rect.y - 4) + 'px';
    ring.style.width = (rect.width + 8) + 'px';
    ring.style.height = (rect.height + 8) + 'px';
    ring.classList.add('on');
  };
  window.__csvShow = (text) => {
    const lines = text.split('\n').filter((l) => l.trim());
    const head = lines[0];
    const body = lines.slice(1);
    const shown = body.slice(0, 10).join('\n');
    const more = body.length - 10;
    csv.innerHTML =
      '<div class="bar"><span class="dot"></span><span class="path">GET /api/v1/invoices/export.csv</span>' +
      '<span class="meta">200 OK \u00b7 text/csv \u00b7 ' + body.length + ' rows</span></div>' +
      '<pre><span class="h">' + head + '</span>\n' + shown +
      (more > 0 ? '\n\u2026 ' + more + ' more rows' : '') + '</pre>';
    csv.classList.add('on');
  };
  window.__csvHide = () => { csv.classList.remove('on'); csv.innerHTML = ''; };
})();
"""


async def inject(page: Page) -> None:
    await page.evaluate(INJECT_JS)


async def caption(page: Page, html: str, hold: float = 2.4) -> None:
    await page.evaluate("(h) => window.__caption(h)", html)
    await asyncio.sleep(hold)


async def ring(page: Page, selector: str | None) -> None:
    if selector is None:
        await page.evaluate("window.__ring(null)")
        return
    box = await page.locator(selector).first.bounding_box()
    if box is None:
        return
    await page.evaluate("(r) => window.__ring(r)", box)


async def smooth_move(page: Page, target, duration: float = 0.6) -> None:
    if isinstance(target, tuple):
        x, y = target
    else:
        box = await target.first.bounding_box()
        if box is None:
            return
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    start = await page.evaluate("({x: window.__cx, y: window.__cy})")
    steps = max(10, int(duration * 60))
    for i in range(1, steps + 1):
        t = i / steps
        ease = 1 - (1 - t) ** 3
        await page.mouse.move(start["x"] + (x - start["x"]) * ease, start["y"] + (y - start["y"]) * ease)
        await asyncio.sleep(duration / steps)


async def click(page: Page, target, label: str | None = None) -> None:
    if isinstance(target, str):
        target = page.locator(target)
    await smooth_move(page, target, 0.5)
    if label:
        await ring(page, label)
    await asyncio.sleep(0.15)
    await page.mouse.down()
    await asyncio.sleep(0.09)
    await page.mouse.up()
    await asyncio.sleep(0.25)
    await ring(page, None)


async def wait_dashboard(page: Page) -> None:
    await page.wait_for_function(
        "() => document.querySelector('aside') && document.querySelector('aside').innerText.includes('live')"
    )
    await asyncio.sleep(0.8)


async def record() -> None:
    if RAW.exists():
        shutil.rmtree(RAW)
    RAW.mkdir(parents=True)

    timing: dict[str, float] = {}
    t0 = time.monotonic()

    def mark(name: str) -> None:
        timing[name] = round(time.monotonic() - t0, 3)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="chrome",
            args=[
                "--disable-background-timer-throttling",
                "--disable-backgrounding-occluded-windows",
                "--disable-renderer-backgrounding",
            ],
        )
        context = await browser.new_context(
            viewport={"width": 1440, "height": 810},
            record_video_dir=str(RAW),
            record_video_size={"width": 1440, "height": 810},
            accept_downloads=True,
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = await context.new_page()
        mark("start")

        await page.goto(BASE_URL, wait_until="networkidle")
        await inject(page)
        await wait_dashboard(page)
        mark("ready")

        # --- Scene 1: dashboard tour -------------------------------------------------
        await caption(
            page,
            "<b>LedgerGate</b> \u2014 zero-blind-trust invoice extraction for accounts payable",
            hold=3.0,
        )
        await smooth_move(page, page.get_by_text("Total Processed"), 0.7)
        await ring(page, "section:has-text('Total Processed')")
        await asyncio.sleep(0.6)
        await ring(page, None)

        # --- Scene 2: bulk upload ----------------------------------------------------
        await caption(
            page,
            "Three real invoice PDFs \u2192 <span class='k'>Docling</span> layout parse \u2192 "
            "<span class='k'>Pydantic AI</span> extraction \u2192 <span class='k'>Decimal</span> audit",
            hold=2.6,
        )
        files = [str(DATASET / name) for name in INVOICES]
        async with page.expect_file_chooser() as chooser_info:
            await click(
                page,
                page.get_by_text("Browse Files"),
                "label:has-text('Browse Files')",
            )
        chooser = await chooser_info.value
        await chooser.set_files(files)
        mark("upload_start")
        await page.wait_for_function(
            "() => document.querySelector('[x-data]') && document.querySelector('[x-data]')._x_dataStack[0].uploading",
            timeout=15_000,
        )
        await page.evaluate(
            "(h) => window.__caption(h)",
            "<b>Live pipeline</b>, 3 invoices: Docling parse \u2192 Pydantic AI \u2192 Decimal audit "
            "<span class='k'>played at 5\u00d7</span>",
        )
        await page.wait_for_function(
            "() => { const d = document.querySelector('[x-data]')._x_dataStack[0]; "
            "return !!d.lastError || (!d.uploading && d.invoices.length === 3); }",
            timeout=240_000,
        )
        state = await page.evaluate(
            "() => { const d = document.querySelector('[x-data]')._x_dataStack[0]; "
            "return { error: d.lastError, count: d.invoices.length }; }"
        )
        if state["error"] or state["count"] != 3:
            raise RuntimeError(f"upload failed: {state}")
        await asyncio.sleep(0.6)
        mark("upload_end")

        # --- Scene 3: what the gate did ----------------------------------------------
        await caption(
            page,
            "<b>2 exceptions flagged</b>, 1 invoice repaired by the 1\u00d7 self-correction retry and auto-approved",
            hold=3.6,
        )
        await ring(page, "table")
        await asyncio.sleep(0.6)
        await ring(page, None)

        # --- Scene 4: inspector ------------------------------------------------------
        target_row = page.locator("tbody tr").filter(has_text="Northwind Logistics").first
        await click(page, target_row, "tbody tr")
        await page.wait_for_function("() => document.querySelector('[x-data]')._x_dataStack[0].drawerOpen")
        mark("drawer_open")
        await caption(page, "<b>Inspector</b>: the exact typed JSON plus every failed audit rule", 3.0)
        await page.locator("pre").first.evaluate("(el) => el.scrollTop = 320")
        await asyncio.sleep(0.9)

        # --- Scene 5: human approval --------------------------------------------------
        note = page.get_by_placeholder("Optional reviewer note (e.g. Verified against PO #402)")
        await smooth_move(page, note, 0.4)
        await asyncio.sleep(0.2)
        await note.click()
        await note.press_sequentially("Verified against PO #402", delay=48)
        await asyncio.sleep(0.5)
        await caption(page, "<b>Human-in-the-loop</b>: approval writes a UTC timestamp + reviewer note", 2.2)
        await click(page, page.get_by_role("button", name="Approve & Post to Ledger"), "button:has-text('Approve & Post')")
        await page.wait_for_function(
            "() => document.querySelector('[x-data]')._x_dataStack[0].selectedInvoice?.status === 'approved'"
        )
        await asyncio.sleep(0.9)
        mark("approved")
        await caption(page, "Exception resolved. The audit trail keeps who, when, and why.", 2.2)

        # --- Scene 6: close drawer + approved tab -------------------------------------
        await smooth_move(page, (320, 420), 0.5)
        await page.mouse.click(320, 420)
        await page.wait_for_function("() => !document.querySelector('[x-data]')._x_dataStack[0].drawerOpen")
        await asyncio.sleep(0.5)
        await click(page, page.get_by_role("button", name=re.compile(r"^Approved")), "button:has-text('Approved')")
        await asyncio.sleep(0.9)
        await caption(page, "Approved invoices post straight to the ledger view", 2.0)

        # --- Scene 7: CSV export ------------------------------------------------------
        csv_text = await page.evaluate("async () => (await fetch('/api/v1/invoices/export.csv')).text()")
        await page.evaluate("(t) => window.__csvShow(t)", csv_text)
        await asyncio.sleep(0.5)
        await caption(page, "<b>GET /api/v1/invoices/export.csv</b> \u2014 the same ledger, ready for Excel or an ERP", 3.6)
        mark("csv")
        await page.evaluate("window.__csvHide()")
        await asyncio.sleep(0.5)

        # --- Scene 8: connections -----------------------------------------------------
        await click(page, page.get_by_role("button", name="Connections"), "button:has-text('Connections')")
        await asyncio.sleep(0.6)
        slack_input = page.get_by_placeholder("https://hooks.slack.com/services/...")
        await smooth_move(page, slack_input, 0.5)
        await slack_input.click()
        await slack_input.press_sequentially("https://hooks.slack.com/services/T000/B000/demo", delay=22)
        await asyncio.sleep(0.3)
        await caption(page, "Connectors for <b>n8n</b>, <b>Slack</b>, <b>Gmail</b>, <b>Sheets</b> and <b>MCP</b> clients", 1.8)
        slack_card = slack_input.locator("xpath=ancestor::div[contains(@class,'p-4')][1]")
        await click(page, slack_card.get_by_role("button", name="Connect"))
        await asyncio.sleep(0.8)
        mark("connections")

        # --- Scene 9: MCP settings ----------------------------------------------------
        await click(page, page.get_by_role("button", name="Settings").first)
        await page.wait_for_function("() => document.querySelector('[x-data]')._x_dataStack[0].showSettings")
        await asyncio.sleep(0.5)
        await click(page, page.get_by_role("button", name="MCP JSON"))
        await asyncio.sleep(0.8)
        await caption(page, "A native <b>MCP server</b>: Claude Code, Cursor and Antigravity get extract / list / approve tools", 2.8)
        await click(page, page.get_by_role("button", name="Copy JSON"))
        await asyncio.sleep(0.8)
        await click(page, page.get_by_role("button", name="Done"))
        await asyncio.sleep(0.6)
        mark("mcp")

        # --- Scene 10: closing shot ---------------------------------------------------
        await click(page, page.get_by_role("button", name=re.compile(r"^Ledger")), None)
        await asyncio.sleep(0.8)
        await caption(
            page,
            "Probabilistic extraction. <b>Deterministic verification.</b> Zero blind trust.",
            hold=2.6,
        )
        await page.screenshot(path=str(ROOT / "docs" / "demo_poster.png"))
        await page.evaluate("window.__captionOff()")
        await asyncio.sleep(0.8)
        mark("end")

        await context.close()
        await browser.close()

    webm = next(RAW.glob("*.webm"))
    webm.replace(RAW / "session.webm")
    (RAW / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
    print("recorded", webm.name, "scenes:", json.dumps(timing))


if __name__ == "__main__":
    asyncio.run(record())
