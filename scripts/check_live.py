"""Post-deploy check: open the live PWA at phone size, type an address, tap a dot, test an
outside-pilot address. Writes screenshots + docs/screens/check.json."""
import asyncio, json, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://waverlylangston.github.io/Music-Map/"
OUT = "docs/screens"


async def run():
    res = {"url": URL}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                                  has_touch=True, geolocation={"latitude": 40.7246, "longitude": -73.9842},
                                  permissions=["geolocation"])
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        await page.goto(URL, wait_until="networkidle")
        await page.wait_for_timeout(2500)
        await page.screenshot(path=f"{OUT}/01_open.png")
        # type an address -> autocomplete -> choose first suggestion
        await page.fill("#q", "85 Avenue A")
        await page.wait_for_selector("#suggest li", timeout=10000)
        res["suggestions"] = await page.eval_on_selector_all("#suggest li", "els => els.map(e => e.textContent)")
        await page.click("#suggest li >> nth=0")
        await page.wait_for_timeout(3500)
        res["status_in_pilot"] = await page.inner_text("#status")
        await page.screenshot(path=f"{OUT}/02_results.png")
        dot = await page.evaluate("""() => { const m = window.__mm; const fs = m.queryRenderedFeatures({layers:['venue-dot']});
            if (!fs.length) return null; const p = m.project(fs[0].geometry.coordinates); return {x:p.x, y:p.y, n:fs.length}; }""")
        res["dots_rendered"] = dot and dot["n"]
        if dot:
            await page.touchscreen.tap(dot["x"], dot["y"])
            await page.wait_for_timeout(1200)
            res["sheet"] = (await page.inner_text("#sheet"))[:800]
            await page.screenshot(path=f"{OUT}/03_venue_sheet.png")
        # outside the pilot
        await page.fill("#q", "1 Times Square")
        await page.wait_for_selector("#suggest li", timeout=10000)
        await page.click("#suggest li >> nth=0")
        await page.wait_for_timeout(2500)
        res["status_outside"] = await page.inner_text("#status")
        await page.screenshot(path=f"{OUT}/04_outside.png")
        res["page_errors"] = errs
        res["manifest"] = await page.evaluate("fetch('manifest.webmanifest').then(r=>r.ok)")
        res["service_worker"] = await page.evaluate("navigator.serviceWorker.getRegistration().then(r=>!!r)")
        await b.close()
    json.dump(res, open(f"{OUT}/check.json", "w"), indent=1)
    print(json.dumps(res, indent=1))

asyncio.run(run())
