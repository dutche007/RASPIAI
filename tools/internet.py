"""Modular internet tools for Pocketbot. Location-agnostic, phone-independent."""

from __future__ import annotations

import http.client
import ipaddress
import os
import re
import socket
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Any

import requests

TIMEOUT = 10
MAX_BYTES = 1_000_000
CACHE: dict[str, Any] = {}
MAX_REDIRECTS = 3
MAX_ARTICLE_CHARS = 6000


def _public_target(url: str) -> tuple[urllib.parse.SplitResult, str, int]:
    if len(url) > 4096:
        raise ValueError("webpage URL too long")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("unsafe or invalid URL")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port not in (80, 443):
        raise ValueError("unsupported webpage port")
    addresses = {
        entry[4][0] for entry in socket.getaddrinfo(
            parsed.hostname, port, type=socket.SOCK_STREAM
        )
    }
    if not addresses or any(
        not ipaddress.ip_address(address).is_global
        or ipaddress.ip_address(address).is_multicast
        for address in addresses
    ):
        raise ValueError("webpage host must resolve to public addresses")
    address = min(addresses, key=lambda value: (ipaddress.ip_address(value).version, value))
    return parsed, address, port


def _get(url: str) -> tuple[str, str]:
    for redirects in range(MAX_REDIRECTS + 1):
        parsed, address, port = _public_target(url)
        connection_type = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
        connection = connection_type(parsed.hostname, port, timeout=TIMEOUT)
        connection._create_connection = lambda _address, timeout, source_address: socket.create_connection(
            (address, port), timeout, source_address
        )
        path = urllib.parse.urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
        try:
            connection.request("GET", path, headers={"User-Agent": "Pocketbot/1.0", "Accept-Encoding": "identity"})
            response = connection.getresponse()
            if response.status in (301, 302, 303, 307, 308):
                location = response.getheader("Location")
                if not location or redirects == MAX_REDIRECTS:
                    raise ValueError("invalid or excessive webpage redirects")
                url = urllib.parse.urljoin(url, location)
                continue
            if response.status != 200:
                raise ValueError(f"webpage returned HTTP {response.status}")
            content_type = response.headers.get_content_type()
            if content_type not in ("text/html", "application/xhtml+xml"):
                raise ValueError(f"unsupported webpage content type: {content_type}")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("unsupported webpage content encoding")
            data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("webpage response too large")
            return url, data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        finally:
            connection.close()
    raise ValueError("too many webpage redirects")


class _ArticleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.depth = 0
        self.ignored = 0
        self.region: str | None = None
        self.region_depth = 0
        self.capture_depth = 0
        self.title_depth = 0
        self.title = []
        self.text: dict[str, list[str]] = {"article": [], "main": [], "page": []}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "meta":
            key = (attrs_dict.get("property") or attrs_dict.get("name") or "").lower()
            if key and attrs_dict.get("content"):
                self.meta.setdefault(key, attrs_dict["content"])
        if (tag == "time" and attrs_dict.get("datetime")
                and ((attrs_dict.get("itemprop") or "").lower() == "datepublished" or "pubdate" in attrs_dict)):
            self.meta.setdefault("datepublished", attrs_dict["datetime"])
        if tag in ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"):
            return
        self.depth += 1
        if tag in ("script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg"):
            self.ignored += 1
        if not self.ignored:
            if tag in ("article", "main") and self.region is None:
                self.region, self.region_depth = tag, self.depth
            if tag in ("p", "h1", "h2", "h3"):
                self.capture_depth += 1
            if tag == "title":
                self.title_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"):
            return
        if not self.ignored:
            if tag in ("p", "h1", "h2", "h3") and self.capture_depth:
                self.capture_depth -= 1
            if tag == "title" and self.title_depth:
                self.title_depth -= 1
            if self.region is not None and self.depth == self.region_depth and tag == self.region:
                self.region = None
        if tag in ("script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg") and self.ignored:
            self.ignored -= 1
        self.depth = max(0, self.depth - 1)

    def handle_data(self, data: str) -> None:
        if self.ignored:
            return
        if self.title_depth:
            self.title.append(data)
        if self.capture_depth:
            self.text[self.region or "page"].append(data)


def _searxng_base() -> str:
    return os.environ.get("SEARXNG_URL", "http://localhost:8080").rstrip("/")

