#!/usr/bin/env python3
"""Build the Coda Bodian Music plugin package and plugin source index.

Only Python's standard library is required. The upstream 1.0.2 package is
downloaded from a pinned commit and verified by SHA-256. Its unmodified source
is preserved in upstream/v1.0.2/. Root plugin.json and index.js are the current
plugin source; dist/bodian.codaplugin and index.json are generated outputs.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_URL = (
    "https://raw.githubusercontent.com/GJY1026/coda-plugins/"
    "6773e41ee71cad12a3b60c395608197e479b62d4/plugins/bodian.codaplugin"
)
UPSTREAM_SHA256 = "d5115156f00ab303f95cd5f076a319b164fc8bc52b94d4b6a7d2c3eb610e0f7d"
LICENSE_URL = (
    "https://raw.githubusercontent.com/Wow-CaiCai/Coda/"
    "1e8deb626ff2b2d270bd967a2a9e1c8f674b8c4c/LICENSE"
)
RAW_BASE = "https://raw.githubusercontent.com/swz637/coda-bodian-plugin/main"


def fetch_bytes(url: str, retries: int = 3) -> bytes:
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "coda-bodian-plugin-build"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Failed to download {url}: {last_error}")


def write_text(rel: str, text: str) -> None:
    target = ROOT / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def get_upstream_package() -> bytes:
    cache_dir = ROOT / ".cache"
    cache_dir.mkdir(exist_ok=True)
    cache_file = cache_dir / "bodian-upstream-1.0.2.codaplugin"
    if cache_file.exists():
        cached = cache_file.read_bytes()
        if hashlib.sha256(cached).hexdigest() == UPSTREAM_SHA256:
            return cached
    data = fetch_bytes(UPSTREAM_URL)
    digest = hashlib.sha256(data).hexdigest()
    if digest != UPSTREAM_SHA256:
        raise RuntimeError(f"Upstream SHA-256 mismatch: expected {UPSTREAM_SHA256}, got {digest}")
    cache_file.write_bytes(data)
    return data


def apply_session_fix(js: str) -> str:
    """Apply the v1.0.3 session-persistence fixes to upstream 1.0.2 index.js."""

    def rep(text: str, old: str, new: str) -> str:
        count = text.count(old)
        if count != 1:
            raise RuntimeError(f"Expected 1 match, got {count}: {old[:90]!r}")
        return text.replace(old, new)

    js = rep(
        js,
        "  let session = null;\n",
        "  let session = (function () { try { const s = coda.storage.get('session'); "
        "return validSession(s) ? { userid: str(s.userid), token: str(s.token), "
        "nickname: str(s.nickname || ''), avatar: str(s.avatar || '') } : null; } catch (_) { return null; } })();\n",
    )
    js = rep(
        js,
        "      session = null; favoritesID = null; revision++;\n",
        "      session = null; favoritesID = null; revision++; "
        "try { coda.storage.remove('session'); } catch (_) {}\n",
    )
    js = rep(
        js,
        "    if (code === 11012 || code === -101) throw fail('auth-required', '波点音乐登录已失效，请使用波点音乐 App 重新扫码');",
        "    if (code === 11012 || code === -101 || code === 11027) throw fail('auth-required', "
        "'波点音乐登录已失效，请使用波点音乐 App 重新扫码', { code: code });",
    )
    js = rep(
        js,
        "          const credentials = loginCredentials(login);\n",
        "          const credentials = loginCredentials(login);\n"
        "          session = { userid: credentials.userid, token: credentials.token, "
        "nickname: credentials.nickname || '', avatar: credentials.avatar || '' }; "
        "try { coda.storage.set('session', session); } catch (_) {}\n",
    )
    js = rep(
        js,
        "          session = { userid: credentials.userid, token: credentials.token, nickname: credentials.nickname || '', avatar: credentials.avatar || '' };\n        },",
        "          session = { userid: credentials.userid, token: credentials.token, nickname: credentials.nickname || '', avatar: credentials.avatar || '' }; "
        "try { coda.storage.set('session', session); } catch (_) {}\n        },",
    )
    js = rep(
        js,
        "async logout() { session = null; favoritesID = null; pendingQR.clear(); revision++; },",
        "async logout() { session = null; favoritesID = null; pendingQR.clear(); revision++; "
        "try { coda.storage.remove('session'); } catch (_) {} },",
    )
    js = rep(
        js,
        "          if (status === 3) throw fail('membership-required', '当前波点账号仅可试听此歌曲');",
        "          if (status === 3) throw loggedIn() ? fail('membership-required', '当前波点账号仅可试听此歌曲') "
        ": fail('auth-required', '波点音乐插件内登录态未生效，请重启 Coda 或重新登录');",
    )
    js = rep(
        js,
        "freeSign: str(data.freeSign || old.freeSign).slice(0, 4096)",
        "freeSign: (function (v) { try { return decodeURIComponent(v); } catch (_) { return v; } })"
        "(str(data.freeSign || old.freeSign)).slice(0, 4096)",
    )
    return js


def pack_codaplugin(plugin_json_text: str, index_js_text: str) -> bytes:
    manifest = json.loads(plugin_json_text)
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    js_bytes = index_js_text.replace("\r\n", "\n").encode("utf-8")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, payload in (("plugin.json", manifest_bytes), ("index.js", js_bytes)):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            zf.writestr(info, payload)
    return buffer.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--regenerate",
        action="store_true",
        help="Regenerate root index.js from upstream 1.0.2 plus session-fix patches (overwrites manual edits).",
    )
    args = parser.parse_args()

    upstream_pkg = get_upstream_package()
    with zipfile.ZipFile(io.BytesIO(upstream_pkg)) as zf:
        upstream_manifest_text = zf.read("plugin.json").decode("utf-8")
        upstream_js = zf.read("index.js").decode("utf-8")

    write_text("upstream/v1.0.2/plugin.json", upstream_manifest_text)
    write_text("upstream/v1.0.2/index.js", upstream_js)

    index_path = ROOT / "index.js"
    if args.regenerate or not index_path.exists():
        write_text("index.js", apply_session_fix(upstream_js))
        print("Generated root index.js from upstream 1.0.2 + v1.0.3 session fixes.")

    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    if manifest.get("id") != "bodian":
        raise RuntimeError("plugin.json id must be 'bodian'")
    index_js = (ROOT / "index.js").read_text(encoding="utf-8")

    package_bytes = pack_codaplugin(json.dumps(manifest, ensure_ascii=False), index_js)
    dist_path = ROOT / "dist" / "bodian.codaplugin"
    dist_path.parent.mkdir(parents=True, exist_ok=True)
    dist_path.write_bytes(package_bytes)
    sha = hashlib.sha256(package_bytes).hexdigest()

    desc_zh = manifest["description"]["zh-Hans"] if isinstance(manifest.get("description"), dict) else str(manifest.get("description", ""))
    name_zh = manifest["name"]["zh-Hans"] if isinstance(manifest.get("name"), dict) else str(manifest.get("name", "波点音乐"))
    source_index = {
        "name": "swz637 的 Coda 插件源（波点音乐）",
        "plugins": [
            {
                "id": "bodian",
                "name": name_zh,
                "version": manifest["version"],
                "description": desc_zh,
                "author": manifest.get("author", "swz637"),
                "url": f"{RAW_BASE}/dist/bodian.codaplugin",
                "sha256": sha,
                "channel": "stable",
                "tag": "正式版（会话持久化修复）",
            }
        ],
    }
    write_text("index.json", json.dumps(source_index, ensure_ascii=False, indent=2) + "\n")

    if not (ROOT / "LICENSE").exists():
        license_text = fetch_bytes(LICENSE_URL).decode("utf-8")
        write_text("LICENSE", license_text)
        print("Downloaded AGPL LICENSE from upstream Coda.")

    print(f"Built dist/bodian.codaplugin (version {manifest['version']}, sha256 {sha})")
    print("Updated index.json plugin source index.")


if __name__ == "__main__":
    main()
