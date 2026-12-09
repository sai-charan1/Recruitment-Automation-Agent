"""End-to-end browser check: create a candidate, answer by typing, edit rubric, view scored results.

Needs the API on :8000 and the Vite dev server on :5173, plus `pip install playwright`.
Usage: python e2e/run_flow.py [screenshot_dir]
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5173"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "e2e/out")
OUT.mkdir(parents=True, exist_ok=True)
ANSWERS = [
    "I have four years of experience building Python APIs with FastAPI and shipped several projects to production.",
    "I mostly use Python, Docker and PostgreSQL, and I write tests with pytest.",
    "Our service was slow, so I profiled it, found the root cause in a query, and fixed it with an index.",
]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

    pg.goto(BASE, wait_until="networkidle")
    pg.fill("input[placeholder='Candidate Name']", "Alex Morgan")
    pg.fill("input[placeholder='Role']", "Backend Engineer")
    pg.fill("input[placeholder='No. of Questions']", "3")
    pg.click("button:has-text('Create Candidate')")
    pg.wait_for_selector("[data-testid=created-link]")
    link = pg.get_attribute("[data-testid=created-link] a", "href")
    pg.screenshot(path=str(OUT / "dashboard.png"))

    pg.goto(link, wait_until="networkidle")
    for i, text in enumerate(ANSWERS):
        pg.wait_for_selector("textarea")
        pg.fill("textarea", text)
        pg.click("button:has-text('Submit typed answer')")
        pg.wait_for_selector("text=Saved answer:")
        if i == 0:
            pg.screenshot(path=str(OUT / "interview.png"))
        pg.click("button:has-text('Next Question'), button:has-text('End Interview')")
    pg.wait_for_selector("text=Thank you!")

    pg.goto(BASE + "/results", wait_until="networkidle")
    pg.wait_for_selector("text=Rubric coverage")
    score_before = pg.inner_text("div.text-3xl")
    pg.goto(BASE + "/rubrics", wait_until="networkidle")
    pg.select_option("select", index=1)
    pg.wait_for_selector("input[placeholder='Criterion']")
    pg.screenshot(path=str(OUT / "rubrics.png"))
    pg.click("button:has-text('+ Add criterion')")
    last = pg.locator("input[placeholder='Criterion']").last
    last.fill("Testing")
    pg.locator("input[placeholder='python, fastapi']").last.fill("pytest, tests, coverage")
    pg.click("button:has-text('Save rubric')")
    pg.wait_for_selector("text=Rubric saved")
    pg.goto(BASE + "/results", wait_until="networkidle")
    pg.wait_for_selector("text=Testing")
    score_after = pg.inner_text("div.text-3xl")
    pg.screenshot(path=str(OUT / "results.png"), full_page=True)
    print("score before/after custom rubric:", score_before, score_after)
    print("errors:", errors)
    b.close()
    sys.exit(1 if errors else 0)
