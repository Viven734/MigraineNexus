"""One external observation per invocation. Schedule separately at each vantage point."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

CHECKS = {
    "home": "/",
    "gene": "/api/human_gene_search?gene=B2M",
    "graph": "/api/neo4j_query?type=gene&name=B2M",
}


def validate(name, body):
    if name == "home":
        html = body.decode("utf-8").lower()
        return "migrainenexus" in html and ('id="app"' in html or "id='app'" in html)
    data = json.loads(body)
    if data.get("respCode") != "000000":
        return False
    if name == "gene":
        return any(row.get("pk") == "B2M" for row in data.get("list", []))
    return any(str(edge["r"]["properties"].get("pmid", "")).isdigit()
               and edge["r"]["properties"].get("context", "").strip()
               for edge in data.get("list", []))


def fetch(base, name, spec=None):
    if spec is None:
        req = Request(base + CHECKS[name])
        with urlopen(req, timeout=25) as resp:
            if not validate(name, resp.read()):
                raise ValueError("Unexpected application response")
            return resp.status
    req = Request(base + "/api/download?file=" + name.removesuffix(".zip"), method="POST", data=b"")
    sha = hashlib.sha256()
    with urlopen(req, timeout=120) as resp, tempfile.TemporaryFile() as contents:
        for chunk in iter(lambda: resp.read(1024 * 1024), b""):
            sha.update(chunk)
            contents.write(chunk)
        if sha.hexdigest() != spec["sha256"]:
            raise ValueError("Archive checksum mismatch")
        with ZipFile(contents) as z:
            files = sorted(i.filename for i in z.infolist() if not i.is_dir())
            if z.testzip() or files != sorted(spec["members"]):
                raise ValueError("Archive content mismatch")
        return resp.status


def report(log):
    grouped = {}
    dates = []
    incidents = []
    for line in log.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        dates.append(row["time"])
        key = (row["site"], row["vantage"], row["check"])
        group = grouped.setdefault(key, {"counts": Counter(), "since": None})
        group["counts"][bool(row["ok"])] += 1
        if not row["ok"] and not group["since"]:
            group["since"] = row["time"]
        if row["ok"] and group["since"]:
            incidents.append([*key, group["since"], row["time"]])
            group["since"] = None
    checks = []
    for key, group in sorted(grouped.items()):
        counts = group["counts"]
        n = sum(counts.values())
        checks.append(dict(zip(("site", "vantage", "check"), key), observed=n,
                           successful=counts[True], success_percent=round(100 * counts[True] / n, 3)))
        if group["since"]:
            incidents.append([*key, group["since"], None])
    print(json.dumps({"first": min(dates, default=None), "last": max(dates, default=None),
                      "checks": checks, "observed_failure_intervals": incidents}, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "downloads", "report"))
    p.add_argument("--base", help="site origin, including scheme")
    p.add_argument("--vantage", help="network and region label")
    p.add_argument("--log", type=Path, required=True)
    p.add_argument("--manifest", type=Path, help="known-good release manifest for downloads")
    a = p.parse_args()
    if a.mode == "report":
        return report(a.log)
    if not (a.base and a.vantage):
        p.error("A base URL and vantage label are required")
    if a.mode == "downloads" and not a.manifest:
        p.error("A frozen manifest is required in downloads mode")
    specs = json.loads(a.manifest.read_text())["archives"] if a.mode == "downloads" else dict.fromkeys(CHECKS)
    a.log.parent.mkdir(parents=True, exist_ok=True)
    passed = True
    for name, spec in specs.items():
        row = {"time": datetime.now(timezone.utc).isoformat(), "site": a.base, "vantage": a.vantage, "check": name}
        start = time.monotonic()
        try:
            row["status"] = fetch(a.base.rstrip("/"), name, spec)
            row["ok"] = True
        except Exception as ex:
            row.update(ok=False, error=str(ex)[:240], status=getattr(ex, "code", None))
            passed = False
        row["seconds"] = round(time.monotonic() - start, 3)
        with a.log.open("a") as out:
            print(json.dumps(row), file=out)
        print(json.dumps(row))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
