import fnmatch
import json
import os
import urllib.request

TOKEN = os.environ.get("GITHUB_TOKEN")
FILE_PATH = "payloads.json"


def github_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ps5-payloads-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_release_asset(repo, asset_pattern, include_prereleases=False):
    if include_prereleases:
        releases = github_get(f"https://api.github.com/repos/{repo}/releases?per_page=10")
        releases = [r for r in releases if not r.get("draft")]
    else:
        releases = [github_get(f"https://api.github.com/repos/{repo}/releases/latest")]

    for rel in releases:
        for asset in rel.get("assets", []):
            if fnmatch.fnmatch(asset["name"], asset_pattern):
                return rel["tag_name"], asset["browser_download_url"]
    raise RuntimeError(f"No asset matching '{asset_pattern}' found in {repo}")


def main():
    with open(FILE_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    existing = {item["id"]: item for item in config.get("payloads", [])}
    payloads = []

    for src in config["sources"]:
        try:
            version, url = find_release_asset(
                src["repo"],
                src["asset"],
                src.get("include_prereleases", False),
            )
            payloads.append({
                "id": src["id"],
                "name": src["name"],
                "filename": src["filename"],
                "url": url,
                "version": version,
                "description": src.get("description", ""),
                "author": src.get("author", src["repo"].split("/")[0]),
                "category": src.get("category", "System & Jailbreak"),
            })
            print(f"Updated {src['id']}: {version}")
        except Exception as e:
            print(f"Warning: failed to update {src['id']}: {e}")
            if src["id"] in existing:
                payloads.append(existing[src["id"]])

    output = {
        "name": config.get("name", "Custom Payloads"),
        "sources": config["sources"],
        "payloads": payloads,
    }
    with open(FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
