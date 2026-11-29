#!/usr/bin/env python3
"""Read-only Modan search by title or author. See references/modan.md.

Modan sits behind a Cloudflare bot check. A plain script request is usually
challenged; that is reported as an incomplete, blocked result and is never retried or bypassed.
"""
import html
import re
from urllib.parse import quote, urljoin
from _search_common import run_cli
from _web_common import WebError, WebReader, check_args, exact_flag, number

HOST = 'www.modan.co.il'
BASE = f'https://{HOST}/'
PAGE_SIZE = 50


def parse_results(page):
    """Return (cards, total, empty). Raises on an unrecognised page."""
    total = re.search(r'class="searchCountitems">\((\d+)\)', page)
    parts = re.split(r'<div class="item text-center">', page)[1:]
    if not parts:
        if 'לא נמצאו תוצאות חיפוש' in page:
            return [], 0, True
        raise WebError('Modan results markup not recognised; not an empty result')
    cards = []
    for part in parts:
        pid = re.search(r'id="saleprice(\d+)"', part)
        title = re.search(r'<h2>(.*?)</h2>', part, re.S)
        href = re.search(r'<a href="((?!javascript)[^"]+)" onclick', part)
        if not (pid and title and href):
            raise WebError('Modan product card incomplete')
        sale = re.search(r'id="saleprice\d+">\s*([\d.,]+)', part)
        old = re.search(r'id="oldprice\d+">\s*([\d.,]+)', part)
        author = re.search(r'<div class="firm">(.*?)</div>', part, re.S)
        variant = re.search(r"'variant': '([^']*)'", part)
        isbn = re.search(r"'id': '(\d+)'", part)
        dl_price = re.search(r"'price': '([\d.]+)'", part)
        stock = re.search(r'id="stock%s">\s*(\d*)\s*<' % pid.group(1), part)
        label = re.search(r'class="SaleOnSite">([^<]*)<', part)
        cards.append({
            'id': pid.group(1), 'sku': isbn.group(1) if isbn else None,
            'title': html.unescape(re.sub(r'<[^>]+>', '', title.group(1))).strip(),
            'authors': [html.unescape(re.sub(r'<[^>]+>', '', author.group(1))).strip()] if author and author.group(1).strip() else [],
            'url': urljoin(BASE, html.unescape(href.group(1))),
            'formats': [{'format': variant.group(1) if variant else None,
                         'price': number(sale.group(1)) if sale else None,
                         'old_price': number(old.group(1)) if old else None, 'currency': 'ILS'}],
            'datalayer_price': number(dl_price.group(1)) if dl_price else None,
            'promotion': html.unescape(label.group(1).replace('\xa0', ' ')).strip() if label and label.group(1).strip() else None,
            'availability': 'purchase_option_displayed' if 'לרכישה' in part else 'unknown',
            'stock_marker': stock.group(1) if stock and stock.group(1) else None,
        })
    return cards, int(total.group(1)) if total else None, False


def search(query, mode='title', max_pages=3, reader=None):
    check_args(query, mode, max_pages)
    reader = reader or WebReader({HOST})
    base = f'{BASE}AllResultsfulltext?bskeyword={quote(query)}'
    out = {'search_url': base, 'pages': 0, 'products': [], 'complete': False, 'errors': [],
           'note': 'formats[].price is the listed price; datalayer_price is the page analytics price, which can differ on promoted items. Neither is verified as the price paid. stock_marker is a raw hidden site value, not proof of physical stock.'}
    seen, total = set(), None
    for page_no in range(1, max_pages + 1):
        try:
            cards, total_now, empty = parse_results(reader.get(base + (f'&bscrp={page_no}' if page_no > 1 else '')))
        except Exception as exc:
            out['errors'].append(f'{type(exc).__name__}: {exc}')
            return _finish(out, total)
        out['pages'] += 1
        total = total_now if total_now is not None else total
        if empty:
            out['complete'] = True
            return _finish(out, 0)
        for card in cards:
            if card['id'] not in seen:
                seen.add(card['id'])
                card['exact_match'] = exact_flag(card, query, mode)
                out['products'].append(card)
        if len(cards) < PAGE_SIZE or (total is not None and len(seen) >= total):
            out['complete'] = total is None or len(seen) >= total
            if not out['complete']:
                out['errors'].append('Fewer distinct products than the declared total')
            return _finish(out, total)
    out['errors'].append(f'Stopped at the page cap ({max_pages}); more results exist')
    return _finish(out, total)


def _finish(out, total):
    out['total'] = total
    out['count'] = len(out['products'])
    return out


if __name__ == '__main__':
    raise SystemExit(run_cli('modan', search))
