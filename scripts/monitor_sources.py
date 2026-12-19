"""Conservative monitoring of explicitly approved public sources.
Never edits published records. Only emits a review report and hashes.
"""
import hashlib
import json
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
AGENT = "PhDCompass/0.1 (+https://shaneycui.github.io/phd-compass/)"
MAX_BYTES = 2_000_000

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "template"):
            self.hidden += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template") and self.hidden:
            self.hidden -= 1
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

def digest(body):
    parser = VisibleText()
    parser.feed(body)
    normalized = " ".join(" ".join(parser.parts).split())
    if not normalized:
        raise ValueError("Empty visible text")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def request(url):
    req = Request(url, headers={"User-Agent": AGENT, "Accept": "text/html,text/plain"})
    with build_opener(NoRedirect()).open(req, timeout=20) as response:
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Response exceeds size limit")
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

def permitted(url):
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        return False
    robots = urljoin(url, "/robots.txt")
    parser = RobotFileParser()
    try:
        parser.parse(request(robots).splitlines())
    except HTTPError as exc:
        # Missing robots.txt is not sufficient evidence of permission in this pilot.
        return False
    return parser.can_fetch(AGENT, url)

def compare(old, new):
    return "baseline" if not old else ("unchanged" if old == new else "changed")

def run():
    sources = json.loads((ROOT / "data/sources.json").read_text(encoding="utf-8"))["sources"]
    out = ROOT / "monitor-output"
    out.mkdir(exist_ok=True)
    baseline = out / "hashes.json"
    previous = json.loads(baseline.read_text()) if baseline.exists() else {}
    hashes = dict(previous)
    report = []
    active = [s for s in sources if s.get("enabled") is True and s.get("permission_status") == "approved" and s.get("permission_evidence")]
    for s in active:
        rid, url = s["record_id"], s["url"]
        item = {"record_id": rid, "url": url}
        try:
            if not permitted(url):
                item["result"] = "blocked_or_unverified_robots"
            else:
                time.sleep(2)
                value = digest(request(url))
                item["result"] = compare(previous.get(rid), value)
                hashes[rid] = value
        except Exception as exc:
            item["result"] = "fetch_error"
            item["error_type"] = type(exc).__name__
        report.append(item)
        time.sleep(2)
    baseline.write_text(json.dumps(hashes, indent=2) + "\n")
    (out / "report.json").write_text(json.dumps({
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "registered": len(sources), "active": len(active),
        "results": report, "published_records_modified": False
    }, indent=2) + "\n")
    print(f"Monitoring: {len(active)} approved sources out of {len(sources)}; published records unchanged")

if __name__ == "__main__":
    run()
