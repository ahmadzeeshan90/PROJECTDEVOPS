"""Screen-records the PROJECTDEVOPS walkthrough in Chromium, beat by beat, timed to the narration audio."""
import asyncio, base64, json, pathlib, sys, time, traceback
from playwright.async_api import async_playwright

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from narration import SCENES, REPO, PAGES, EC2

HERE = pathlib.Path(__file__).parent
STILLS = HERE.parent / "demo" / "stills"
W, H = 1280, 720
meta = json.load(open(HERE / "audio" / "durations.json"))
DURS, GAP = meta["durations"], meta["gap"]

OVERLAY_JS = """([step, cap]) => {
  const mk = (id, css) => { let e = document.getElementById(id);
    if (!e) { e = document.createElement('div'); e.id = id; e.style.cssText = css; document.documentElement.appendChild(e); } return e; };
  const s = mk('__step', 'position:fixed;left:18px;top:14px;z-index:2147483647;padding:7px 14px;border-radius:9px;' +
    'background:#1d4ed8;color:#fff;font:700 15px/1.2 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:0 6px 18px rgba(0,0,0,.25)');
  const c = mk('__cap', 'position:fixed;left:50%;bottom:20px;transform:translateX(-50%);z-index:2147483647;max-width:1120px;' +
    'padding:11px 22px;border-radius:12px;background:rgba(15,23,42,.9);color:#fff;text-align:center;' +
    'font:600 18px/1.35 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.25)');
  s.textContent = step; s.style.display = step ? 'block' : 'none';
  c.textContent = cap; c.style.display = cap ? 'block' : 'none';
}"""

CURSOR_JS = """(() => { const add = () => { if (document.getElementById('__cur')) return;
  const c = document.createElement('div'); c.id = '__cur';
  c.style.cssText = 'position:fixed;left:-40px;top:-40px;z-index:2147483647;pointer-events:none;width:22px;height:22px';
  c.innerHTML = '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M2 2 L2 18 L6.5 13.8 L9.6 20.5 L12.4 19.2 L9.4 12.6 L15.6 12.6 Z" fill="#111" stroke="#fff" stroke-width="1.4"/></svg>';
  document.documentElement.appendChild(c);
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true); };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', add); else add(); })();"""

FONT = "font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"
CARD = ("<html><body style=\"margin:0;height:100vh;display:flex;align-items:center;justify-content:center;"
        "background:linear-gradient(135deg,#0f172a,#1e3a8a);color:#fff;" + FONT + "\">"
        "<div style=\"text-align:center;max-width:1100px;padding:0 40px\">{body}</div></body></html>")

TITLE = CARD.format(body="""
  <div style="font-size:18px;letter-spacing:.14em;color:#93c5fd;font-weight:700">DEVOPS PROJECT WALKTHROUGH</div>
  <h1 style="font-size:46px;line-height:1.15;margin:18px 0">Malware Detection Using Deep Learning<br>and Correlation-Based Feature Selection</h1>
  <div style="font-size:21px;color:#cbd5e1">Angular &rarr; PHP 8.3 Gateway &rarr; Python / PyTorch &rarr; MySQL<br>Docker &middot; GitHub Actions &middot; GHCR &middot; Ansible &middot; AWS EC2</div>
  <div style="font-size:22px;margin-top:36px">Muhammad Ahmad Zeeshan &nbsp;&middot;&nbsp; Roll No. 221799</div>""")

END = CARD.format(body=f"""
  <h1 style="font-size:40px;margin:0 0 24px">Summary</h1>
  <div style="font-size:21px;line-height:1.8;color:#e2e8f0;text-align:left;display:inline-block">
  &#10003; Five Docker containers on one bridge network<br>
  &#10003; CI/CD: tests, image publishing to GHCR, GitHub Pages<br>
  &#10003; Ansible configuration, verified idempotent<br>
  &#10003; AWS EC2 with automatic image updates every 5 minutes<br>
  &#10003; Every prediction stored in MySQL through the PHP gateway</div>
  <div style="font-size:17px;line-height:1.8;color:#93c5fd;margin-top:26px">
  {REPO}<br>{PAGES}<br>{EC2}/</div>
  <div style="font-size:21px;margin-top:22px">Muhammad Ahmad Zeeshan &nbsp;&middot;&nbsp; Roll No. 221799 &nbsp;&middot;&nbsp; Thank you</div>""")


def box(i, title, sub, color):
    return (f'<div class="b" id="{i}" style="border-color:{color}"><div class="t">{title}</div><div class="s">{sub}</div></div>')


