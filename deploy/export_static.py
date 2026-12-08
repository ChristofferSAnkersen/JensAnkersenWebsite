"""Crawl the running site and save every page as static HTML.

Usage: python3 export_static.py <base-url> <out-dir>

Starts at "/", follows every internal link without a file extension,
and writes each page to <out-dir>/<path>/index.html ("/" -> index.html).
Also saves /Home/PageNotFound as 404.html. Fails if any page is not 200.
"""
import os
import posixpath
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def page_path(href, base_netloc):
    """Return the normalised site path for an internal page link, else None."""
    parts = urllib.parse.urlsplit(href)
    if parts.scheme not in ("", "http", "https") or (parts.netloc and parts.netloc != base_netloc):
        return None
    path = parts.path
    if not path.startswith("/"):
        return None
    path = posixpath.normpath(path)
    if posixpath.splitext(path)[1]:  # a file such as .css or .png, not a page
        return None
    return path


def fetch(url):
    try:
        with urllib.request.urlopen(url) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


def main():
    base, out = sys.argv[1].rstrip("/"), sys.argv[2]
    netloc = urllib.parse.urlsplit(base).netloc
    seen, queue = {"/"}, ["/"]
    while queue:
        path = queue.pop(0)
        status, body = fetch(base + path)
        if status != 200:
            sys.exit(f"{path} returned HTTP {status} (linked from an exported page)")
        target = os.path.join(out, path.lstrip("/"), "index.html")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(body)
        print(f"saved {path}")
        parser = LinkParser()
        parser.feed(body.decode("utf-8"))
        for href in parser.links:
            link = page_path(href, netloc)
            if link and link not in seen:
                seen.add(link)
                queue.append(link)

    status, body = fetch(base + "/Home/PageNotFound")
    with open(os.path.join(out, "404.html"), "wb") as f:
        f.write(body)
    print(f"saved 404.html, {len(seen)} pages in total")


if __name__ == "__main__":
    main()
