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

    def check_art(self, page, path):
        img = page.locator(".ts-art img:visible")
        expect(img).to_have_attribute("src", "./assets/" + path)
        img.evaluate("img => img.decode()")
        credit = ("模式図（実際の形ではありません）"
                  if path == "exhibits/s15-ex-10.webp" else "AIによるイメージ")
        expect(page.locator(".ts-credit")).to_be_visible()
        expect(page.locator(".ts-credit")).to_have_text(credit)

    def check_continents(self, page):
        # getBoundingClientRect includes the clipped header and footer.
        # Measure the visible panels and only the ink area of the full-width heading.
        overlaps = page.locator(".ts-art img:visible").evaluate("""img => {
            const r = img.getBoundingClientRect();
            const top = r.top + r.height * .17, bottom = r.top + r.height * .76;
            const hits = [];
            const frame = img.closest('.ts-frame');
            for (const el of frame.querySelectorAll('.ts-clock, button, .ts-scene h2, .ts-rail, .ts-thumb')) {
                if (!el.getClientRects().length) continue;
                let rects = el.getClientRects();
                if (el.matches('h2')) {
                    const range = document.createRange();
                    range.selectNodeContents(el);
                    rects = range.getClientRects();
                }
                for (const box of rects) {
                    if (box.right > r.left && box.left < r.right && box.bottom > top && box.top < bottom)
                        hits.push(el.className || el.textContent);
                }
            }
            return hits;
        }""")
        self.assertEqual(overlaps, [], page.viewport_size)

    def test_continents_resize(self):
        page = self.open_app(390, 844)
        for _ in range(3):
            page.locator(".ts-next").click()
        expect(page.locator(".ts-count")).to_have_text("04 / 06")
        snapshot = """() => [scrollY, document.querySelector('.ts-rail').getAttribute('aria-valuenow'),
                            document.querySelector('.ts-digits').textContent]"""
        before = page.evaluate(snapshot)
        self.assertGreater(before[0], 0)
        for height in (760, 844):
            page.set_viewport_size(dict(width=390, height=height))
            page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done())))")
            self.assertEqual(page.evaluate(snapshot), before)

    def journey(self, width, height):
        page = self.open_app(width, height)
        digits = page.locator(".ts-digits")
        expect(digits).to_have_text("0:00")
        self.check_layout(page, ".ts-clock", ".ts-rail", ".ts-next", ".ts-more")
        self.check_art(page, "events/earth.webp")
        page.mouse.wheel(0, height)
        expect(page.locator(".ts-count")).to_have_text("02 / 06")
        self.check_art(page, "exhibits/s15-ex-04.webp")
        for scene in range(3, 6):
            page.locator(".ts-next").click()
            expect(page.locator(".ts-count")).to_have_text(f"0{scene} / 06")
            art = {3: "07", 4: "10", 5: "13"}[scene]
            self.check_art(page, f"exhibits/s15-ex-{art}.webp")
            if scene == 4:
                expect(page.locator(".ts-scene h2")).to_have_text("動く大陸")
                self.check_continents(page)
        for time in ("23:39:20", "23:59:54"):
            page.locator(".ts-next").click()
            expect(digits).to_have_text(time)
            art = "14" if time == "23:39:20" else "17"
            self.check_art(page, f"exhibits/s15-ex-{art}.webp")
            self.check_layout(page, ".ts-discovery", ".ts-next", ".ts-clock")
        page.locator(".ts-next").click()
        expect(page.get_by_role("dialog", name="時間の縮尺", exact=True)).to_be_visible()
        page.locator("#ts-understood").click()
        expect(page.locator(".ts-finish")).to_contain_text("人の場所は、ゴールからどれくらい手前？")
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

    def test_yard_round_trip(self):
        for width, height in [(390, 844), (844, 390)]:
            page = self.open_app(width, height)
            for mode in ("day", "year"):
                with self.subTest(width=width, mode=mode):
                    if mode == "year":
                        page.locator("[data-action=stage-replay]").click()
                        expect(page.locator(".ts-date")).to_have_text("1月1日")
                    for _ in range(7):
                        page.locator(".ts-next").click()
                    if mode == "day":
                        page.locator("#ts-understood").click()
                    expect(page.locator(".ts-actions button:visible")).to_have_count(4)
                    self.check_layout(page, ".ts-yard", ".ts-more")
                    page.locator(".ts-yard").click()
                    expect(page.locator("#yard-answer")).to_be_hidden()
                    page.get_by_role("button", name="答えを見る").click()
                    expect(page.locator("#yard-answer")).to_be_visible()
                    self.check_layout(page)
                    page.locator("#main [data-action=stage]").click()
                    expect(page.locator(".ts-digits")).to_have_text("24:00")
                    expect(page.locator(".ts-date")).to_have_text(
                        "現在" if mode == "day" else "12月31日 現在")
                    self.check_layout(page, ".ts-finish", ".ts-yard")

    def test_yard_distances(self):
        page = self.open_app(390, 844)
        page.locator(".ts-header button").click()
        page.locator("header [data-action=guide]").click()
        ages = dict(microbes=3500, oxygen=2400, cambrian=538.8,
                    dinosaurs=230, kpg=66, human=0.3)
        for base in (4600, 4540):
            if base == 4540:
                page.locator('[data-action=base][data-value="4540"]').click()
            expect(page.locator("#yard-answer")).to_be_hidden()
            expect(page.locator("#yard-table")).to_be_hidden()
            page.locator("[aria-controls=yard-table]").click()
            expect(page.locator("#yard-table")).to_be_visible()
            expect(page.locator("#yard-table tbody tr")).to_have_count(6)
            for flag, age in ages.items():
                values = [age / base * length for length in (100, 50)]
                expected = [f"{d*1000:.1f}mm" if flag == "human" else f"{d:.2f}m"
                            for d in values]
                expect(page.locator(f"[data-flag={flag}] td")).to_have_text(expected)
            self.check_layout(page)

    def test_yard_print_buttons(self):
        page = self.open_app(844, 390)
        page.locator(".ts-header button").click()
        page.locator("header [data-action=guide]").click()
        page.get_by_role("button", name="答えを見る").click()
        expect(page.locator("#yard-answer")).to_be_visible()
        self.check_layout(page)
        page.evaluate("window.print = () => { window.printMode = document.body.className }")
        for action, mode in [("yard-print", "yard-printing"),
                             ("yard-teacher-print", "yard-teacher-printing")]:
            page.locator(f"[data-action={action}]").click()
            self.assertIn(mode, page.evaluate("window.printMode.split(' ')"))
            self.assertFalse(page.evaluate("m => document.body.classList.contains(m)", mode))
            page.evaluate("m => document.body.classList.add(m)", mode)
            page.emulate_media(media="print")
            expect(page.locator("#yard-answer")).to_be_hidden()
            if action == "yard-print":
                expect(page.locator("#yard-work")).to_be_visible()
                expect(page.locator("#yard-teacher")).to_be_hidden()
            else:
                expect(page.locator("#yard-work")).to_be_hidden()
                expect(page.locator("#yard-table")).to_be_visible()
            pdf = page.pdf(format="A4", print_background=True)
            self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", pdf)), 1)
            page.emulate_media(media="screen")
            page.evaluate("m => document.body.classList.remove(m)", mode)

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
