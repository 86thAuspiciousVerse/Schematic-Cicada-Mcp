"""Single-PDF MinerU precise API client, not an MCP tool.

Token: MINERU_API_TOKEN or --token-file. No automatic submission retries.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from urllib.parse import urlsplit
import zipfile

import requests

API = "https://mineru.net/api/v4"
TIMEOUT = (15, 60)
MAX_ARCHIVE_BYTES = 1024 * 1024 * 1024
MAX_UNPACKED_BYTES = 4 * 1024 * 1024 * 1024
MAX_ENTRIES = 20000


def save(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def credential(args):
    token = (args.token_file.read_text(encoding="utf-8-sig") if args.token_file
             else os.environ.get("MINERU_API_TOKEN", "")).strip()
    if not token or any(c.isspace() for c in token):
        raise ValueError("Configure a plain precise API token via MINERU_API_TOKEN or --token-file")
    return {"Authorization": "Bearer " + token}


def api_call(method, path, headers, body=None):
    response = requests.request(method, API + path, headers=headers, json=body,
                                timeout=TIMEOUT, allow_redirects=False)
    if response.status_code != 200:
        raise ValueError(f"MinerU API returned HTTP {response.status_code}")
    result = response.json()
    if result.get("code") != 0:
        raise ValueError("MinerU API rejected the request")
    return result["data"]


def require_http_url(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("Expected HTTP(S) URL without embedded credentials")


def submit(args):
    headers = credential(args)
    options = {"model_version": args.model, "language": args.language,
               "enable_table": True, "enable_formula": True}
    require_http_url(args.url)
    metadata = {"kind": "url", "source_url": args.url}
    # Reserve before sending: ambiguous network failures must not silently replay.
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = args.out / "task.json"
    task = {**metadata, "options": options, "submission": "unconfirmed"}
    save(manifest, task)
    data = api_call("POST", "/extract/task", headers, {**options, "url": args.url})
    task.update(task_id=data["task_id"], submission="accepted")
    save(manifest, task)
    print("Task accepted. Poll using the same --out directory.")


def poll(args):
    task = load(args.out / "task.json")
    if task.get("kind") != "url":
        raise ValueError("This script supports URL tasks only")
    if not task.get("task_id"):
        raise ValueError("Submission outcome unknown; check MinerU before resubmitting")
    data = api_call("GET", "/extract/task/" + task["task_id"], credential(args))
    state = data.get("state")
    safe_state = state if state in {"pending", "running", "converting", "done", "failed", "waiting-file"} else "unknown"
    save(args.out / "status.json", {"state": safe_state})
    if state == "done":
        require_http_url(data["full_zip_url"])
        save(args.out / "download.json", {"full_zip_url": data["full_zip_url"]})
    print("Task state:", safe_state)


def validate_archive(source):
    entries = source.infolist()
    if len(entries) > MAX_ENTRIES or sum(e.file_size for e in entries) > MAX_UNPACKED_BYTES:
        raise ValueError("ZIP exceeds file-count or unpacked-size limit")
    for entry in entries:
        name = entry.filename.replace("\\", "/")
        if (name.startswith("/") or ":" in name or ".." in name.split("/")
                or stat.S_ISLNK(entry.external_attr >> 16)):
            raise ValueError("Unsafe ZIP entry")
    if source.testzip() is not None:
        raise ValueError("ZIP failed CRC validation")


def extract_archive(archive, folder):
    if archive.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("ZIP exceeds download-size limit")
    with zipfile.ZipFile(archive) as source:
        validate_archive(source)
        dest = Path(tempfile.mkdtemp(prefix="extracted-", dir=folder))
        source.extractall(dest)
        entries = [{"path": e.filename, "bytes": e.file_size} for e in source.infolist() if not e.is_dir()]
    save(folder / "zip-inventory.json", {"extracted_root": dest.name, "entries": entries})
    return dest


def fetch(args):
    inventory = args.out / "zip-inventory.json"
    if inventory.exists():
        dest = (args.out / load(inventory)["extracted_root"]).resolve()
        if not dest.is_relative_to(args.out.resolve()) or not dest.is_dir():
            raise ValueError("Invalid extraction inventory")
        print("Existing extracted package retained.")
        return
    archive = args.out / "full.zip"
    if not archive.exists():
        url = load(args.out / "download.json")["full_zip_url"]
        require_http_url(url)
        partial = args.out / "full.zip.part"
        with requests.get(url, stream=True, timeout=TIMEOUT) as response:
            response.raise_for_status()
            with partial.open("wb") as stream:
                downloaded = 0
                for chunk in response.iter_content(1024 * 1024):
                    downloaded += len(chunk)
                    if downloaded > MAX_ARCHIVE_BYTES:
                        raise ValueError("ZIP exceeds download-size limit")
                    stream.write(chunk)
        with zipfile.ZipFile(partial) as source:
            validate_archive(source)
        partial.replace(archive)
    dest = extract_archive(archive, args.out)
    print("Package extracted to", dest.name)
    print("Register package and source PDF before using datasheet_search/read.")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("submit", "poll", "fetch"):
        sub = commands.add_parser(command)
        sub.add_argument("--out", type=Path, required=True,
                         help="Local job directory; submit requires a new directory")
        if command != "fetch":
            sub.add_argument("--token-file", type=Path, help="Plain token file; otherwise MINERU_API_TOKEN")
        if command == "submit":
            sub.add_argument("--url", required=True, help="PDF URL accessible to MinerU")
            sub.add_argument("--model", choices=("vlm", "pipeline"), default="vlm")
            sub.add_argument("--language", default="en")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        {"submit": submit, "poll": poll, "fetch": fetch}[args.command](args)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, requests.RequestException) as error:
        # Arbitrary exceptions and server responses can contain credentials/URLs.
        print("Operation failed:", type(error).__name__, file=sys.stderr)
        print("Check local task state and configuration before retrying submission.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
