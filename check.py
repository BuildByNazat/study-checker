"""Weekly check of official pages. Writes changes to report.md."""
import hashlib, html, json, pathlib, re, urllib.request

PAGE = pathlib.Path("index.html").read_text(encoding="utf-8")
# every official link used in the website
SKIP = ("google.com", "openstreetmap", "googleapis", "cdnjs", "jsdelivr", "w3.org")
URLS = sorted({u for u in re.findall(r'"(https://[^"\s$`]+)"', PAGE) if not any(s in u for s in SKIP)})

STORE = pathlib.Path("hashes.json")
old = json.loads(STORE.read_text()) if STORE.exists() else {}
new, changed, failed = dict(old), [], []

for url in URLS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "study-checker (weekly page check)"})
        with urllib.request.urlopen(req, timeout=40) as r:
            body, kind = r.read(), r.headers.get_content_type()
        if kind == "text/html":  # compare visible text only, to avoid false alarms
            text = body.decode("utf-8", "ignore")
            text = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", text)
            body = " ".join(html.unescape(text).split()).encode()
        digest = hashlib.sha256(body).hexdigest()
        if url in old and old[url] != digest:
            changed.append(url)
        new[url] = digest
    except Exception as e:
        failed.append(f"{url} ({e})")

STORE.write_text(json.dumps(new, indent=1))
report = pathlib.Path("report.md")
report.unlink(missing_ok=True)
if changed or failed:
    lines = ["## Changed pages"] + [f"- {u}" for u in changed] + ["", "## Could not open"] + [f"- {u}" for u in failed]
    report.write_text("\n".join(lines))
print(len(URLS), "checked,", len(changed), "changed,", len(failed), "failed")
