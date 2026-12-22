"""Mirror the current stable GitHub release and publish the verified downloads."""
import base64
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, urlopen

REPO = "fengx1e/laiyingde"
GH = f"https://api.github.com/repos/{REPO}"
SOURCE = f"https://github.com/{REPO}/releases"
CNB = "https://api.cnb.cool/laiyingde/downloads/-/releases"
MIRROR = "https://cnb.cool/laiyingde/downloads/-/releases/download"
SITE = "https://fengx1e.github.io/laiyingde/"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
PACKAGES = {"phone": rf"LaiYingDe-Android-({VERSION})\.apk",
            "vela": rf"LaiYingDe-Vela-({VERSION})\.rpk",
            "wrist": rf"LaiYingDe-Android-Watch-({VERSION})\.apk"}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(url, data=None, method=None):
    if url.startswith(GH + "/"):
        secret, accept = "GH_TOKEN", "application/vnd.github+json"
    elif url == CNB or url.startswith(CNB + "/"):
        secret, accept = "CNB_RELEASE_TOKEN", "application/vnd.cnb.api+json"
    else:
        raise ValueError("Unexpected API address")
    headers = {"Accept": accept, "Content-Type": "application/json",
               "Authorization": "Bearer " + os.environ[secret]}
    body = json.dumps(data).encode() if data is not None else None
    with build_opener(NoRedirect).open(Request(url, body, headers, method=method), timeout=60) as r:
        return json.loads(r.read().strip() or b"{}")


def phone_pattern(release):
    # Build 33 supersedes the original build 32, without changing any published bytes or URL.
    # It is the only release allowed a build suffix: the app's update check only reads
    # LaiYingDe-Android-X.Y.Z.apk, so a rebuilt package needs a new version number instead.
    if release["tag_name"] == "v0.6.1" and any(
            asset["name"] == "LaiYingDe-Android-0.6.1-b33.apk" for asset in release["assets"]):
        return r"LaiYingDe-Android-(0\.6\.1)-b33\.apk"
    suffixed = [a["name"] for a in release["assets"]
                if re.fullmatch(rf"LaiYingDe-Android-{VERSION}-b[0-9]+\.apk", a["name"])]
    if suffixed:
        raise ValueError(f"Phone packages must be named LaiYingDe-Android-X.Y.Z.apk without a build "
                         f"suffix, found {', '.join(suffixed)}")
    return PACKAGES["phone"]


def packages(release):
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not re.fullmatch("v?" + VERSION, tag):
        raise ValueError("Expected a stable release such as v0.6.0")
    result = {}
    for key, pattern in dict(PACKAGES, phone=phone_pattern(release)).items():
        matches = [(a, m) for a in release["assets"] if (m := re.fullmatch(pattern, a["name"]))]
        # Omit wrist entirely to preserve its last verified links and metadata on the site.
        if key == "wrist" and not matches:
            continue
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one {key} package, got {len(matches)}")
        asset, match = matches[0]
        digest = asset.get("digest") or ""
        if (asset["state"] != "uploaded" or asset["size"] < 1
                or not re.fullmatch("sha256:[0-9a-f]{64}", digest)):
            raise ValueError(f"{key} asset is incomplete or has no SHA-256")
        filename = asset["name"]
        result[key] = dict(name=filename, version=match[1], size=asset["size"],
                           sha256=digest[7:], source=f"{SOURCE}/download/{tag}/{filename}",
                           mirror=f"{MIRROR}/{tag}/{filename}")
    return result


def patches(release, phone):
    tag = release["tag_name"]
    prefix = phone["name"][:-4] + "-from-"
    result = {}
    for asset in release["assets"]:
        name = asset["name"]
        if not re.fullmatch(re.escape(prefix) + r"[a-f0-9]{64}\.lyd", name):
            continue
        digest = asset.get("digest") or ""
        if (asset["state"] != "uploaded" or not 0 < asset["size"] < phone["size"]
                or not re.fullmatch("sha256:[0-9a-f]{64}", digest)):
            continue
        result[name] = dict(name=name, size=asset["size"], sha256=digest[7:],
                            source=f"{SOURCE}/download/{tag}/{name}",
                            mirror=f"{MIRROR}/{tag}/{name}")
    return result


def render(html, files):
    def replace(pattern, value, count):
        nonlocal html
        html, n = re.subn(pattern, lambda m: m[1] + value, html)
        if n != count:
            raise ValueError(f"Unexpected site layout for {pattern} ({n} matches)")

    for device, f in files.items():
        count = 2 if device == "phone" else 1
        size = f["size"]
        label = f"{size / 2**20:.0f} MiB" if size >= 2**20 else f"{size / 1024:.0f} KiB"
        replace(fr'(data-version="{device}">)[^<]*', "v" + f["version"], count)
        replace(fr'(data-size="{device}">)[^<]*', label, count)
        replace(fr'(data-sha256="{device}">)[^<]*', f["sha256"], 1)
        replace(fr'(data-file="{device}" href=")[^"]*', f["mirror"], 1 if device == "wrist" else 2)
        replace(fr'(data-fallback="{device}" href=")[^"]*', f["source"], 1)
    return html