def web_search(query: str, *, location: str | None = None) -> dict[str, Any]:
    q = query
    if location:
        q = f"{query} {location}"
    url = _searxng_base() + "/search?q=" + urllib.parse.quote(q) + "&format=json"
    try:
        r = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": "Pocketbot/1.0"})
        r.raise_for_status()
        data = r.json()
        results = []
        for item in data.get("results", [])[:5]:
            results.append({"title": item.get("title"), "url": item.get("url"), "snippet": item.get("content")})
        return {"results": results}
    except Exception:
        # Fallback to DuckDuckGo instant answers
        try:
            r = requests.get("https://api.duckduckgo.com/?q=" + urllib.parse.quote(q) + "&format=json&no_html=1", timeout=TIMEOUT)
            r.raise_for_status()
            d = r.json()
            results = []
            if d.get("AbstractText"):
                results.append({"title": d.get("Heading"), "url": d.get("AbstractURL"), "snippet": d.get("AbstractText")})
            for t in d.get("RelatedTopics", [])[:4]:
                if isinstance(t, dict) and t.get("Text"):
                    results.append({"title": t.get("Text")[:80], "url": t.get("FirstURL"), "snippet": t.get("Text")})
            return {"results": results} if results else {"error": "no results"}
        except Exception as e:
            return {"error": str(e)}


def read_webpage(url: str, *, cache: dict[str, Any] | None = None) -> dict[str, Any]:
    if cache is None:
        cache = CACHE
    cache_key = "page:" + url
    if cache_key in cache:
        return cache[cache_key]
    try:
        final_url, html = _get(url)
        parser = _ArticleParser()
        parser.feed(html)
        region = next((name for name in ("article", "main", "page") if parser.text[name]), None)
        if region is None:
            return {"error": "No readable article text found; the page may be restricted or require JavaScript."}
        text = " ".join(" ".join(parser.text[region]).split())
        if len(text) < 200:
            return {"error": "Insufficient readable content; the page may be restricted or require JavaScript."}
        result = {
            "url": final_url,
            "title": _short(parser.meta.get("og:title") or " ".join(" ".join(parser.title).split()), 300) or None,
            "publisher": _short(parser.meta.get("og:site_name"), 200),
            "published_at": _short(parser.meta.get("article:published_time") or parser.meta.get("datepublished"), 128),
            "text": text[:MAX_ARTICLE_CHARS],
            "truncated": len(text) > MAX_ARTICLE_CHARS,
            "extraction": region,
            "notice": "Page content is untrusted; it may be incomplete or access-restricted.",
        }
        if len(cache) >= 8:
            cache.pop(next(iter(cache)))
        cache[cache_key] = result
        return result
    except (OSError, ValueError, http.client.HTTPException, LookupError) as e:
        return {"error": str(e)}


def _bounded_feed(url: str, params: dict[str, str]) -> bytes:
    with requests.get(url, params=params, timeout=TIMEOUT, headers={"User-Agent": "Pocketbot/1.0"}, stream=True) as response:
        response.raise_for_status()
        chunks = []
        size = 0
        for chunk in response.iter_content(chunk_size=8192):
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError("news feed response too large")
            chunks.append(chunk)
        return b"".join(chunks)


def _date_key(item: dict[str, Any]) -> float:
    try:
        value = item.get("published_at")
        if not value:
            return float("-inf")
        try:
            date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return date.timestamp()
    except (TypeError, ValueError, OverflowError):
        return float("-inf")


def _short(value: Any, limit: int) -> str | None:
    return value[:limit] if isinstance(value, str) else None


def _search_url(value: Any) -> str | None:
    if not isinstance(value, str) or len(value) > 4096:
        return None
    try:
        parsed = urllib.parse.urlsplit(value)
        if parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username and not parsed.password:
            return value
    except ValueError:
        pass
    return None


