"""Render the 1920x1080 intro and outro cards for the demo video."""

from __future__ import annotations

import asyncio
import base64
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "demo" / "raw"
LOGO = "data:image/svg+xml;base64," + base64.b64encode(
    (ROOT / "static" / "logo.svg").read_bytes()
).decode()

BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1920px; height: 1080px; overflow: hidden; }
body {
  background: #09090b;
  color: #fafafa;
  font-family: Inter, 'Segoe UI', system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
  position: relative;
}
.glow {
  position: absolute; inset: 0;
  background:
    radial-gradient(900px 520px at 18% 8%, rgba(52, 211, 153, 0.13), transparent 60%),
    radial-gradient(700px 500px at 92% 96%, rgba(113, 113, 122, 0.16), transparent 65%);
}
.grid {
  position: absolute; inset: 0;
  background-image: linear-gradient(rgba(255,255,255,.035) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(255,255,255,.035) 1px, transparent 1px);
  background-size: 64px 64px;
  mask-image: radial-gradient(circle at 50% 45%, #000 30%, transparent 78%);
}
.wrap { position: relative; height: 100%; padding: 96px 120px; display: flex; flex-direction: column; }
.brand { display: flex; align-items: center; gap: 16px; }
.brand img { width: 44px; height: 44px; border-radius: 10px; }
.brand .name { font-size: 22px; font-weight: 600; letter-spacing: -0.02em; }
.brand .tag { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 13px; color: #71717a;
  border: 1px solid #27272a; border-radius: 999px; padding: 4px 12px; }
.mid { flex: 1; display: flex; flex-direction: column; justify-content: center; max-width: 1280px; }
h1 { font-size: 84px; line-height: 1.04; letter-spacing: -0.035em; font-weight: 600; }
h1 .accent { color: #a1a1aa; }
p.sub { margin-top: 28px; font-size: 28px; line-height: 1.45; color: #a1a1aa; max-width: 1060px; }
p.sub b { color: #e4e4e7; font-weight: 500; }
.chips { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 40px; }
.chip { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 16px; color: #d4d4d8;
  border: 1px solid #27272a; background: rgba(24,24,27,.7); border-radius: 10px; padding: 10px 16px; }
.foot { display: flex; align-items: center; justify-content: space-between; color: #71717a; font-size: 18px; }
.foot .left { display: flex; align-items: center; gap: 10px; }
.dot { width: 8px; height: 8px; border-radius: 999px; background: #34d399; }
.mono { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 17px; }
"""

HEAD = (
    '<!doctype html><html><head><meta charset="utf-8">'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600'
    '&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">'
    f"<style>{BASE_CSS}</style></head><body>"
    '<div class="glow"></div><div class="grid"></div>'
    '<div class="wrap">'
    f'<div class="brand"><img src="{LOGO}" alt=""><span class="name">LedgerGate</span>'
)

INTRO_HTML = (
    HEAD
    + '<span class="tag">accounts payable</span></div><div class="mid">'
    '<h1>Probabilistic extraction.<br><span class="accent">Deterministic verification.</span></h1>'
    '<p class="sub">Every invoice passes a <b>Decimal audit gate</b> before it can reach the ledger.</p>'
    '<div class="chips"><span class="chip">Docling</span><span class="chip">Pydantic AI</span>'
    '<span class="chip">FastAPI</span><span class="chip">MCP</span></div></div>'
    '<div class="foot"><span class="left"><span class="dot"></span>'
    '<span class="mono">live demo \u00b7 1080p</span></span>'
    '<span class="mono">github.com/MAhsaanUllah/ledgergate-ai</span></div>'
    "</div></body></html>"
)

OUTRO_HTML = (
    HEAD
    + '<span class="tag">zero blind trust</span></div><div class="mid">'
    '<h1>Two exceptions caught.<br><span class="accent">Nothing slipped into the ledger.</span></h1>'
    '<p class="sub">SHA-256 idempotency \u00b7 1\u00d7 self-correction retry \u00b7 '
    "human-in-the-loop approval with UTC audit trail</p>"
    '<div class="chips"><span class="chip">15/15 tests</span>'
    '<span class="chip">MIT license</span><span class="chip">docker compose up</span></div></div>'
    '<div class="foot"><span class="left"><span class="dot"></span>'
    '<span class="mono">github.com/MAhsaanUllah/ledgergate-ai</span></span>'
    '<span class="mono">FastAPI \u00b7 Docling \u00b7 Pydantic AI</span></div>'
    "</div></body></html>"
)


async def render() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome")
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})
        for name, html in (("intro", INTRO_HTML), ("outro", OUTRO_HTML)):
            await page.set_content(html, wait_until="networkidle")
            await page.wait_for_timeout(600)
            await page.screenshot(path=str(RAW / f"{name}.png"))
            print("card", name)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(render())
