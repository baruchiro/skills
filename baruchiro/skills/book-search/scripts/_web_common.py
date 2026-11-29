#!/usr/bin/env python3
"""Read-only browsing helper for the store search scripts. Standard library only.

One search per user request, behaving like a person browsing: sequential
requests, at least two seconds apart, a normal browser user agent, no cookies,
no logins, no retries. robots.txt is not consulted by these scripts (the owner
decided they act for a person browsing, not as a crawler); see references/site-limits.md.
A bot-protection challenge or an access error stops the run and is reported as
an incomplete result. Nothing here tries to get past a challenge.
"""
import json
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/124.0 Safari/537.36')
MAX_BYTES = 8_000_000
CHALLENGE_MARKERS = ('Just a moment...', 'cf-chl', 'challenge-platform', 'Attention Required')


class WebError(ValueError):
    pass


class BlockedError(WebError):
    """Bot protection, access denial or rate limiting. Never retried or bypassed."""


def encode_url(url):
    p = urlparse(url)
    return p._replace(path=quote(p.path, safe='/%'), query=quote(p.query, safe='=&%+')).geturl()


class _SameHostRedirect(HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlparse(newurl).hostname not in self.hosts or urlparse(newurl).scheme != 'https':
            raise WebError('Redirect to an unapproved host refused')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class WebReader:
    """Sequential GET/POST for a fixed set of hosts; no retries, bounded size."""

    def __init__(self, hosts, opener=None, clock=time.monotonic, sleep=time.sleep, delay=2.0):
        self.hosts = set(hosts)
        self.opener = opener or build_opener(_SameHostRedirect(self.hosts))
        self.clock, self.sleep, self.delay = clock, sleep, delay
        self.last = None
        self.requests = 0

    def _check(self, url):
        p = urlparse(url)
        if p.scheme != 'https' or p.hostname not in self.hosts or p.username or p.password or p.port not in (None, 443):
            raise WebError('Unapproved URL')

    def _send(self, request):
        if self.last is not None:
            wait = self.delay - (self.clock() - self.last)
            if wait > 0:
                self.sleep(wait)
        self.last = self.clock()
        self.requests += 1
        try:
            with self.opener.open(request, timeout=30) as response:
                self._check(response.geturl())
                data = response.read(MAX_BYTES + 1)
        except HTTPError as exc:
            body = exc.read(4000).decode('utf-8', 'replace') if hasattr(exc, 'read') else ''
            kind = 'bot-protection challenge' if any(m in body for m in CHALLENGE_MARKERS) else 'access error'
            if exc.code in (401, 403, 429, 503):
                raise BlockedError(f'HTTP {exc.code} {kind}; stopped without retry or bypass') from None
            raise WebError(f'HTTP {exc.code}') from None
        if len(data) > MAX_BYTES:
            raise WebError('Response exceeds 8 MB limit')
        text = data.decode('utf-8', 'replace')
        if any(m in text[:6000] for m in CHALLENGE_MARKERS) and '<title>Just a moment' in text[:6000]:
            raise BlockedError('Bot-protection challenge page; stopped without retry or bypass')
        return text

    def get(self, url):
        url = encode_url(url)
        self._check(url)
        return self._send(Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,application/json;q=0.9,*/*;q=0.8',
                                                'Accept-Language': 'he,en;q=0.8'}))

    def post_json(self, url, payload, referer=None):
        url = encode_url(url)
        self._check(url)
        origin = f'https://{urlparse(url).hostname}'
        headers = {'User-Agent': UA, 'Content-Type': 'application/json', 'Accept': 'application/json',
                   'Accept-Language': 'he,en;q=0.8', 'Origin': origin, 'Referer': referer or origin + '/'}
        return self._send(Request(url, data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                                  headers=headers, method='POST'))


def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKC', value or '').casefold() if c.isalnum())


def exact_flag(item, query, mode):
    fields = [item.get('title', '')] if mode == 'title' else item.get('authors', [])
    return any(normalized(s) == normalized(query) for s in fields)


def check_args(query, mode, max_pages):
    if mode not in ('title', 'author'):
        raise ValueError('Unknown title/author mode')
    if not query.strip() or len(query) > 100 or not 1 <= max_pages <= 10:
        raise ValueError('Query must be 1-100 characters; max-pages must be 1-10')


def number(text):
    import re
    m = re.search(r'\d+(?:\.\d+)?', (text or '').replace(',', ''))
    return float(m.group(0)) if m else None