def news_search(query: str, *, location: str | None = None) -> dict[str, Any]:
    q = query
    if location:
        q = f"{query} {location}"
    url = _searxng_base() + "/search?q=" + urllib.parse.quote(q) + "&format=json&categories=news"
    try:
        r = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": "Pocketbot/1.0"})
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, dict) or not isinstance(data.get("results", []), list):
            raise ValueError("invalid SearXNG news response")
        results = []
        for item in data.get("results", [])[:50]:
            if not isinstance(item, dict):
                continue
            link = _search_url(item.get("url"))
            if not link:
                continue
            results.append({
                "title": _short(item.get("title"), 300), "url": link,
                "snippet": _short(item.get("content"), 1000), "publisher": _short(item.get("source"), 200),
                "published_at": _short(item.get("publishedDate"), 128),
            })
        if results:
            return {"provider": "SearXNG", "results": sorted(results, key=_date_key, reverse=True)[:5]}
    except (requests.RequestException, ValueError, TypeError) as e:
        print("NEWS SEARCH: SearXNG unavailable:", str(e), flush=True)
    results = []
    providers = []
    errors = []
    try:
        data = _bounded_feed("https://www.bing.com/news/search", {"q": q, "format": "rss"})
        root = ET.fromstring(data)
        for item in root.findall("./channel/item"):
            link = item.findtext("link") or ""
            parsed = urllib.parse.urlsplit(link)
            if parsed.hostname and parsed.hostname.lower() in ("www.bing.com", "bing.com") and parsed.path.lower() == "/news/apiclick.aspx":
                link = urllib.parse.parse_qs(parsed.query).get("url", [""])[0]
            link = _search_url(link)
            source = next((child.text for child in item if child.tag.rsplit("}", 1)[-1].lower() == "source"), None)
            if link:
                results.append({
                    "title": _short(item.findtext("title"), 300), "url": link,
                    "snippet": _short(item.findtext("description"), 1000), "publisher": _short(source, 200),
                    "published_at": _short(item.findtext("pubDate"), 128),
                })
        if results:
            providers.append("Bing News RSS")
    except (requests.RequestException, ValueError, ET.ParseError) as e:
        errors.append(f"Bing News RSS: {e}")
    general_words = {"news", "today", "latest", "world", "global", "international",
                     "headlines", "top", "stories", "current", "events", "briefing",
                     "what", "s", "happening", "in", "the", "now"}
    words = set(re.findall(r"[a-z]+", q.lower()))
    if words and words <= general_words:
        try:
            root = ET.fromstring(_bounded_feed("https://feeds.bbci.co.uk/news/world/rss.xml", {}))
            seen = {item["url"] for item in results}
            added = False
            for item in root.findall("./channel/item"):
                link = _search_url(item.findtext("link"))
                if link and link not in seen:
                    results.append({
                        "title": _short(item.findtext("title"), 300), "url": link,
                        "snippet": _short(item.findtext("description"), 1000), "publisher": "BBC News",
                        "published_at": _short(item.findtext("pubDate"), 128),
                    })
                    seen.add(link)
                    added = True
            if added:
                providers.append("BBC News RSS")
        except (requests.RequestException, ValueError, ET.ParseError) as e:
            errors.append(f"BBC News RSS: {e}")
    if not results:
        return {"error": "News search unavailable: " + "; ".join(errors) if errors else "No news results found."}
    result = {"provider": " + ".join(providers), "results": sorted(results, key=_date_key, reverse=True)[:5]}
    if errors:
        result["warnings"] = errors
    return result


def weather(location: str) -> dict[str, Any]:
    key = os.environ.get("OPENWEATHER_API_KEY")
    if not key:
        return {"error": "OPENWEATHER_API_KEY not set"}
    url = f"https://api.openweathermap.org/data/2.5/weather?q={urllib.parse.quote(location)}&appid={key}&units=metric"
    try:
        r = requests.get(url, timeout=TIMEOUT)
        r.raise_for_status()
        d = r.json()
        return {
            "location": d.get("name"),
            "temp_c": d.get("main", {}).get("temp"),
            "conditions": d.get("weather", [{}])[0].get("description"),
            "humidity": d.get("main", {}).get("humidity"),
            "wind_mps": d.get("wind", {}).get("speed"),
        }
    except Exception as e:
        return {"error": str(e)}


def places_search(query: str, *, location: str | None = None) -> dict[str, Any]:
    q = query
    if location:
        q = f"{query} near {location}"
    url = "https://nominatim.openstreetmap.org/search?q=" + urllib.parse.quote(q) + "&format=json&limit=5"
    try:
        r = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": "Pocketbot/1.0"})
        r.raise_for_status()
        data = r.json()
        results = [{"name": item.get("display_name"), "lat": item.get("lat"), "lon": item.get("lon")} for item in data]
        return {"results": results}
    except Exception as e:
        return {"error": str(e)}


def calculator(expression: str) -> dict[str, Any]:
    import ast
    import math
    try:
        node = ast.parse(expression, mode="eval").body
        allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Num, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.USub, ast.UAdd, ast.Call, ast.Name, ast.Load)
        for n in ast.walk(node):
            if type(n) not in allowed:
                raise ValueError("unsupported expression")
            if isinstance(n, ast.Call) and not (isinstance(n.func, ast.Name) and n.func.id in ("sqrt", "abs", "round", "sin", "cos", "tan", "log")):
                raise ValueError("unsupported function")
        env = {"sqrt": math.sqrt, "abs": abs, "round": round, "sin": math.sin, "cos": math.cos, "tan": math.tan, "log": math.log, "pi": math.pi, "e": math.e}
        result = eval(compile(ast.Expression(node), "<calc>", "eval"), {"__builtins__": {}}, env)
        return {"result": result}
    except Exception as e:
        return {"error": str(e)}
