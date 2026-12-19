"""Validate published data and source registry. Standard library only."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date
import re

ROOT = Path(__file__).resolve().parents[1]

def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def https(url):
    try:
        p = urlsplit(url)
        return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password
    except (TypeError, ValueError):
        return False

def main():
    payload = load("data/records.json")
    registry = load("data/sources.json")
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    match = re.search(r"^const taxonomy=(.*);$", page, re.M)
    require(match is not None, "Missing taxonomy")
    allowed = {x for group in json.loads(match.group(1)).values() for x in group}
    require(payload.get("schema_version") == registry.get("schema_version") == 1, "Unsupported schema")
    rows = payload["records"]
    require(isinstance(rows, list) and len(rows) > 0, "Empty records")
    ids = set()
    for e in rows:
        for k in ("id","type","title","uni","country","department","funding","status","source"):
            require(isinstance(e.get(k), str) and bool(e[k].strip()), f"Missing {k}: {e.get('id')}")
        require(e["id"] not in ids, f"Duplicate id: {e['id']}")
        ids.add(e["id"])
        require(e["type"] in ("position","program","lab","scholarship"), "Invalid type")
        require(e["status"] in ("Open","Rolling","Unknown","Stale","Closed","Upcoming"), "Invalid status")
        require(https(e["source"]), "Non-HTTPS or invalid source")
        require(isinstance(e["disciplines"], list) and all(x in allowed for x in e["disciplines"]), f"Unknown discipline: {e['id']}")
        require(isinstance(e["topics"], list) and all(isinstance(x,str) for x in e["topics"]), "Invalid topics")
        for k in ("deadline","reviewed"):
            if e.get(k):
                date.fromisoformat(e[k])
    src_ids = set()
    by_id = {e["id"]:e for e in rows}
    for s in registry["sources"]:
        rid = s["record_id"]
        require(rid in by_id and rid not in src_ids, "Invalid or duplicate source record")
        src_ids.add(rid)
        require(https(s["url"]) and s["url"] == by_id[rid]["source"], f"Source mismatch: {rid}")
        require(type(s["enabled"]) is bool, "Invalid enabled flag")
        require(not s["enabled"] or s.get("permission_status") == "approved", "Unapproved active source")
    require(src_ids == ids, "Missing source registry entries")
    print(f"PASS: {len(rows)} records, {len(src_ids)} source links, {len(allowed)} discipline labels")
    print(f"Approved active monitoring sources: {sum(s['enabled'] for s in registry['sources'])}")

if __name__ == "__main__":
    main()
