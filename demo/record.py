"""Screen-records a walkthrough of the deployed PROJECTDEVOPS stack with a real Chromium browser."""
import asyncio, base64, json, pathlib, sys
from playwright.async_api import async_playwright

EC2 = "http://ec2-15-135-70-78.ap-southeast-2.compute.amazonaws.com"
PAGES = "https://ahmadzeeshan90.github.io/PROJECTDEVOPS/"
REPO = "https://github.com/ahmadzeeshan90/PROJECTDEVOPS"
HERE = pathlib.Path(__file__).parent
W, H = 1280, 720

CAPTION_JS = """(t) => {
  let el = document.getElementById('__cap');
  if (!el) {
    el = document.createElement('div'); el.id = '__cap';
    el.style.cssText = 'position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:2147483647;' +
      'max-width:1100px;padding:12px 22px;border-radius:12px;background:rgba(15,23,42,.88);color:#fff;' +
      'font:600 19px/1.35 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.25);text-align:center';
    document.documentElement.appendChild(el);
  }
  el.textContent = t;
}"""

CARD = """<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
background:linear-gradient(135deg,#0f172a,#1e3a8a);color:#fff;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif">
<div style="text-align:center;max-width:1000px;padding:0 40px">{body}</div></body></html>"""


async def caption(page, text):
    try:
        await page.evaluate(CAPTION_JS, text)
    except Exception as e:
        print("caption failed:", e, file=sys.stderr)


async def smooth_scroll(page, total, seconds):
    steps = max(1, int(seconds * 25))
    for _ in range(steps):
        await page.mouse.wheel(0, total / steps)
        await page.wait_for_timeout(40)


async def goto(page, url, text, wait=1500):
    await page.goto(url, wait_until="networkidle", timeout=60000)
    await page.wait_for_timeout(wait)
    await caption(page, text)


