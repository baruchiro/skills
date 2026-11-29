#!/usr/bin/env python3
"""Read-only Tzomet Sfarim (Booknet) search by title or author. See references/tzomet.md."""
import html
import re
from urllib.parse import quote, urljoin
from _search_common import run_cli
from _web_common import WebError, WebReader, check_args, exact_flag, number

HOST = 'www.booknet.co.il'
BASE = f'https://{HOST}'
SEARCH = BASE + '/' + quote('חיפוש')


def parse_results(page):
    """Return (cards, total, has_next, empty). Raises on an unrecognised page."""
    total = re.search(r'class="products-count">\s*(\d+)\s*מוצרים נמצאו', page)
    parts = re.split(r'(?=<div class="products product-cube[^"]*" data-prodID=")', page)[1:]
    if not parts:
        if re.search(r'class="products-count">\s*0\s*מוצרים', page) or ('לא נמצאו' in page and 'תוצאות חיפוש' in page and total is None):
            return [], 0, False, True
        raise WebError('Booknet results markup not recognised; not an empty result')
    cards = []
    for part in parts:
        head = re.match(r'<div class="products product-cube[^"]*" data-prodID="(\d+)"\s+data-statusid="(\d*)"[^>]*?data-fullName="([^"]*)"(?:\s+data-manufacturer="([^"]*)")?', part, re.S)
        href = re.search(r'<a href="(/[^"]+)">\s*<div class="productImage">', part)
        if not (head and href):
            raise WebError('Booknet product card incomplete')
        authors = [html.unescape(a).strip() for a in re.findall(r"class='book-below-title product-author'>([^<]*)</a>", part)]
        label = re.search(r"class='sr-only'>\s*מחיר מכירה\s*([^<]*)</span>\s*<ins>([^<]*)</ins>", part)
        old = re.search(r'<(?:del|s|strike)[^>]*>([^<]*)</(?:del|s|strike)>', part)
        cards.append({
            'id': head.group(1), 'title': html.unescape(head.group(3)).strip(),
            'authors': authors, 'publisher': html.unescape(head.group(4) or '').strip() or None,
            'url': urljoin(BASE, href.group(1)),
            'formats': [{'format': (label.group(1).strip() if label else None) or None,
                         'price': number(label.group(2)) if label else None,
                         'old_price': number(old.group(1)) if old else None, 'currency': 'ILS'}],
            'availability': 'unknown', 'status_id': head.group(2) or None,
        })
    has_next = bool(re.search(r'<a href="[^"]*(?:\?|&|&amp;)page=\d+"[^>]*class="left"', page))
    return cards, int(total.group(1)) if total else None, has_next, False


def search(query, mode='title', max_pages=3, reader=None):
    check_args(query, mode, max_pages)
    reader = reader or WebReader({HOST})
    base = f'{SEARCH}?q={quote(query)}'
    out = {'search_url': base, 'pages': 0, 'products': [], 'complete': False, 'errors': [],
           'note': 'Result lists can include non-book items. Card status ids are reported raw; stock is not established.'}
    seen, total = set(), None
    for page_no in range(1, max_pages + 1):
        try:
            cards, total_now, has_next, empty = parse_results(reader.get(base + (f'&page={page_no}' if page_no > 1 else '')))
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
        if not has_next or (total is not None and len(seen) >= total):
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
    raise SystemExit(run_cli('tzomet', search))
