"""Run with python tests/browser.py -v (Playwright and Chrome/Chromium)."""
import re
import shutil
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
        cls.addClassCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.url = f"http://127.0.0.1:{server.server_port}/"
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
        cls.addClassCleanup(cls.browser.close)

    def open_app(self, width=1366, height=850):
        page = self.browser.new_page(viewport=dict(width=width, height=height),
                                     reduced_motion="reduce", locale="ja-JP")
        self.addCleanup(page.close)
        page.set_default_timeout(4000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        self.addCleanup(self.assertEqual, errors, [])
        page.goto(self.url)
        return page

    def test_exhibit_images(self):
        page = self.open_app()
        exhibits = page.evaluate("EXHIBITS.map(({id, event, image, thumbnail}) => "
                                 "({id, linked: EVENTS.some(e => e.id === event), image, thumbnail}))")
        self.assertEqual(len({a["id"] for a in exhibits}), len(exhibits))
        for item in exhibits:
            self.assertTrue(item["linked"], item)
            self.assertTrue(item["image"] and item["thumbnail"], item)
        paths = set(re.findall(r'\./assets/[\w./-]+\.(?:webp|png|jpe?g|svg)',
                               (ROOT / "index.html").read_text(encoding="utf8")))
        for item in exhibits:
            paths.update((item["image"], item["thumbnail"]))
        for i in range(1, 19):
            for suffix in ("", "-thumb"):
                self.assertIn(f"./assets/exhibits/s15-ex-{i:02}{suffix}.webp", paths)
        for path in sorted(paths):
            with self.subTest(path=path):
                page.evaluate("async src => {const img = new Image(); img.src = src; await img.decode()}", path)

    def test_print_cards(self):
        page = self.open_app()
        page.locator(".ts-header button").click()
        page.locator('[data-action="cards"][data-value="print"]').click()
        page.emulate_media(media="print")
        expect(page.locator(".tc-paper:visible")).to_have_count(3)
        expect(page.locator(".tc-cut:visible")).to_have_count(15)
        expect(page.locator(".tc-controls")).to_be_hidden()
        # Earth and multicellular life currently use symbols, pending new artwork.
        expect(page.locator(".tc-cut:has(img, .tc-symbol)")).to_have_count(15)
        self.assertGreaterEqual(page.locator(".tc-cut img").count(), 13)
        page.locator(".tc-cut img").evaluate_all("imgs => Promise.all(imgs.map(i => i.decode()))")

    def check_layout(self, page, *selectors):
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), page.viewport_size["width"] + 1)
        for selector in selectors:
            item = page.locator(selector)
            expect(item).to_be_visible()
            expect(item).to_be_in_viewport(ratio=0.99)

    def journey(self, width, height):
        page = self.open_app(width, height)
        digits = page.locator(".ts-digits")
        expect(digits).to_have_text("0:00")
        self.check_layout(page, ".ts-clock", ".ts-rail", ".ts-next", ".ts-more")
        page.mouse.wheel(0, height)
        expect(page.locator(".ts-count")).to_have_text("02 / 06")
        for scene in range(3, 6):
            page.locator(".ts-next").click()
            expect(page.locator(".ts-count")).to_have_text(f"0{scene} / 06")
        for time in ("23:39:20", "23:59:54"):
            page.locator(".ts-next").click()
            expect(digits).to_have_text(time)
            self.check_layout(page, ".ts-discovery", ".ts-next", ".ts-clock")
        page.locator(".ts-next").click()
        page.locator("#ts-understood").click()
        self.check_layout(page, ".ts-finish", '[data-action="stage-replay"]', ".ts-more")
        page.locator('[data-action="stage-replay"]').click()
        expect(page.locator(".ts-date")).to_have_text("1月1日")
        for _ in range(5):
            page.locator(".ts-rail").press("ArrowDown")
        expect(page.locator(".ts-date")).to_have_text("12月26日")
        expect(digits).to_have_text("18:18:46")
        self.check_layout(page, ".ts-discovery", ".ts-clock", ".ts-more")
        page.locator(".ts-more").click()
        expect(page.locator(".museum-tile").first).to_be_visible()
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width + 1)


    def test_scene4_kpg_round_trip_and_same_width_resize(self):
        page = self.open_app(844, 390)
        for count in range(2, 6):
            page.locator(".ts-next").click()
            expect(page.locator(".ts-count")).to_have_text(f"0{count} / 06")
        expect(page.locator(".ts-scene h2")).to_have_text("恐竜の時代")
        expect(page.locator(".ts-art img:visible")).to_have_attribute("src", re.compile("s15-ex-13"))

        page.locator(".ts-next").click()
        expect(page.locator(".ts-discovery strong")).to_have_text("午後11時39分ごろ")
        expect(page.locator(".ts-art img:visible")).to_have_attribute("src", re.compile("s15-ex-14"))

        page.locator(".ts-rail").press("ArrowUp")
        expect(page.locator(".ts-art img:visible")).to_have_attribute("src", re.compile("s15-ex-13"))
        page.locator(".ts-rail").press("ArrowDown")
        expect(page.locator(".ts-art img:visible")).to_have_attribute("src", re.compile("s15-ex-14"))

        for height in (650, 390):
            page.set_viewport_size({"width": 844, "height": height})
            self.check_layout(page, ".ts-clock", ".ts-rail", ".ts-next", ".ts-more")
            expect(page.locator(".ts-discovery strong")).to_have_text("午後11時39分ごろ")

    def test_yard_scale_and_single_page_print(self):
        page = self.open_app()
        page.locator(".ts-header button").click()
        page.locator("header [data-action=guide]").click()
        yard = page.locator("#yard-work")
        expect(yard).to_contain_text("地球の誕生")
        expect(yard).to_contain_text("現在")
        expect(yard.locator("p.yard-screen")).to_contain_text("人は約6.5mm手前")

        page.evaluate("document.body.classList.add('yard-printing')")
        page.emulate_media(media="print")
        expect(yard).to_be_visible()
        expect(page.locator("header")).to_be_hidden()
        expect(yard.locator(".yard-screen").first).to_be_hidden()
        hidden = page.locator("#main > :not(#yard-work)").evaluate_all(
            "els => els.every(el => getComputedStyle(el).display === 'none')")
        self.assertTrue(hidden)
        pdf = page.pdf(format="A4", print_background=True)
        self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", pdf)), 1)


for w, h in [(390, 844), (844, 390), (1366, 850), (1920, 1080)]:
    setattr(BrowserTests, f"test_journey_{w}x{h}",
            lambda self, width=w, height=h: self.journey(width, height))

if __name__ == "__main__":
    unittest.main()
