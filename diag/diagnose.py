"""Fetch sample pages so their structure can be inspected. Writes diag/out/*."""
import os, re, sys, urllib.request
sys.path.insert(0, ".")
import check_rentals as cr
os.makedirs("diag/out", exist_ok=True)
log = [f"curl_cffi available: {cr.cffi_requests is not None}"]
URLS = {
 "rm_typeahead": "https://los.rightmove.co.uk/typeahead?query=Rosyth&limit=10&exclude=STREET",
 "rm_typeahead2": "https://los.rightmove.co.uk/typeahead?query=rosyth",
 "rm_town": "https://www.rightmove.co.uk/property-to-rent/Rosyth.html",
 "rm_find": "https://www.rightmove.co.uk/property-to-rent/find.html?searchLocation=Rosyth&maxPrice=800",
 "openrent_plain": "https://www.openrent.co.uk/properties-to-rent/rosyth",
 "openrent_q": "https://www.openrent.co.uk/properties-to-rent/rosyth?term=Rosyth&prices_max=800",
 "zoopla": "https://www.zoopla.co.uk/to-rent/property/rosyth/",
 "citylets_flats": "https://www.citylets.co.uk/flats-rent-fife/inverkeithing",
 "citylets_fife": "https://www.citylets.co.uk/property-rent-fife/",
 "gumtree_detail": "https://www.gumtree.com/p/property-to-rent/big-size-double-room-to-rent-/1805399238",
 "s1homes": "https://www.s1homes.com/rent/fife/rosyth",
 "lettingweb": "https://www.lettingweb.com/flats-to-rent/rosyth",
}
def plain(u):
    req = urllib.request.Request(u, headers=cr.BROWSER_HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")
for name, u in URLS.items():
    for mode in ("cffi", "plain"):
        try:
            if mode == "cffi":
                if cr.cffi_requests is None: continue
                r = cr.cffi_requests.get(u, impersonate="chrome", timeout=30)
                code, body, final = r.status_code, r.text, r.url
            else:
                code, body = plain(u); final = u
            log.append(f"{name} [{mode}] HTTP {code} len={len(body)} final={final}")
            with open(f"diag/out/{name}_{mode}.html", "w") as f: f.write(body[:400000])
        except Exception as e:
            log.append(f"{name} [{mode}] ERROR {str(e)[:150]}")
open("diag/out/log.txt", "w").write("\n".join(log) + "\n")
print("\n".join(log))
