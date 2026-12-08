#!/usr/bin/env python3
"""Read-only ybook.co.il (Yedioth Books) search by title or author. See references/ybook.md.

Title mode reads the store search page. Author mode reads the catalog filtered by the
exact author name (the store calls it the vendor). The store sits behind a Cloudflare
check that can challenge a plain script; that is reported as incomplete and never bypassed.
"""
import html
import json
import re
from urllib.parse import quote, urljoin
from _search_common import run_cli
from _web_common import WebError, WebReader, check_args, exact_flag, number

HOST = 'ybook.co.il'
BASE = f'https://{HOST}/'
VERIFY_LIMIT = 5


def _text(fragment):
    return html.unescape(re.sub(r'<[^>]+>', '', fragment)).strip()


def parse_cards(page):
    """Return the product cards of a search or catalog page. Raises on unknown markup."""
    parts = re.split(r'<li\s+class="grid__item', page)[1:]
    cards = []
    for part in parts:
        pid = re.search(r'href="(?:/collections/all)?/products/(\d+)', part)
        title = re.search(r'card__heading h5[^>]*>\s*<a[^>]*>(.*?)</a>', part, re.S)
        if not (pid and title and 'price-item' in part):
            raise WebError('ybook product card not recognised')
        author = re.search(r'ספק:</span>\s*<div[^>]*>(.*?)</div>', part, re.S)
        sale = re.search(r'price-item--sale[^>]*>([^<]*)<', part)
        regular = re.search(r'price-item--regular[^>]*>([^<]*)<', part)
        struck = re.search(r'<s class="price-item price-item--regular">([^<]*)<', part)
        price = number(sale.group(1)) if sale else number(regular.group(1)) if regular else None
        cards.append({
            'id': pid.group(1),
            'title': _text(title.group(1)),
            'authors': [_text(author.group(1))] if author and _text(author.group(1)) else [],
            'url': urljoin(BASE, f'/products/{pid.group(1)}'),
            'formats': [{'format': None, 'price': price,
                         'old_price': number(struck.group(1)) if struck else None, 'currency': 'ILS'}],
            'on_sale': bool(sale),
            'availability': 'unknown',
        })
    return cards


def has_next(page, current):
    return any(int(n) > current for n in re.findall(r'[?&;]page=(\d+)', page))


def parse_product(page):
    """Read the Product JSON-LD block of a main product page."""
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get('@type') == 'Product':
            offers = data.get('offers') or []
            offers = offers if isinstance(offers, list) else [offers]
            offer = offers[0] if offers else {}
            brand = data.get('brand') or {}
            return {'author': brand.get('name') if isinstance(brand, dict) else None,
                    'price': number(str(offer.get('price'))) if offer.get('price') is not None else None,
                    'availability': (offer.get('availability') or '').rsplit('/', 1)[-1] or None}
    raise WebError('ybook product data not found')


def verify(card, reader):
    info = parse_product(reader.get(card['url']))
    card['availability'] = info['availability'] or 'unknown'
    card['product_page_price'] = info['price']
    if info['author'] and not card['authors']:
        card['authors'] = [info['author']]


def search(query, mode='title', max_pages=3, reader=None):
    check_args(query, mode, max_pages)
    reader = reader or WebReader({HOST, 'www.' + HOST})
    if mode == 'title':
        base = f'{BASE}search?q={quote(query)}&type=product'
    else:
        base = f'{BASE}collections/all?filter.p.vendor={quote(query)}'
    out = {'search_url': base, 'pages': 0, 'products': [], 'complete': False, 'errors': [],
           'note': ('Title search is fuzzy: the store returns near matches and even unrelated books, so use exact_match. '
                    'Author mode matches the exact author name only. Prices are the listed price on the result card '
                    '(old_price is the crossed-out one); the product page price is checked for exact matches. '
                    'Availability comes from the product page only; results not verified say unknown.')}
    seen = set()
    for page_no in range(1, max_pages + 1):
        try:
            page = reader.get(base + (f'&page={page_no}' if page_no > 1 else ''))
            cards = parse_cards(page)
        except Exception as exc:
            out['errors'].append(f'{type(exc).__name__}: {exc}')
            return _finish(out)
        out['pages'] += 1
        if not cards:
            if mode == 'author' and page_no == 1:
                out['errors'].append('No book has exactly this author name in the store catalog; '
                                     'try the title search or another spelling. This is not proof of absence.')
            else:
                out['complete'] = page_no > 1
            return _finish(out)
        for card in cards:
            if card['id'] not in seen:
                seen.add(card['id'])
                card['exact_match'] = exact_flag(card, query, mode)
                out['products'].append(card)
        if not has_next(page, page_no):
            out['complete'] = True
            break
    else:
        out['errors'].append(f'Stopped at the page cap ({max_pages}); more results exist')
    if mode == 'title' and out['products']:
        for card in [c for c in out['products'] if c['exact_match']][:VERIFY_LIMIT]:
            try:
                verify(card, reader)
            except Exception as exc:
                out['errors'].append(f'Product {card["id"]} not verified: {type(exc).__name__}: {exc}')
                out['complete'] = False
    return _finish(out)


def _finish(out):
    out['count'] = len(out['products'])
    return out


if __name__ == '__main__':
    raise SystemExit(run_cli('ybook', search))
