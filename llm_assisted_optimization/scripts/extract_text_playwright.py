#!/usr/bin/env python3
"""Extractor using Playwright for JS-rendered pages.

This is optional and requires `playwright` and browser installation:
  pip install playwright
  playwright install

Usage:
  scripts/extract_text_playwright.py --url <URL>
  scripts/extract_text_playwright.py --file urls.txt --out-dir out
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright
from bs4 import BeautifulSoup


def extract_visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup(["script", "style", "noscript"]):
        script.extract()
    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


async def fetch_page(url: str, timeout: int = 30000) -> str:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle", timeout=timeout)
        content = await page.content()
        await browser.close()
        return content


async def main_async(args):
    urls = []
    if args.url:
        urls.append(args.url)
    if args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"URL file not found: {args.file}", file=sys.stderr)
            sys.exit(2)
        with p.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    urls.append(line)

    if not urls:
        print("No URLs provided", file=sys.stderr)
        sys.exit(2)

    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for i, url in enumerate(urls, start=1):
        try:
            html = await fetch_page(url)
            text = extract_visible_text(html)
        except Exception as e:
            print(f"Failed to fetch {url}: {e}", file=sys.stderr)
            text = ""
        if args.json:
            results.append({"url": url, "text": text})
        else:
            if out_dir:
                fname = out_dir / f"{i}.txt"
                with fname.open("w", encoding="utf-8") as fh:
                    fh.write(text)
            else:
                sep = "\n" + ("=" * 80) + "\n"
                print(sep)
                print(f"URL: {url}\n")
                print(text)

    if args.json:
        if out_dir:
            out_path = out_dir / "results.json"
            with out_path.open("w", encoding="utf-8") as fh:
                json.dump(results, fh, ensure_ascii=False, indent=2)
            print(f"Wrote JSON results to {out_path}")
        else:
            print(json.dumps(results, ensure_ascii=False, indent=2))


def parse_args():
    p = argparse.ArgumentParser(description="Extract visible text from webpages using Playwright")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="Single URL to fetch")
    group.add_argument("--file", help="File containing URLs, one per line")
    p.add_argument("--out-dir", help="Directory to write text files or JSON")
    p.add_argument("--json", action="store_true", help="Output combined JSON")
    return p.parse_args()


def main():
    args = parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
