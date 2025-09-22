#!/usr/bin/env python3
"""Simple webpage text extractor.

Usage:
  scripts/extract_text.py --url <URL> [--out-dir OUT] [--json]
  scripts/extract_text.py --file urls.txt [--out-dir OUT] [--json]

The script fetches each page and extracts visible text using BeautifulSoup.
For JS-heavy pages consider using Playwright (not enabled by default).
"""
import argparse
import json
import os
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup


def extract_visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup(["script", "style", "noscript"]):
        script.extract()
    text = soup.get_text(separator="\n")
    # collapse and strip
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def fetch(url: str, timeout: int = 15) -> str:
    headers = {"User-Agent": "python-website-text-extractor/1.0"}
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def run(args):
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
            html = fetch(url)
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
    p = argparse.ArgumentParser(description="Extract visible text from webpages")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="Single URL to fetch")
    group.add_argument("--file", help="File containing URLs, one per line")
    p.add_argument("--out-dir", help="Directory to write text files or JSON")
    p.add_argument("--json", action="store_true", help="Output combined JSON")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(args)
