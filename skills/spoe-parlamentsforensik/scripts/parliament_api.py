#!/usr/bin/env python3
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from datetime import datetime, timezone
from pathlib import Path

PLACEHOLDER_RE = re.compile(r"<[^>]+>")


def load_registry(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def replace_value(value, ctx):
    if isinstance(value, dict):
        return {k: replace_value(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        if value == ["<DATE_RANGE>"]:
            if ctx.get("date_start") and ctx.get("date_end"):
                return [ctx["date_start"], ctx["date_end"]]
            return value
        if value == ["<YYYY-MM-DD>", "<YYYY-MM-DD>"]:
            if ctx.get("date_start") and ctx.get("date_end"):
                return [ctx["date_start"], ctx["date_end"]]
            return value
        return [replace_value(v, ctx) for v in value]
    if not isinstance(value, str):
        return value
    mapping = {
        "<GP>": ctx.get("gp"),
        "<YEAR>": ctx.get("year"),
        "<PAD>": ctx.get("pad"),
    }
    if value in mapping and mapping[value] is not None:
        return mapping[value]
    return value


def unresolved(obj):
    found = []
    if isinstance(obj, dict):
        for value in obj.values():
            found.extend(unresolved(value))
    elif isinstance(obj, list):
        for value in obj:
            found.extend(unresolved(value))
    elif isinstance(obj, str):
        found.extend(PLACEHOLDER_RE.findall(obj))
    return sorted(set(found))


def select_datasets(registry, ids=None, required_only=False):
    if not isinstance(registry, dict) or not isinstance(registry.get("datasets"), list):
        raise ValueError("Expected a list of datasets")
    items = registry["datasets"]
    seen = set()
    for item in items:
        ident = item.get("id") if isinstance(item, dict) else None
        if not isinstance(ident, str) or not ident.strip() or ident.strip() != ident or ident in seen:
            raise ValueError("Invalid or duplicate registry id")
        if type(item.get("required_for_masterprompt", False)) is not bool:
            raise ValueError("Expected a boolean requirement flag")
        seen.add(ident)
    if ids:
        wanted = set(ids)
        items = [x for x in items if x.get("id") in wanted]
        missing = wanted - {x.get("id") for x in items}
        if missing:
            raise SystemExit("Unknown registry id(s): " + ", ".join(sorted(missing)))
    if required_only:
        items = [x for x in items if x.get("required_for_masterprompt")]
    return items


def build_plan(registry, args):
    ctx = {
        "gp": args.gp,
        "year": args.year,
        "pad": args.pad,
        "date_start": args.date_start,
        "date_end": args.date_end,
    }
    plan = []
    for item in select_datasets(registry, getattr(args, "id", None), getattr(args, "required_only", False)):
        body = replace_value(item.get("body_template", {}), ctx)
        plan.append(
            {
                "id": item["id"],
                "name": item["name"],
                "method": item["method"],
                "url": registry["base_url"].rstrip("/") + item["endpoint"],
                "body": body,
                "unresolved": unresolved(body),
                "status": item.get("status"),
                "available": item.get("available"),
            }
        )
    return plan


def check_url(url):
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.netloc != "www.parlament.gv.at"
            or any(ord(c) <= 32 or ord(c) == 127 for c in url)):
        raise ValueError("Only official parliamentary HTTPS requests are allowed")


class ParliamentRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def permanent(exc):
    """A 4xx answer will not change on retry; only timeouts and rate limits can."""
    return isinstance(exc, urllib.error.HTTPError) and 400 <= exc.code < 500 and exc.code not in (408, 429)


def check_payload(raw):
    """Return the parsed answer, or raise. HTTP 200 alone proves nothing here.

    The Parliament API answers some wrong filters with HTTP 200 and
    {"errorMsg": ...}, and some wrong paths with an HTML page.
    """
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError("Answer is not JSON (HTML page or cut off); nothing saved") from exc
    if isinstance(data, dict) and data.get("errorMsg"):
        raise ValueError(f"API reports an error despite HTTP success: {data['errorMsg']}")
    return data


def row_count(data):
    """Rows of a filter answer; None when the answer has no row list."""
    if isinstance(data, dict) and isinstance(data.get("rows"), list):
        return len(data["rows"])
    return None


def request_id(url, body):
    """Stable id of one request, so other periods never overwrite each other."""
    text = json.dumps([url, body], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def stored(out_dir, stem):
    """Manifest of a complete earlier download, or None. Damaged files are an error."""
    base = Path(out_dir) / safe_name(stem)
    raw_path, meta_path = Path(f"{base}.raw"), Path(f"{base}.manifest.json")
    if not raw_path.exists() and not meta_path.exists():
        return None
    if not meta_path.exists():
        return None  # interrupted before the manifest was written: fetch again
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if not raw_path.exists() or hashlib.sha256(raw_path.read_bytes()).hexdigest() != meta.get("sha256"):
        raise ValueError(f"{raw_path.name} does not match its manifest; move both files away before fetching again")
    return meta


def print_stored(out_dir, stem, meta):
    base = Path(out_dir) / safe_name(stem)
    print(f"{base}.raw")
    print(f"{base}.manifest.json")
    print(f"unchanged: already fetched at {meta.get('retrieved_at')}; use --refresh for a new version", file=sys.stderr)


def post_json(url, body, timeout, retries):
    check_url(url)
    opener = urllib.request.build_opener(ParliamentRedirect())
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Parliamentary-Research-Skill/2.1",
    }
    last_error = None
    for attempt in range(retries + 1):
        request = urllib.request.Request(url, data=payload, headers=headers, method="POST")
        try:
            with opener.open(request, timeout=timeout) as response:
                return response.read(), dict(response.headers), getattr(response, "status", 200)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
            last_error = exc
            if attempt >= retries or permanent(exc):
                break
            time.sleep(min(2 ** attempt, 8))
    raise RuntimeError(f"request failed after {attempt + 1} attempt(s): {last_error}")


def get_bytes(url, timeout, retries):
    check_url(url)
    opener = urllib.request.build_opener(ParliamentRedirect())
    headers = {
        "Accept": "application/json, text/html, */*",
        "User-Agent": "Parliamentary-Research-Skill/2.1",
    }
    last_error = None
    for attempt in range(retries + 1):
        request = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with opener.open(request, timeout=timeout) as response:
                return response.read(), dict(response.headers), getattr(response, "status", 200)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
            last_error = exc
            if attempt >= retries or permanent(exc):
                break
            time.sleep(min(2 ** attempt, 8))
    raise RuntimeError(f"request failed after {attempt + 1} attempt(s): {last_error}")


def safe_name(text):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text).strip("_") or "response"


def write_result(out_dir, stem, raw, meta):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(raw).hexdigest()
    base = out_dir / safe_name(stem)
    raw_path, meta_path = Path(f"{base}.raw"), Path(f"{base}.manifest.json")
    if raw_path.exists() and meta_path.exists() and hashlib.sha256(raw_path.read_bytes()).hexdigest() != sha:
        # RAW is never overwritten: a changed answer gets its own files.
        base = out_dir / f"{safe_name(stem)}__{sha[:12]}"
        raw_path, meta_path = Path(f"{base}.raw"), Path(f"{base}.manifest.json")
    raw_path.write_bytes(raw)
    meta["sha256"] = sha
    meta["bytes"] = len(raw)
    # The manifest comes last, so an interrupted run is fetched again.
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(str(raw_path))
    print(str(meta_path))


def add_context_args(parser):
    parser.add_argument("--gp")
    parser.add_argument("--year")
    parser.add_argument("--pad")
    parser.add_argument("--date-start")
    parser.add_argument("--date-end")


def cmd_plan(args):
    registry = load_registry(args.registry)
    plan = build_plan(registry, args)
    print(json.dumps(plan, ensure_ascii=False, indent=2))


def cmd_fetch(args):
    registry = load_registry(args.registry)
    plan = build_plan(registry, args)
    if len(plan) != 1:
        raise SystemExit("fetch requires exactly one --id")
    item = plan[0]
    if item["unresolved"]:
        raise SystemExit("unresolved placeholders: " + ", ".join(item["unresolved"]))
    if args.dry_run:
        print(json.dumps(item, ensure_ascii=False, indent=2))
        return
    stem = f"{item['id']}__{request_id(item['url'], item['body'])}"
    earlier = None if args.refresh else stored(args.out_dir, stem)
    if earlier:
        print_stored(args.out_dir, stem, earlier)
        return
    raw, headers, status = post_json(item["url"], item["body"], args.timeout, args.retries)
    data = check_payload(raw)
    rows = row_count(data)
    meta = {
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "registry_version": registry.get("version"),
        "registry_id": item["id"],
        "method": "POST",
        "url": item["url"],
        "body": item["body"],
        "http_status": status,
        "content_type": headers.get("Content-Type"),
        "api_count": data.get("count") if isinstance(data, dict) else None,
        "rows": rows,
    }
    write_result(args.out_dir, stem, raw, meta)
    if rows == 0:
        print("WARNING: 0 rows. This does not prove that nothing exists: check filter values, "
              "period and the note in the registry.", file=sys.stderr)


def cmd_detail(args):
    registry = load_registry(args.registry)
    relative = args.relative_url
    if not relative.startswith("/"):
        raise SystemExit("--relative-url must start with /")
    separator = "&" if "?" in relative else "?"
    url = registry["base_url"].rstrip("/") + relative + separator + "json=TRUE"
    if args.dry_run:
        print(json.dumps({"method": "GET", "url": url}, indent=2))
        return
    stem = f"detail_{safe_name(relative)}"
    earlier = None if args.refresh else stored(args.out_dir, stem)
    if earlier:
        print_stored(args.out_dir, stem, earlier)
        return
    raw, headers, status = get_bytes(url, args.timeout, args.retries)
    check_payload(raw)
    meta = {
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "registry_version": registry.get("version"),
        "method": "GET",
        "url": url,
        "http_status": status,
        "content_type": headers.get("Content-Type"),
    }
    write_result(args.out_dir, stem, raw, meta)


def main():
    parser = argparse.ArgumentParser(description="Plan and execute Austrian Parliament API requests from the skill registry.")
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="Render registry templates without sending requests.")
    plan.add_argument("--registry", required=True)
    plan.add_argument("--id", action="append")
    plan.add_argument("--required-only", action="store_true")
    add_context_args(plan)
    plan.set_defaults(func=cmd_plan)

    fetch = sub.add_parser("fetch", help="Fetch one registry query and save immutable raw bytes plus manifest.")
    fetch.add_argument("--registry", required=True)
    fetch.add_argument("--id", action="append", required=True)
    fetch.add_argument("--required-only", action="store_true")
    add_context_args(fetch)
    fetch.add_argument("--out-dir", required=True)
    fetch.add_argument("--timeout", type=int, default=30)
    fetch.add_argument("--retries", type=int, default=2)
    fetch.add_argument("--dry-run", action="store_true")
    fetch.add_argument("--refresh", action="store_true", help="Ask again even if this request is already stored.")
    fetch.set_defaults(func=cmd_fetch)

    detail = sub.add_parser("detail", help="Fetch a ?json=TRUE detail page for a relative Parliament history URL.")
    detail.add_argument("--registry", required=True)
    detail.add_argument("--relative-url", required=True)
    detail.add_argument("--out-dir", required=True)
    detail.add_argument("--timeout", type=int, default=30)
    detail.add_argument("--retries", type=int, default=2)
    detail.add_argument("--dry-run", action="store_true")
    detail.add_argument("--refresh", action="store_true", help="Ask again even if this request is already stored.")
    detail.set_defaults(func=cmd_detail)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        raise SystemExit(130)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