def download(f, field, path=None):
    """Follow public redirects without sending either platform's credentials."""
    digest = hashlib.sha256()
    total = 0
    with urlopen(Request(f[field], headers={"Referer": SITE}), timeout=120) as r:
        if r.status != 200 or not r.url.startswith("https://"):
            raise ValueError("Expected a complete HTTPS download")
        if field == "mirror" and r.headers.get_content_disposition() != "attachment":
            raise ValueError("CNB did not return a downloadable attachment")
        with open(path or os.devnull, "wb") as out:
            while chunk := r.read(1024 * 1024):
                total += len(chunk)
                if total > f["size"]:
                    raise ValueError("Unexpected package length")
                digest.update(chunk)
                out.write(chunk)
    if total != f["size"] or digest.hexdigest() != f["sha256"]:
        raise ValueError(f"Integrity check failed for {field} {f['name']}")
    print(f"Verified {field} {f['name']} ({total} bytes)")


def cnb_release(tag, files):
    try:
        release = api(f"{CNB}/tags/{tag}")
    except HTTPError as exc:
        if exc.code != 404:
            raise
        hashes = "\n".join(f"{f['sha256']}  {f['name']}" for f in files.values())
        platforms = "安卓手机、小米手表与安卓智能表" if "wrist" in files else "安卓手机与小米手表"
        release = api(CNB, dict(tag_name=tag, target_commitish="main", make_latest="true",
                                name=f"来硬的 {tag} · {platforms}",
                                body=f"[安装指南]({SITE}) · [版本说明]({SOURCE}/tag/{tag})\n\n"
                                     f"SHA-256\n\n~~~\n{hashes}\n~~~"))
    if release["tag_name"] != tag or release.get("draft") or release.get("prerelease"):
        raise ValueError("Unexpected CNB release")
    return release


def upload(release, f, path):
    prefix = f"{CNB}/{release['id']}"
    info = api(prefix + "/asset-upload-url",
               dict(asset_name=f["name"], size=f["size"], ttl=0, overwrite=False))
    dest = info["upload_url"]
    verify = urljoin(CNB + "/", info["verify_url"])
    if urlsplit(dest).scheme != "https" or not verify.startswith(prefix + "/asset-upload-confirmation/"):
        raise ValueError("Unexpected CNB upload response")
    # No API tokens or redirects on the pre-signed PUT. Never print signed URLs.
    with path.open("rb") as stream:
        req = Request(dest, stream, {"Content-Length": str(f["size"]),
                                     "Content-Type": "application/octet-stream"}, method="PUT")
        with build_opener(NoRedirect).open(req, timeout=600) as response:
            response.read()
    api(verify, method="POST")


def sync(tag, files):
    release = cnb_release(tag, files)
    existing = {a["name"]: a for a in release.get("assets") or []}
    with tempfile.TemporaryDirectory() as directory:
        for f in files.values():
            if f["name"] in existing:
                if existing[f["name"]]["size"] != f["size"]:
                    raise ValueError("CNB filename conflict, publish a new tag")
            else:
                path = Path(directory) / f["name"]
                download(f, "source", path)
                upload(release, f, path)
            download(f, "mirror")


def live_matches(content):
    url = SITE + "?release=" + hashlib.sha256(content).hexdigest()[:16]
    with urlopen(url, timeout=30) as r:
        return r.read() == content


def run():
    release = api(GH + "/releases/latest")
    files = packages(release)
    tag = release["tag_name"]
    page = api(GH + "/contents/index.html?ref=gh-pages")
    old = base64.b64decode(page["content"])
    new = render(old.decode(), files).encode()
    scheduled = os.environ.get("GITHUB_EVENT_NAME") == "schedule"
    if scheduled and old == new and live_matches(new):
        print(f"{tag} is already live")
        return

    print(f"Checking {tag}")
    sync(tag, files)
    current = api(GH + "/releases/latest")
    if current["id"] != release["id"] or packages(current) != files:
        raise RuntimeError("Latest release changed while syncing, retry")
    if old != new:
        api(GH + "/contents/index.html",
            dict(branch="gh-pages", sha=page["sha"], message=f"Publish verified downloads for {tag}",
                 content=base64.b64encode(new).decode()), "PUT")
    elif os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch" and live_matches(new):
        print("Verified release downloads and the deployed page")
        return
    # A GITHUB_TOKEN push alone will not trigger the branch-based Pages build.
    api(GH + "/pages/builds", method="POST")
    for _ in range(36):
        time.sleep(10)
        try:
            if live_matches(new) and api(GH + "/pages/builds/latest")["status"] == "built":
                print(f"Verified {tag} on {SITE}")
                return
        except (URLError, TimeoutError):
            continue
    raise RuntimeError("Timed out verifying GitHub Pages")


if __name__ == "__main__":
    # Re-read both platforms before retrying an interrupted upload or publish.
    for attempt in range(3):
        try:
            run()
            break
        except (OSError, HTTPException, ValueError, RuntimeError) as exc:
            if isinstance(exc, HTTPError):
                print("HTTP", exc.code, "from", urlsplit(exc.url).hostname)
            elif isinstance(exc, (ValueError, RuntimeError)):
                print(str(exc))
            else:
                print(type(exc).__name__)
            if attempt == 2:
                raise SystemExit("Sync failed. Check the assets and CNB_RELEASE_TOKEN, then rerun.")
            time.sleep(45 * (attempt + 1))
