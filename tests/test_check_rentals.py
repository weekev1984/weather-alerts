import datetime as dt
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import check_rentals as cr  # noqa: E402

SEARCH_PAGES = {
    "zoopla": '<a href="/to-rent/details/71566047/?search_identifier=x">a</a>'
              '<a href="/to-rent/details/71566047/">again</a><a href="/to-rent/details/70884370">b</a>',
    "citylets": '<a href="/property-rent/inverkeithing-king-street-ky11-579249/">x</a>'
                '<a href="https://www.citylets.co.uk/property-rent/rosyth-admiralty-road-ky11-584934">y</a>',
    "openrent": '<a href="/property-to-rent/rosyth/1-bed-flat-kinnell-road/2528162">x</a>'
                '<script>var PROPERTYIDS = [2528162, 2600001];</script>',
    "rightmove": '{"propertyUrl":"\\/properties\\/89338560#\\/?channel=RES_LET"}',
}

LISTING_OK = """<html><head><meta property="og:title" content="1 bedroom flat to rent in Heriot Street, Inverkeithing, KY11">
</head><body><h1>Heriot Street</h1><p>£795 pcm</p><p>£183 pw</p><dt>Let available date:</dt><dd>06/07/2026</dd>
<p>Deposit £795</p></body></html>"""
LISTING_DEAR = LISTING_OK.replace("£795 pcm", "£1,420 pcm")
LISTING_WEEKLY = "<title>Room in Rosyth</title><body>£150 pw Available from 1 September 2027</body>"
LISTING_ELSEWHERE = "<title>2 bed flat to rent in Dunfermline</title><body>£700 pcm</body>"


class ParsingTests(unittest.TestCase):
    def test_links_are_deduplicated_and_absolute(self):
        links = cr.extract_listing_links(SEARCH_PAGES["zoopla"], "https://www.zoopla.co.uk/to-rent/property/rosyth/", "zoopla")
        self.assertEqual(links, ["https://www.zoopla.co.uk/to-rent/details/71566047",
                                 "https://www.zoopla.co.uk/to-rent/details/70884370"])

    def test_citylets_and_openrent_and_escaped_json(self):
        self.assertEqual(len(cr.extract_listing_links(SEARCH_PAGES["citylets"], "https://www.citylets.co.uk/x", "citylets")), 2)
        orl = cr.extract_listing_links(SEARCH_PAGES["openrent"], "https://www.openrent.co.uk/x", "openrent")
        self.assertEqual({cr.listing_id(u) for u in orl}, {"openrent:2528162", "openrent:2600001"})
        rm = cr.extract_listing_links(SEARCH_PAGES["rightmove"], "https://www.rightmove.co.uk/x", "rightmove")
        self.assertEqual(rm, ["https://www.rightmove.co.uk/properties/89338560"])

    def test_parse_listing(self):
        info = cr.parse_listing(LISTING_OK)
        self.assertEqual(info["price"], 795)
        self.assertEqual(info["available"], "06/07/2026")
        self.assertIn("Inverkeithing", info["title"])
        self.assertEqual(cr.parse_listing(LISTING_DEAR)["price"], 1420)
        weekly = cr.parse_listing(LISTING_WEEKLY)
        self.assertEqual(weekly["price"], 650)
        self.assertEqual(weekly["available"], "1 September 2027")

    def test_south_queensferry_region(self):
        searches = cr.build_searches(["South Queensferry"], ["citylets", "zoopla"], 800, {}, fetcher=None)
        urls = [s["url"] for s in searches]
        self.assertIn("https://www.citylets.co.uk/flats-rent-edinburgh/south-queensferry", urls)
        self.assertTrue(any("zoopla.co.uk/to-rent/property/south-queensferry/" in u and "price_max=800" in u for u in urls))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.environ.update(STATE_FILE=os.path.join(self.dir, "state.json"), SITES="zoopla",
                          TOWNS="Rosyth", MAX_RENT="800", EXTRA_SEARCHES=os.path.join(self.dir, "none.txt"))
        for k in ("SEND_TEST", "SEND_SUMMARY"):
            os.environ.pop(k, None)
        self.pages = {}
        self.sent = []

    def fetch(self, url):
        for key, page in self.pages.items():
            if key in url:
                if isinstance(page, Exception):
                    raise page
                return page
        raise RuntimeError("HTTP 404")

    def go(self, day=1):
        cr.run(now=dt.datetime(2026, 12, day, 7, tzinfo=dt.timezone.utc),
               fetcher=self.fetch, poster=self.sent.append, sleep=lambda s: None)

    def test_first_run_seeds_then_alerts_only_new_affordable_local(self):
        self.pages = {"/to-rent/property/": '<a href="/to-rent/details/1111111">a</a>'}
        self.go(1)
        self.assertEqual([m["title"] for m in self.sent], ["Rental alerts are set up"])

        self.sent.clear()
        self.pages = {
            "/to-rent/property/": ''.join(f'<a href="/to-rent/details/{n}">x</a>'
                                          for n in (1111111, 2222222, 3333333, 4444444)),
            "/details/2222222": LISTING_OK.replace("Inverkeithing", "Rosyth"),
            "/details/3333333": LISTING_DEAR,
            "/details/4444444": LISTING_ELSEWHERE,
        }
        self.go(2)
        self.assertEqual(len(self.sent), 1)
        msg = self.sent[0]
        self.assertEqual(msg["click"], "https://www.zoopla.co.uk/to-rent/details/2222222")
        self.assertIn("£795 pcm", msg["message"])
        self.assertIn("06/07/2026", msg["message"])

        self.sent.clear()
        self.go(3)
        self.assertEqual(self.sent, [])

    def test_failing_site_warns_once_then_recovers(self):
        self.pages = {"/to-rent/property/": RuntimeError("HTTP 403")}
        for day in (1, 2, 3, 4):
            self.go(day)
        warnings = [m for m in self.sent if "can't check" in m["title"]]
        self.assertEqual(len(warnings), 1)
        self.pages = {"/to-rent/property/": '<a href="/to-rent/details/1111111">a</a>'}
        self.sent.clear()
        self.go(5)
        self.assertTrue(any("working again" in m["title"] for m in self.sent))
        with open(os.environ["STATE_FILE"]) as f:
            state = json.load(f)
        self.assertEqual(state["health"]["zoopla"]["fails"], 0)


if __name__ == "__main__":
    unittest.main()
