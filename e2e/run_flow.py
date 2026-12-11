"""Browser end-to-end check against a running server (serves the built UI).

Covers: recruiter sign-in (when RECRUITER_TOKEN is set), creating a candidate, a candidate that only sees
their own interview, a typed answer, a REAL camera recording (Chrome fake device) converted by ffmpeg,
rubric edit changing the score, results page, and the media link needing the token.

Usage: python e2e/run_flow.py BASE_URL [screenshot_dir] [recruiter_token]
Set CHROME_PATH to use a system Chrome instead of Playwright's Chromium.
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "e2e/out")
TOKEN = sys.argv[3] if len(sys.argv) > 3 else ""
OUT.mkdir(parents=True, exist_ok=True)
TYPED = [
    "I have four years of experience building Python APIs with FastAPI and shipped several projects to production.",
    "I mostly use Python, Docker and PostgreSQL, and I write tests with pytest.",
]
problems = []


def check(cond, msg):
    if not cond:
        problems.append(msg)


with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROME_PATH") or None,
        args=["--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"],
    )
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, permissions=["camera", "microphone"])
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: problems.append(f"page error: {e}"))
    pg.on("response", lambda r: problems.append(f"{r.status} {r.url}") if r.status >= 400 and r.status != 401 else None)

    pg.goto(BASE, wait_until="networkidle")
    if TOKEN:
        pg.fill("input[aria-label='Access token']", "wrong")
        pg.click("button:has-text('Continue')")
        pg.wait_for_selector("text=not accepted")
        pg.fill("input[aria-label='Access token']", TOKEN)
        pg.click("button:has-text('Continue')")
    pg.wait_for_selector("text=New interview")
    pg.screenshot(path=str(OUT / "1_dashboard_empty.png"))

    pg.fill("input[placeholder='Candidate Name']", "Alex Morgan")
    pg.fill("input[placeholder='Role']", "Backend Engineer")
    pg.select_option("select[aria-label='Number of questions']", "3")
    pg.click("button:has-text('Create interview')")
    pg.wait_for_selector("[data-testid=created-link]")
    link = pg.get_attribute("[data-testid=created-link] a", "href")
    # second candidate, so we can prove the first one's link does not expose them
    pg.fill("input[placeholder='Candidate Name']", "Bea Other")
    pg.fill("input[placeholder='Role']", "Designer")
    pg.click("button:has-text('Create interview')")
    pg.wait_for_selector("td:has-text('Bea Other')")
    pg.screenshot(path=str(OUT / "2_dashboard.png"))

    cand = ctx.new_page()
    cand.on("pageerror", lambda e: problems.append(f"candidate page error: {e}"))
    cand.on("response", lambda r: problems.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    cand.goto(link, wait_until="networkidle")
    cand.wait_for_selector("text=Question 1 of 3")
    check("Bea" not in cand.content(), "candidate page leaked another candidate")
    cand.screenshot(path=str(OUT / "3_interview.png"))

    for i, text in enumerate(TYPED):
        cand.fill("textarea", text)
        cand.click("button:has-text('Submit typed answer')")
        cand.wait_for_selector("text=Saved answer:")
        if i == 0:
            cand.screenshot(path=str(OUT / "4_typed_saved.png"))
        cand.click("button:has-text('Next Question')")

    # question 3: real recording with the fake camera
    cand.wait_for_selector("text=Question 3 of 3")
    cand.wait_for_selector("button:has-text('Start Recording'):not([disabled])")
    # regression: the camera preview must still be live on later questions, not just the first
    try:
        cand.wait_for_function("(()=>{const v=document.querySelector('video');return !!v&&v.videoWidth>0})()", timeout=5000)
    except Exception:
        problems.append("camera preview is blank on question 3")
    cand.click("button:has-text('Start Recording')")
    cand.wait_for_selector("text=REC")
    cand.wait_for_timeout(2500)
    cand.screenshot(path=str(OUT / "5_recording.png"))
    cand.click("button:has-text('Stop Recording')")
    cand.wait_for_selector("text=Saved answer:", timeout=30000)
    saved = cand.locator("div:has-text('Saved answer:')").last.inner_text()
    print("recording result:", saved[:100])
    cand.click("button:has-text('End Interview')")
    cand.wait_for_selector("text=Thank you!")
    cand.screenshot(path=str(OUT / "6_done.png"))
    bad = ctx.new_page()  # an unknown link must show a friendly message (its 404 is expected)
    bad.goto(f"{BASE}/candidate/not-a-token", wait_until="networkidle")
    check(bad.locator("text=not valid").count() == 1, "bad link not handled")
    bad.close()

    pg.goto(BASE + "/results", wait_until="networkidle")
    pg.wait_for_selector("text=Rubric coverage")
    row = pg.locator("section[aria-label='Alex Morgan']")
    before = row.locator("[data-testid=score]").inner_text()
    check(row.locator("text=Typed").count() == 2 and row.locator("text=Video").count() == 1, "expected 2 typed + 1 video answer")
    watch = row.locator("a:has-text('Watch')")
    check(watch.count() == 1, "video watch link missing")
    media = watch.get_attribute("href")
    status = ctx.request.get(BASE + media.split("?")[0]).status
    check(status == (401 if TOKEN else 200), f"media access without token returned {status}")
    pg.screenshot(path=str(OUT / "7_results.png"), full_page=True)

    pg.goto(BASE + "/rubrics", wait_until="networkidle")
    pg.select_option("select[aria-label='Candidate']", label="Alex Morgan (Backend Engineer)")
    pg.wait_for_selector("input[placeholder='Criterion']")
    pg.click("button:has-text('Add criterion')")
    pg.locator("input[placeholder='Criterion']").last.fill("Testing")
    pg.locator("input[placeholder='python, fastapi']").last.fill("pytest, tests, coverage")
    pg.click("button:has-text('Save rubric')")
    pg.wait_for_selector("text=Rubric saved")
    pg.screenshot(path=str(OUT / "8_rubrics.png"))
    pg.goto(BASE + "/results", wait_until="networkidle")
    pg.wait_for_selector("text=Testing")
    after = pg.locator("section[aria-label='Alex Morgan'] [data-testid=score]").inner_text()
    print("score before/after custom rubric:", before, after)
    check(before != after, "rubric change did not change the score")

    pg.click("button[aria-label='Toggle dark mode']")
    pg.screenshot(path=str(OUT / "9_results_dark.png"), full_page=True)
    mobile = b.new_context(viewport={"width": 390, "height": 800}, permissions=["camera", "microphone"])
    m = mobile.new_page()
    m.goto(link, wait_until="networkidle")
    m.wait_for_selector("text=Question 1 of 3")
    m.screenshot(path=str(OUT / "10_mobile_interview.png"))
    if TOKEN:
        anon = b.new_context().new_page()
        anon.goto(BASE + "/results", wait_until="networkidle")
        check(anon.locator("text=Recruiter sign in").count() == 1, "results visible without sign-in")
    b.close()

print("problems:", problems)
sys.exit(1 if problems else 0)
