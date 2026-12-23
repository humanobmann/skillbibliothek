#!/usr/bin/env python3
"""Render a local HTML file to PDF using Playwright or WeasyPrint.

Usage:
  python render_html_to_pdf.py input.html output.pdf

The page may only use local files. References to the network are blocked and
reported, because a missing font or image changes the layout unnoticed. Keep
font licensing and embedding decisions in the project files.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

LOCAL_SCHEMES = ("file:", "data:", "about:", "blob:")


def is_local(url: str) -> bool:
    # Windows paths such as C:\\... reach WeasyPrint only as file: URLs.
    return url.lower().startswith(LOCAL_SCHEMES)


def render_with_playwright(src: pathlib.Path, dst: pathlib.Path, blocked: list[str]) -> bool:
    """Return False if Playwright is not installed. Rendering errors are raised."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return False

    def guard(route) -> None:
        if is_local(route.request.url):
            route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1200, "height": 1600})
            page.route("**/*", guard)
            page.goto(src.resolve().as_uri(), wait_until="networkidle")
            page.pdf(
                path=str(dst),
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            )
        finally:
            browser.close()
    return True


def render_with_weasyprint(src: pathlib.Path, dst: pathlib.Path, blocked: list[str]) -> bool:
    """Return False if WeasyPrint is not installed. Rendering errors are raised."""
    try:
        import weasyprint  # type: ignore
    except (ImportError, OSError):  # OSError: system libraries are missing
        return False

    def check(url: str) -> None:
        if not is_local(url):
            blocked.append(url)
            raise ValueError("network access is blocked")

    if hasattr(weasyprint, "URLFetcher"):  # current versions; the function below is gone there

        class LocalFetcher(weasyprint.URLFetcher):
            def fetch(self, url, headers=None):
                check(url)
                return super().fetch(url, headers)

        fetcher = LocalFetcher()
    else:

        def fetcher(url: str, *args, **kwargs):
            check(url)
            return weasyprint.default_url_fetcher(url, *args, **kwargs)

    weasyprint.HTML(filename=str(src), url_fetcher=fetcher).write_pdf(str(dst))
    return True


RENDERERS = (("playwright", render_with_playwright), ("weasyprint", render_with_weasyprint))


def render(src: pathlib.Path, dst: pathlib.Path) -> tuple[str | None, list[str], list[str]]:
    """Render to a temporary file first, so a failure never damages an existing PDF."""
    problems: list[str] = []
    temporary = dst.with_name(f".{dst.name}.{os.getpid()}.tmp.pdf")
    for name, renderer in RENDERERS:
        blocked: list[str] = []
        try:
            if not renderer(src, temporary, blocked):
                continue
            with temporary.open("rb") as handle:
                if handle.read(5) != b"%PDF-":
                    raise RuntimeError("renderer did not write a pdf")
            os.replace(temporary, dst)
            return name, sorted(set(blocked)), problems
        except Exception as exc:  # the next renderer may still work; the reason is reported
            problems.append(f"{name}: {str(exc).strip() or type(exc).__name__}")
        finally:
            temporary.unlink(missing_ok=True)
    return None, [], problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input_html")
    parser.add_argument("output_pdf")
    args = parser.parse_args()

    src = pathlib.Path(args.input_html)
    dst = pathlib.Path(args.output_pdf)
    if not src.is_file():
        print(f"input html not found: {src}", file=sys.stderr)
        return 2
    if src.resolve() == dst.resolve():
        print("output must not replace the input file", file=sys.stderr)
        return 2
    dst.parent.mkdir(parents=True, exist_ok=True)

    name, blocked, problems = render(src, dst)
    for problem in problems:
        print(f"renderer failed: {problem}", file=sys.stderr)
    if name:
        for url in blocked:
            print(f"WARNING: network reference blocked, use a local file: {url}", file=sys.stderr)
        print(f"wrote {dst} with {name}")
        return 0
    if problems:
        return 1
    print(
        "no supported html-to-pdf renderer found. install/use playwright or weasyprint, "
        "or export via the host pdf/slides/docx workflow.",
        file=sys.stderr,
    )
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
