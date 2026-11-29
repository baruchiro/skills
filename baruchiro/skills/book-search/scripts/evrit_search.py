#!/usr/bin/env python3
"""Read-only e-vrit search by title or author. See references/evrit.md.

Candidates come from the same suggestion call the site's own search box makes
(POST /api/search). Price and availability come from each main product page's
JSON-LD, read with the existing verifier. Only the first --max-pages candidates
get a product-page read; the rest are marked detail=not_fetched.
"""
import re
from urllib.parse import quote, urlparse
from _search_common import run_cli
from _web_common import WebError, WebReader, check_args, exact_flag
from evrit_verify import (fetch, extract_json_ld, find_book_json_ld, parse_product_page,
                          parse_author_page, search_via_ddg)


HOST = 'www.e-vrit.co.il'
BASE = f'https://{HOST}'


def parse_search(raw):
    import json
    data = json.loads(raw)
    results = data.get('results') if isinstance(data, dict) else None
    product = results.get('product') if isinstance(results, dict) else None
    if not isinstance(product, dict) or not isinstance(product.get('r'), list) or type(product.get('res')) is not int:
        raise WebError('e-vrit search schema missing; not an empty result')
    products = []
    for row in product['r']:
        pd = row.get('pd') if isinstance(row, dict) else None
        if not isinstance(pd, dict) or type(pd.get('productId')) is not int or not isinstance(pd.get('title'), str):
            raise WebError('Malformed e-vrit product record')
        path = urlparse(pd.get('siteUrl') or pd.get('url') or '').path
        if not re.match(r'^/product/\d+/', path):
            raise WebError('e-vrit product URL missing')
        products.append({'id': str(pd['productId']), 'title': pd['title'].strip(),
                         'authors': [pd['author'].strip()] if pd.get('author', '').strip() else [],
                         'publisher': (pd.get('publishers') or '').strip() or None,
                         'url': BASE + quote(path, safe='/%'), 'detail': 'not_fetched'})
    authors = [r['pd']['title'] for r in (results.get('author') or {}).get('r', []) if isinstance(r, dict) and 'pd' in r]
    return products, product['res'], authors


def search(query, mode='title', max_pages=3, reader=None):
    check_args(query, mode, max_pages)
    reader = reader or WebReader({HOST})
    out = {'search_url': BASE + '/api/search', 'products': [], 'complete': False, 'errors': [],
           'note': 'Detail comes from the main product page JSON-LD: one price and availability for the main sku only. Digital/print/audio prices and the public-library marker are not read.'}
    try:
        products, declared, authors = parse_search(reader.post_json(BASE + '/api/search', {'q': query}))
    except Exception as exc:
        out['errors'].append(f'{type(exc).__name__}: {exc}')
        return out
    out['author_matches'] = authors
    for item in products:
        item['exact_match'] = exact_flag(item, query, mode)
    out['products'], out['total'], out['count'] = products, declared, len(products)
    out['complete'] = len(products) == declared
    if not out['complete']:
        out['errors'].append('Search returned fewer products than it declared')
    for item in products[:max_pages]:
        try:
            info = parse_product_page(reader.get(item['url']), item['url'])
            item['detail'] = 'fetched'
            item['price'], item['currency'] = info['price'], info['price_currency']
            item['availability'] = info['availability']
            item['sku'] = info['sku']
        except Exception as exc:
            item['detail'] = 'error'
            out['errors'].append(f"Product {item['id']}: {type(exc).__name__}: {exc}")
            out['complete'] = False
    return out


if __name__ == '__main__':
    import sys
    from evrit_verify import main as legacy_main
    # Compatibility only: older product/author-URL verification commands.
    args = sys.argv[1:]
    legacy_mode = args[args.index('--mode') + 1] if '--mode' in args and args.index('--mode') + 1 < len(args) else None
    legacy = legacy_mode in ('product', 'search') or (args and args[0].startswith('https://'))
    if legacy:
        legacy_main()
    else:
        raise SystemExit(run_cli('evrit', search))
