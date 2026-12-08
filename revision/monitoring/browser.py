"""Daily full-snapshot browser check. Requires Playwright with Chromium installed."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile
from playwright.sync_api import sync_playwright


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base")
    p.add_argument("manifest", type=Path)
    a = p.parse_args()
    base = a.base.rstrip("/")
    archives = json.loads(a.manifest.read_text())["archives"]
    with sync_playwright() as driver, tempfile.TemporaryDirectory() as staging:
        browser = driver.chromium.launch()
        page = browser.new_page(accept_downloads=True)
        page.goto(base + "/geia", wait_until="domcontentloaded")
        page.get_by_placeholder("Enter gene symbol", exact=False).fill("B2M")
        page.get_by_role("button", name="Search", exact=True).click()
        page.locator('a[href*="pubchem.ncbi.nlm.nih.gov/compound/2153"]').first.wait_for(timeout=60000)
        page.goto(base + "/neo4j", wait_until="domcontentloaded")
        page.locator("select").first.select_option("gene")
        page.get_by_placeholder("Entity name or identifier").fill("B2M")
        page.get_by_role("button", name="Load Network").click()
        page.locator('a[href*="pubmed.ncbi.nlm.nih.gov/"]').first.wait_for(timeout=60000)
        page.goto(base + "/download", wait_until="domcontentloaded")
        buttons = page.get_by_role("button", name="Download", exact=True)
        buttons.first.wait_for()
        if buttons.count() != len(archives):
            raise ValueError("Download button count differs from release manifest")
        verified = set()
        for button in buttons.all():
            with page.expect_download(timeout=300000) as event:
                button.click()
            download = event.value
            name = Path(download.suggested_filename).name
            if name in verified or name not in archives:
                raise ValueError(f"Unexpected or repeated archive: {name}")
            fn = Path(staging) / name
            download.save_as(fn)
            if hashlib.sha256(fn.read_bytes()).hexdigest() != archives[name]["sha256"]:
                raise ValueError(f"{name} has the wrong digest")
            with ZipFile(fn) as z:
                if z.testzip() or sorted(x.filename for x in z.infolist() if not x.is_dir()) != sorted(archives[name]["members"]):
                    raise ValueError(f"{name} failed verification")
            verified.add(name)
        browser.close()
        print(json.dumps({"base": base, "gene": "B2M", "graph_evidence": True, "archives": sorted(verified)}))


if __name__ == "__main__":
    main()
