import asyncio, sys
from playwright.async_api import async_playwright

BASE = "http://localhost:8923"
PAGES = ["/", "/styles/", "/techniques/", "/progression/", "/gallery/", "/glossary/", "/about/", "/404.html"]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        results = []
        for path in PAGES:
            for viewport, name in [({"width":1280,"height":900}, "desktop"), ({"width":390,"height":844}, "mobile")]:
                page = await browser.new_page(viewport=viewport)
                console_errors = []
                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda exc: console_errors.append(f"pageerror: {exc}"))
                url = BASE + path
                try:
                    resp = await page.goto(url, wait_until="networkidle", timeout=15000)
                    status = resp.status if resp else None
                except Exception as e:
                    status = f"FAILED: {e}"
                # check horizontal overflow
                overflow = await page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
                scroll_w = await page.evaluate("document.documentElement.scrollWidth")
                client_w = await page.evaluate("document.documentElement.clientWidth")
                nav_result = None
                if name == "mobile":
                    toggle = await page.query_selector(".nav-toggle")
                    if toggle:
                        is_visible = await toggle.is_visible()
                        if is_visible:
                            await toggle.click()
                            await page.wait_for_timeout(200)
                            nav = await page.query_selector("#site-nav")
                            opened = await nav.evaluate("el => el.classList.contains('open')") if nav else None
                            nav_result = f"toggle_visible=True opened={opened}"
                        else:
                            nav_result = "toggle_not_visible"
                    else:
                        nav_result = "NO_TOGGLE_FOUND"
                results.append({
                    "path": path, "viewport": name, "status": status,
                    "overflow": overflow, "scroll_w": scroll_w, "client_w": client_w,
                    "console_errors": console_errors, "nav": nav_result
                })
                await page.close()
        await browser.close()
        for r in results:
            flag = ""
            if r["overflow"]:
                flag += " [OVERFLOW]"
            if r["console_errors"]:
                flag += f" [CONSOLE:{len(r['console_errors'])}]"
            if r["status"] != 200:
                flag += f" [STATUS:{r['status']}]"
            print(f"{r['path']:20s} {r['viewport']:8s} status={r['status']} scrollw={r['scroll_w']} clientw={r['client_w']} nav={r['nav']}{flag}")
            for ce in r["console_errors"]:
                print(f"    console: {ce}")

asyncio.run(main())
