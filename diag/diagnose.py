"""Fetch sample pages so their structure can be inspected. Writes diag/out/*."""
import os, re, sys, urllib.request
sys.path.insert(0, ".")
import check_rentals as cr
import shutil; shutil.rmtree("diag/out", ignore_errors=True); os.makedirs("diag/out", exist_ok=True)
log = [f"curl_cffi available: {cr.cffi_requests is not None}"]
URLS = {
 "rm_find_loc": "https://www.rightmove.co.uk/property-to-rent/find.html?locationIdentifier=REGION%5E21128&maxPrice=800&radius=0.0&sortType=6&includeLetAgreed=false",
 "rm_api": "https://www.rightmove.co.uk/api/_search?locationIdentifier=REGION%5E21128&channel=RENT&maxPrice=800&index=0&numberOfPropertiesPerPage=24&radius=0.0&sortType=6&includeLetAgreed=false&viewType=LIST&currencyCode=GBP&isFetching=false",
 "rm_detail": "https://www.rightmove.co.uk/properties/89338560",
 "lw_detail": "https://www.lettingweb.com/property-view/fife/kirkcaldy-central/ky2/nw4pnj",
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