ARCH = ("<html><head><style>body{margin:0;height:100vh;background:#0f172a;color:#fff;" + FONT + ";display:flex;"
        "flex-direction:column;align-items:center;justify-content:center;gap:26px}"
        "h2{margin:0 0 6px;font-size:28px}.row{display:flex;align-items:center;gap:14px}"
        ".b{border:3px solid;border-radius:14px;padding:14px 16px;width:170px;background:#111c3a;text-align:center;"
        "transition:all .45s ease}.t{font-weight:800;font-size:18px}.s{font-size:13.5px;color:#cbd5e1;margin-top:6px;line-height:1.35}"
        ".a{font-size:28px;color:#64748b}.dim .b{opacity:.28;transform:scale(.97)}.dim .b.on{opacity:1;transform:scale(1.05);"
        "box-shadow:0 0 0 4px rgba(96,165,250,.35),0 10px 30px rgba(0,0,0,.4)}"
        ".lbl{font-size:13px;letter-spacing:.12em;color:#93c5fd;font-weight:700;margin-bottom:-12px}</style></head><body>"
        "<h2>System architecture</h2><div class='lbl'>RUNTIME (AWS EC2, Docker Compose, app-network)</div><div class='row'>"
        + box("user", "Browser", "user on the internet<br>port 80 only", "#94a3b8") + "<div class='a'>&rarr;</div>"
        + box("fe", "Frontend", "Angular 19 served<br>by nginx", "#f472b6") + "<div class='a'>&rarr;</div>"
        + box("gw", "PHP 8.3 Gateway", "/api validation,<br>cache, routing", "#a78bfa") + "<div class='a'>&rarr;</div>"
        + box("be", "Model service", "Flask + PyTorch<br>5 trained models", "#34d399")
        + "</div><div class='row' style='margin-left:370px'><div class='a' style='transform:rotate(90deg)'>&rarr;</div></div>"
        "<div class='row' style='margin-top:-20px;margin-left:370px'>"
        + box("db", "MySQL 8.4", "predictions<br>table", "#fbbf24") + "<div class='a'>&larr;</div>"
        + box("pma", "phpMyAdmin", "localhost only,<br>never public", "#fb923c")
        + "</div><div class='lbl'>DELIVERY</div><div class='row'>"
        + box("gh", "GitHub", "source code", "#e2e8f0") + "<div class='a'>&rarr;</div>"
        + box("ci", "GitHub Actions", "tests + image<br>builds", "#60a5fa") + "<div class='a'>&rarr;</div>"
        + box("ghcr", "GHCR", "Docker images", "#22d3ee") + "<div class='a'>&rarr;</div>"
        + box("ec2", "AWS EC2", "systemd timer pulls<br>every 5 minutes", "#f59e0b")
        + box("pages", "GitHub Pages", "static frontend", "#c084fc")
        + "</div></body></html>")

CARDS = {"title": TITLE, "arch": ARCH, "end": END}


async def smooth_scroll(page, total, seconds):
    await page.mouse.move(W / 2, H / 2 + 40)
    steps = max(1, int(seconds * 20))
    for _ in range(steps):
        await page.mouse.wheel(0, total / steps)
        await page.wait_for_timeout(50)


async def goto(page, url):
    try:
        await page.goto(url, wait_until="load", timeout=45000)
    except Exception as e:
        print("goto slow:", url, e, file=sys.stderr)
    try:
        await page.wait_for_load_state("networkidle", timeout=6000)
    except Exception:
        pass
    await page.wait_for_timeout(700)


async def pretty_json(page, url):
    await page.goto(url, wait_until="load", timeout=45000)
    raw = await page.evaluate("document.body.innerText")
    data = json.dumps(json.loads(raw), indent=2).replace("<", "&lt;")
    await page.set_content(f"""<html><body style="margin:0;background:#0b1020;color:#e2e8f0">
      <div style="padding:64px 22px 12px;background:#111833;color:#93c5fd;font:600 15px ui-monospace,Menlo,monospace">GET {url}</div>
      <pre style="margin:0;padding:18px 22px 90px;font:15px/1.45 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap">{data}</pre></body></html>""")


async def click_link(page, name):
    loc = page.get_by_role("link", name=name, exact=True).first
    await loc.hover()
    await page.wait_for_timeout(300)
    await loc.click()
    await page.wait_for_timeout(1500)


async def click_button(page, name):
    loc = page.get_by_role("button", name=name, exact=True).first
    await loc.scroll_into_view_if_needed()
    await loc.hover()
    await page.wait_for_timeout(250)
    await loc.click()


