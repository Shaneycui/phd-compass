"""Bounded, no-key, CC0 OpenAlex research discovery. Not a vacancy feed."""
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlencode
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["artificial intelligence", "operations research", "statistics", "economics", "public health", "education"]
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def normalize(rows):
    out = {}
    for x in rows:
        ident = x.get("id", "")
        if not ident.startswith("https://openalex.org/A") or not x.get("display_name"):
            continue
        out[ident] = {"id": ident, "name": x["display_name"],
            "works_count": x.get("works_count"), "source": ident,
            "recruitment_status": "Unknown", "license": "CC0"}
    return list(out.values())

def main():
    now = datetime.now(timezone.utc)
    term = FIELDS[now.toordinal() % len(FIELDS)]
    report = {"checked_at": now.isoformat(), "query": term, "source": "OpenAlex",
              "vacancies_added": 0, "status": "error"}
    out = ROOT / "automation-output"
    out.mkdir(exist_ok=True)
    try:
        url = "https://api.openalex.org/authors?" + urlencode({"search": term, "per-page": 20, "select": "id,display_name,works_count"})
        req = Request(url, headers={"User-Agent": "PhDCompass/0.1", "Accept": "application/json"})
        with build_opener(NoRedirect()).open(req, timeout=20) as res:
            raw = res.read(1000001)
        if len(raw) > 1000000:
            raise ValueError("Response too large")
        rows = normalize(json.loads(raw)["results"])
        if not rows:
            raise ValueError("No valid author records")
        (out / "research-candidates.json").write_text(json.dumps({"schema_version": 1, "records": rows}, indent=2) + "\n", encoding="utf-8")
        report.update(status="success", research_candidates=len(rows))
    except Exception as exc:
        report.update(error_type=type(exc).__name__, http_status=getattr(exc, "code", None))
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 0 if report["status"] == "success" else 1

if __name__ == "__main__":
    raise SystemExit(main())