async def pretty_json(page, url, text, seconds):
    await page.goto(url, wait_until="networkidle")
    raw = await page.evaluate("document.body.innerText")
    data = json.dumps(json.loads(raw), indent=2)
    await page.set_content(f"""<html><body style="margin:0;background:#0b1020;color:#e2e8f0">
      <div style="padding:14px 22px;background:#111833;color:#93c5fd;font:600 15px ui-monospace,Menlo,monospace">GET {url}</div>
      <pre style="margin:0;padding:18px 22px 90px;font:15px/1.45 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap">{data.replace('<','&lt;')}</pre></body></html>""")
    await caption(page, text)
    await page.wait_for_timeout(int(seconds * 1000 * 0.4))
    await smooth_scroll(page, 600, seconds * 0.6)


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(HERE / "out"),
                                        record_video_size={"width": W, "height": H}, locale="en-US")
        page = await ctx.new_page()

        # 1. Title (6 s)
        await page.set_content(CARD.format(body="""
          <div style="font-size:18px;letter-spacing:.12em;color:#93c5fd;font-weight:600">DEVOPS PROJECT DEMO</div>
          <h1 style="font-size:46px;line-height:1.15;margin:18px 0">Malware Detection Using Deep Learning<br>and Correlation-Based Feature Selection</h1>
          <div style="font-size:22px;color:#cbd5e1">Angular &rarr; PHP 8.3 Gateway &rarr; Python / PyTorch &rarr; MySQL &nbsp;|&nbsp; Docker &middot; GitHub Actions &middot; Ansible &middot; AWS EC2</div>
          <div style="font-size:22px;margin-top:34px">Muhammad Ahmad Zeeshan &nbsp;&middot;&nbsp; Roll No. 221799</div>"""))
        await page.wait_for_timeout(6000)

        # 2. GitHub repository (16 s)
        await goto(page, REPO, "GitHub repository: Angular frontend, Python backend, PHP gateway, Dockerfiles, CI/CD and Ansible")
        await page.wait_for_timeout(3000)
        await smooth_scroll(page, 1800, 11)
        await page.wait_for_timeout(1500)

        # 3. GitHub Actions (11 s)
        await goto(page, REPO + "/actions/workflows/ci.yml", "GitHub Actions CI: Angular build, backend and PHP gateway tests, Docker images pushed to GHCR")
        await page.wait_for_timeout(5000)
        await smooth_scroll(page, 500, 4)

        # 4. GitHub Pages (13 s)
        await goto(page, PAGES, "GitHub Pages: static build of the Angular frontend", 3500)
        await page.wait_for_timeout(1000)
        await caption(page, "GitHub Pages: static build of the Angular frontend")
        await page.wait_for_timeout(3000)
        await smooth_scroll(page, 900, 8)
        await page.wait_for_timeout(1000)

        # 5. AWS EC2 live stack (18 s)
        await goto(page, EC2 + "/", "Live on AWS EC2 (Sydney, t3.small, Ubuntu 24.04): Angular served by nginx in Docker", 2500)
        await page.wait_for_timeout(4000)
        await smooth_scroll(page, 1100, 9)
        await page.wait_for_timeout(1500)

        # 6. Research pages (24 s)
        for path, label, text in (("#/dataset", "Dataset", "Dataset page: 100,000 records, 33 behavioural features, balanced classes"),
                                  ("#/results", "Results", "Results page: accuracy of the five feature configurations (33 to 14 features)"),
                                  ("#/features", "Features", "Feature selection page: correlation-based removal of feature groups (33 to 14 features)")):
            await page.get_by_role("link", name=label, exact=True).first.click()
            await page.wait_for_timeout(1500)
            await caption(page, text)
            await page.wait_for_timeout(2000)
            await smooth_scroll(page, 700, 4)

        # 7. Live predictions through the PHP gateway (36 s)
        await page.get_by_role("link", name="Predict", exact=True).first.click()
        await page.wait_for_timeout(2500)
        await caption(page, "Live prediction: Angular sends the features to the PHP gateway, which calls the PyTorch model")
        await page.wait_for_timeout(3000)
        await page.get_by_role("button", name="Reset to Defaults").click()
        for name, value in (("prio", "3069"), ("static_prio", "3069"), ("map_count", "40"), ("total_vm", "9650"), ("nvcsw", "320")):
            box = page.get_by_role("spinbutton", name=name, exact=True)
            await box.scroll_into_view_if_needed()
            await box.click()
            await box.fill("")
            await box.type(value, delay=110)
        await page.wait_for_timeout(800)
        await page.get_by_role("button", name="Run Prediction").click()
        await page.wait_for_timeout(2500)
        await page.get_by_text("Prediction Result").first.evaluate("e => e.closest('section,div').scrollIntoView({block: 'start', behavior: 'smooth'})"); await page.wait_for_timeout(800); await page.mouse.wheel(0, -90)
        await caption(page, "33-feature model result with class probabilities (served by the Python backend)")
        await page.wait_for_timeout(5000)

        await page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        await page.wait_for_timeout(900)
        await caption(page, "Switching to the 14-feature model and running another prediction")
        await page.get_by_role("button", name="14 features").first.click()
        await page.wait_for_timeout(1000)
        await page.get_by_role("button", name="Reset to Defaults").click()
        await page.get_by_role("button", name="Run Prediction").click()
        await page.wait_for_timeout(2500)
        await page.get_by_text("Prediction Result").first.evaluate("e => e.closest('section,div').scrollIntoView({block: 'start', behavior: 'smooth'})"); await page.wait_for_timeout(800); await page.mouse.wheel(0, -90)
        await caption(page, "14-feature model: a separately trained network")
        await page.wait_for_timeout(4000)
        await page.get_by_text("Prediction History").first.evaluate("e => e.closest('section,div').scrollIntoView({block: 'start', behavior: 'smooth'})"); await page.wait_for_timeout(800); await page.mouse.wheel(0, -90)
        await caption(page, "Prediction history: every prediction is saved in MySQL by the PHP gateway")
        await page.wait_for_timeout(6000)

        # 8. PHP gateway APIs (24 s)
        await pretty_json(page, EC2 + "/api/gateway/health",
                          "PHP 8.3 gateway health: MySQL reachable and all 5 PyTorch models loaded (JSON, formatted)", 12)
        await pretty_json(page, EC2 + "/api/predictions/stats",
                          "PHP API reading the MySQL predictions table: totals by result and by model", 10)

        # 9. phpMyAdmin on the server (20 s)
        stills = [("p1.jpg", "phpMyAdmin on the EC2 server: MySQL 8.4, Apache, PHP 8.3 (reachable only from the server)"),
                  ("p2.jpg", "phpMyAdmin: projectdevops database with the predictions table"),
                  ("p3.jpg", "phpMyAdmin: rows written by the PHP gateway for each prediction"),
                  ("p4.jpg", "phpMyAdmin: predictions table structure and indexes")]
        for name, text in stills:
            b64 = base64.b64encode((HERE / "stills" / name).read_bytes()).decode()
            await page.set_content(f'<html><body style="margin:0;background:#fff"><img src="data:image/jpeg;base64,{b64}" '
                                   f'style="width:{W}px;height:{H}px;object-fit:contain;display:block"></body></html>')
            await caption(page, text)
            await page.wait_for_timeout(5000)

        # 10. Closing (7 s)
        await page.set_content(CARD.format(body=f"""
          <h1 style="font-size:40px;margin:0 0 26px">Thank you</h1>
          <div style="font-size:21px;line-height:1.9;color:#cbd5e1;text-align:left;display:inline-block">
          GitHub repository: <span style="color:#fff">{REPO}</span><br>
          GitHub Pages: <span style="color:#fff">{PAGES}</span><br>
          AWS EC2: <span style="color:#fff">{EC2}/</span></div>
          <div style="font-size:21px;margin-top:30px">Muhammad Ahmad Zeeshan &nbsp;&middot;&nbsp; Roll No. 221799</div>"""))
        await page.wait_for_timeout(7000)

        await ctx.close()
        await browser.close()
    vids = sorted((HERE / "out").glob("*.webm"))
    print("recorded:", [str(v) for v in vids])

asyncio.run(main())
