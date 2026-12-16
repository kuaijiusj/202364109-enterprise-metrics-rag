from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent
VIDEO_DIR = OUT / "原始录屏"
VIDEO_DIR.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
    context = browser.new_context(record_video_dir=str(VIDEO_DIR), viewport={"width":1280,"height":800}, device_scale_factor=1)
    page = context.new_page()
    page.goto("http://127.0.0.1:8000", wait_until="networkidle")
    page.wait_for_timeout(15000)

    def ask(q, hold=20000):
        page.locator("#q").fill(q)
        page.locator("#ask").click()
        page.wait_for_timeout(hold)

    ask("FIN-004 毛利率怎么算？", 25000)
    ask("客单价有哪些口径？", 25000)
    ask("活跃客户和活跃会员有什么区别？", 25000)
    ask("履约时效还能作为现行考核指标吗？", 25000)
    ask("什么是存货跌价准备？", 25000)
    page.goto("http://127.0.0.1:8000/demo/results", wait_until="networkidle")
    page.wait_for_timeout(46000)
    context.close()
    browser.close()

print(VIDEO_DIR)
