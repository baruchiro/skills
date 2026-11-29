#!/usr/bin/env python3
"""Read-only Steimatzky search by title or author. See references/steimatzky.md."""
import html
import re
from urllib.parse import quote_plus
from _search_common import run_cli
from _web_common import WebError, WebReader, check_args, exact_flag, number

HOST = 'www.steimatzky.co.il'
BASE = f'https://{HOST}'


def parse_results(page):
    """Return (cards, total, has_next, empty). Raises on an unrecognised page."""
    parts = re.split(r'(?=<li [^>]*class="product-item[ "])', page)[1:]
    if not parts and 'לא נמצאו תוצאות לחיפוש שלך' in page and 'תוצאות חיפוש עבור' in page:
        return [], 0, False, True
    if not parts:
        raise WebError('Steimatzky results markup not recognised; not an empty result')
    total = re.search(r'class="toolbar-number">\s*(\d+)\s*</span>', page)
    cards = []
    for part in parts:
        part = part.split('</li>', 1)[0]
        pid = re.search(r'data-productid="(\d+)"', part)
        sku = re.search(r'data-product-sku="([^"]+)"', part)
        link = re.search(r'<a href="(https://www\.steimatzky\.co\.il/[^"]+)"[^>]*class="action product_link"[^>]*title="([^"]*)"', part)
        if not (pid and sku and link):
            raise WebError('Steimatzky product card incomplete')
        author = re.search(r'<div class="author">.*?<a[^>]*>([^<]*)</a>', part, re.S)
        formats = []
        if "book-format-price price" in part:
            for m in re.finditer(r'<div class="book-format-price price" data-type="(\w+)"(.*?)(?=<div class="book-format-price price"|$)', part, re.S):
                formats.append(_format(m.group(1), m.group(2)))
        else:
            label = re.search(r'<div class="title"[^>]*>\s*([^<]*?)\s*</div>', part)
            formats.append(_format((label.group(1) if label else 'unknown'), part))
        out = part.count('product_outofstock="true"') > 0
        stock = re.search(r'"dl_dimension20":"(\w+)"', part)
        cards.append({
            'id': pid.group(1), 'sku': sku.group(1),
            'title': html.unescape(link.group(2)).strip(),
            'authors': [html.unescape(a).strip() for a in re.split(r'\s*,\s*', author.group(1)) if a.strip()] if author else [],
            'url': link.group(1), 'is_book': bool(re.search(r'product-is_book "?>\s*1', part)),
            'formats': formats,
            'availability': 'out_of_stock' if out else 'purchase_option_displayed',
            'stock_marker': stock.group(1) if stock else None,
            'online_price_only': True,
        })
    return cards, int(total.group(1)) if total else None, 'class="action primary no_loading next"' in page, False


def _format(label, chunk):
    final = re.search(r'data-price-type="finalPrice"[^>]*>\s*<span class="price">([^<]*)</span>', chunk)
    old = re.search(r'data-price-type="oldPrice"[^>]*>\s*<span class="price">([^<]*)</span>', chunk)
    return {'format': {'print': 'מודפס', 'digital': 'דיגיטלי'}.get(label, label.strip()),
            'price': number(final.group(1)) if final else None, 'old_price': number(old.group(1)) if old else None,
            'currency': 'ILS'}


def search(query, mode='title', max_pages=3, reader=None):
    check_args(query, mode, max_pages)
    reader = reader or WebReader({HOST})
    out = {'search_url': f'{BASE}/catalogsearch/result/?q={quote_plus(query)}', 'pages': 0, 'products': [],
           'complete': False, 'errors': [], 'note': 'Online prices are not valid in branches; no branch stock.'}
    seen, total = set(), None
    for page_no in range(1, max_pages + 1):
        url = out['search_url'] + (f'&p={page_no}' if page_no > 1 else '')
        try:
            cards, total_now, has_next, empty = parse_results(reader.get(url))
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
    raise SystemExit(run_cli('steimatzky', search))