async def predict_fill(page):
    await click_button(page, "Reset to Defaults")
    for name, value in (("prio", "3069"), ("static_prio", "3069"), ("map_count", "40"), ("total_vm", "9650"), ("nvcsw", "320")):
        b = page.get_by_role("spinbutton", name=name, exact=True)
        await b.scroll_into_view_if_needed()
        await b.click()
        await b.fill("")
        await b.type(value, delay=120)
        await page.wait_for_timeout(250)


async def predict_run(page):
    await click_button(page, "Run Prediction")
    await page.wait_for_timeout(2200)
    await page.get_by_text("Prediction Result").first.scroll_into_view_if_needed()


async def predict_14(page):
    loc = page.get_by_role("button", name="14 features").first
    await loc.scroll_into_view_if_needed(timeout=8000)
    await loc.hover()
    await page.wait_for_timeout(250)
    await loc.click(timeout=8000)
    await page.wait_for_timeout(900)
    await click_button(page, "Reset to Defaults")
    await page.wait_for_timeout(500)
    await predict_run(page)


async def main():
    timeline = []
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(HERE / "out"),
                                        record_video_size={"width": W, "height": H}, locale="en-US")
        await ctx.add_init_script(CURSOR_JS)
        page = await ctx.new_page()
        t0 = time.monotonic()
        await page.set_content(TITLE)
        await page.wait_for_timeout(1200)       # a moment of silence on the title before the voice starts

        k = 0
        sub = 0
        card_mode = True
        for scene in SCENES:
            step = scene["step"]
            for beat in scene["beats"]:
                start = time.monotonic() - t0
                timeline.append({"k": k, "start": round(start, 3), "step": step})
                dur = DURS[k]
                deadline = start + dur + GAP
                motion = []
                try:
                    for act in beat["do"]:
                        kind = act[0]
                        if kind == "card":
                            await page.set_content(CARDS[act[1]])
                            await page.evaluate(CURSOR_JS)
                            card_mode = True
                        elif kind == "arch":
                            await page.evaluate("ids => { document.body.classList.add('dim');"
                                                "document.querySelectorAll('.b').forEach(b => b.classList.toggle('on', ids.includes(b.id))); }",
                                                act[1])
                            card_mode = True
                        else:
                            card_mode = False
                        if kind in ("card", "arch"):
                            pass
                        elif kind == "goto":
                            url = act[1]
                            if "#L" in url:       # force a real load when only the highlighted lines change
                                base, frag = url.split("#", 1)
                                url = f"{base}?s={sub}#{frag}"
                                sub += 1
                            await goto(page, url)
                        elif kind == "click":
                            await click_link(page, act[1])
                        elif kind == "json":
                            await pretty_json(page, act[1])
                        elif kind == "still":
                            b64 = base64.b64encode((STILLS / act[1]).read_bytes()).decode()
                            await page.set_content(f'<html><body style="margin:0;background:#fff"><img src="data:image/jpeg;base64,{b64}" '
                                                   f'style="width:{W}px;height:{H}px;object-fit:contain;display:block"></body></html>')
                        elif kind == "predict_fill":
                            await predict_fill(page)
                        elif kind == "predict_run":
                            await predict_run(page)
                        elif kind == "predict_14":
                            await predict_14(page)
                        elif kind == "history":
                            loc = page.get_by_text("Prediction History").first
                            await loc.scroll_into_view_if_needed(timeout=8000)
                            await page.mouse.move(W / 2, H / 2)
                            await page.mouse.wheel(0, 120)
                        elif kind == "scroll":
                            motion.append(act[1])
                except Exception:
                    print(f"beat {k} action failed:", file=sys.stderr)
                    traceback.print_exc()
                try:
                    if card_mode:
                        await page.evaluate(OVERLAY_JS, ["", ""])
                    else:
                        await page.evaluate(OVERLAY_JS, [step, beat["cap"]])
                except Exception as e:
                    print("overlay failed:", e, file=sys.stderr)
                for px in motion:
                    left = deadline - (time.monotonic() - t0)
                    try:
                        await smooth_scroll(page, px, max(1.0, left * 0.75))
                    except Exception as e:
                        print("scroll failed:", e, file=sys.stderr)
                left = deadline - (time.monotonic() - t0)
                if left > 0:
                    await page.wait_for_timeout(int(left * 1000))
                else:
                    print(f"beat {k} ran {-left:.1f}s past its narration", file=sys.stderr)
                k += 1

        await page.wait_for_timeout(1800)
        total = time.monotonic() - t0
        await ctx.close()
        await browser.close()
    json.dump({"beats": timeline, "total": total}, open(HERE / "timeline.json", "w"), indent=1)
    print("recorded seconds:", round(total, 1))


asyncio.run(main())
