"""Offline tests for the Steimatzky, Booknet (Tzomet), e-vrit and Modan search scripts.

Fixtures are small fictional pages that follow each site's observed markup.
No network is used: every search gets a fake reader."""
import json
from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import _web_common as web
import evrit_search
import modan_search
import steimatzky_search
import tzomet_search
import ybook_search


class FakeReader:
    def __init__(self, pages, post=None):
        self.pages, self.post, self.urls = list(pages), post, []

    def get(self, url):
        self.urls.append(url)
        page = self.pages.pop(0)
        if isinstance(page, Exception):
            raise page
        return page

    def post_json(self, url, payload, referer=None):
        self.urls.append((url, payload))
        return self.post


def steimatzky_card(pid, title, author, price, out=False, nxt=False):
    return (f'<li data-productid="{pid}" class="product-item " page="1">'
            f'<form data-product-sku="SKU{pid}" product_outofstock="{str(out).lower()}">'
            f'<div class="product-is_book "> 1 </div>'
            f'<a href="https://www.steimatzky.co.il/SKU{pid}" class="action product_link" title="{title}"></a>'
            f'<div class="author"><a href="/a">{author}</a></div><div class="title"> מודפס </div>'
            f'<span data-price-amount="{price}" data-price-type="finalPrice" class="price-wrapper"><span class="price">{price} ₪</span></span>'
            f'</form></li>')


def steimatzky_page(cards, total, nxt):
    link = '<a class="action primary no_loading next" href="https://www.steimatzky.co.il/x?p=2">' if nxt else ''
    return f'<span class="toolbar-number">{total}</span><ul>{"".join(cards)}</ul>{link}'


class SteimatzkyTests(unittest.TestCase):
    def test_cards_prices_stock_and_pagination(self):
        first = steimatzky_page([steimatzky_card(1, 'ספר דמיוני', 'כותבת נעמי', '50.00'),
                                 steimatzky_card(2, 'ספר אחר', 'כותב אחר', '30.00', out=True)], 3, True)
        second = steimatzky_page([steimatzky_card(3, 'ספר שלישי', 'כותבת נעמי', '20.00')], 3, False)
        reader = FakeReader([first, second])
        result = steimatzky_search.search('ספר דמיוני', 'title', 3, reader)
        self.assertTrue(result['complete'])
        self.assertEqual((result['count'], result['total'], result['pages']), (3, 3, 2))
        books = {p['id']: p for p in result['products']}
        self.assertTrue(books['1']['exact_match'])
        self.assertEqual(books['1']['formats'][0], {'format': 'מודפס', 'price': 50.0, 'old_price': None, 'currency': 'ILS'})
        self.assertEqual(books['2']['availability'], 'out_of_stock')
        self.assertEqual(books['1']['availability'], 'purchase_option_displayed')
        self.assertIn('&p=2', reader.urls[1])

    def test_explicit_empty_is_complete_but_unknown_markup_is_an_error(self):
        empty = 'תוצאות חיפוש עבור x לא נמצאו תוצאות לחיפוש שלך'
        self.assertTrue(steimatzky_search.search('x', 'title', 1, FakeReader([empty]))['complete'])
        result = steimatzky_search.search('x', 'title', 1, FakeReader(['<html>maintenance</html>']))
        self.assertFalse(result['complete'])
        self.assertTrue(result['errors'])

    def test_page_cap_and_later_failure_keep_collected_products_but_stay_incomplete(self):
        page = steimatzky_page([steimatzky_card(1, 'א', 'ב', '10.00')], 5, True)
        capped = steimatzky_search.search('א', 'title', 1, FakeReader([page]))
        self.assertFalse(capped['complete'])
        self.assertEqual(capped['count'], 1)
        failed = steimatzky_search.search('א', 'title', 2, FakeReader([page, web.BlockedError('HTTP 403')]))
        self.assertFalse(failed['complete'])
        self.assertEqual(failed['count'], 1)
        self.assertIn('BlockedError', failed['errors'][0])


def booknet_card(pid, title, author, price, status='10'):
    return (f'<div class="products product-cube col-md-2" data-prodID="{pid}"\n data-statusid="{status}"\n data-index="1"\n'
            f' data-fullName="{title}"\n data-manufacturer="הוצאה">'
            f'<div class="book-item"><a href="/מוצרים/slug-{pid}"><div class="productImage"></div></a>'
            f"<a href='/מחברים/x' class='book-below-title product-author'>{author}</a>"
            f"<div class=\"price\"><span class='sr-only'>מחיר מכירה  מודפס</span><ins> {price} ₪</ins></div></div></div>")


class TzometTests(unittest.TestCase):
    def test_cards_and_unknown_availability(self):
        page = ('<div class="products-count">2 מוצרים נמצאו</div>'
                + booknet_card(7, 'ספר דמיוני', 'כותבת נעמי', '90') + booknet_card(8, 'עוד ספר', 'אחר', '45'))
        result = tzomet_search.search('כותבת נעמי', 'author', 3, FakeReader([page]))
        self.assertTrue(result['complete'])
        first = result['products'][0]
        self.assertEqual(first['formats'][0]['price'], 90.0)
        self.assertEqual((first['availability'], first['status_id']), ('unknown', '10'))
        self.assertTrue(first['exact_match'])
        self.assertFalse(result['products'][1]['exact_match'])

    def test_next_page_is_requested_and_total_must_be_reached(self):
        one = ('<div class="products-count">2 מוצרים נמצאו</div>' + booknet_card(1, 'א', 'ב', '10')
               + '<a href="/x?q=a&amp;page=2" class="left">')
        two = '<div class="products-count">2 מוצרים נמצאו</div>' + booknet_card(2, 'ג', 'ד', '20')
        reader = FakeReader([one, two])
        result = tzomet_search.search('a', 'title', 3, reader)
        self.assertEqual((result['count'], result['complete']), (2, True))
        self.assertTrue(reader.urls[1].endswith('&page=2'))

    def test_unrecognised_page_is_not_reported_as_empty(self):
        result = tzomet_search.search('a', 'title', 1, FakeReader(['<html>nothing useful</html>']))
        self.assertFalse(result['complete'])
        self.assertEqual(result['products'], [])


def evrit_response(titles, declared=None):
    rows = [{'pd': {'productId': 100 + i, 'title': t, 'author': 'כותבת נעמי', 'publishers': 'הוצאה',
                    'siteUrl': f'https://www.e-vrit.co.il/product/{100 + i}/slug'}} for i, t in enumerate(titles)]
    return json.dumps({'results': {'product': {'res': len(rows) if declared is None else declared, 'r': rows},
                                   'author': {'res': 1, 'r': [{'pd': {'title': 'כותבת נעמי'}}]}}})


def evrit_page(price, availability='https://schema.org/InStock'):
    data = {'@context': 'https://schema.org', '@type': 'Product', 'name': 'ספר דמיוני', 'sku': '1-printed',
            'author': {'@type': 'Person', 'name': 'כותבת נעמי'},
            'offers': {'@type': 'Offer', 'price': price, 'priceCurrency': 'ILS', 'availability': availability}}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


class EvritTests(unittest.TestCase):
    def test_candidates_then_only_max_pages_product_reads(self):
        reader = FakeReader([evrit_page(40), evrit_page(50, 'https://schema.org/OutOfStock')],
                            post=evrit_response(['ספר דמיוני', 'ספר שני', 'ספר שלישי']))
        result = evrit_search.search('ספר דמיוני', 'title', 2, reader)
        self.assertTrue(result['complete'])
        self.assertEqual(result['count'], 3)
        self.assertEqual(reader.urls[0][1], {'q': 'ספר דמיוני'})
        self.assertEqual(len(reader.urls), 3)
        fetched = [p['detail'] for p in result['products']]
        self.assertEqual(fetched, ['fetched', 'fetched', 'not_fetched'])
        self.assertEqual(result['products'][0]['price'], 40.0)
        self.assertTrue(result['products'][0]['exact_match'])
        self.assertNotIn('price', result['products'][2])

    def test_truncated_list_or_schema_change_is_incomplete_not_empty(self):
        short = evrit_search.search('x', 'title', 1, FakeReader([evrit_page(1)], post=evrit_response(['א'], declared=4)))
        self.assertFalse(short['complete'])
        broken = evrit_search.search('x', 'title', 1, FakeReader([], post='{"results": {}}'))
        self.assertFalse(broken['complete'])
        self.assertEqual(broken['products'], [])
        self.assertTrue(broken['errors'])

    def test_failed_product_read_keeps_candidate_and_marks_incomplete(self):
        reader = FakeReader([web.WebError('HTTP 500')], post=evrit_response(['א']))
        result = evrit_search.search('א', 'title', 1, reader)
        self.assertEqual(result['products'][0]['detail'], 'error')
        self.assertFalse(result['complete'])


def modan_card(pid, title, author, price, dl_price, promo='50% Black Friday'):
    return (f'<div class="item text-center"><div class="brdr"><a href="slug-{pid}" onclick="x"></a>'
            f"<script>'id': '972{pid}', 'variant': 'מודפס', 'price': '{dl_price}'</script>"
            f'<div class="SaleOnSite">{promo}</div><span>לרכישה</span>'
            f'<div class="description"><h2>{title}</h2><div class="firm">{author}</div></div>'
            f'<span class="saleprice" id="saleprice{pid}">{price}\n <span>₪</span></span>'
            f'<div class="hidden" id="stock{pid}">3</div></div></div>')


def modan_page(cards, total):
    return (f'<h1>תוצאות חיפוש עבור \'<span class="code">x</span>\' <span class="searchCountitems">({total})</span></h1>'
            f'<div class="grid-products">{"".join(cards)}</div>')


class ModanTests(unittest.TestCase):
    def test_cards_report_listed_and_analytics_price(self):
        page = modan_page([modan_card(5, 'ספר דמיוני', 'כותבת נעמי', '88.00', '44.00')], 1)
        reader = FakeReader([page])
        result = modan_search.search('ספר דמיוני', 'title', 3, reader)
        self.assertTrue(result['complete'])
        item = result['products'][0]
        self.assertEqual(item['formats'][0]['price'], 88.0)
        self.assertEqual(item['datalayer_price'], 44.0)
        self.assertEqual((item['promotion'], item['stock_marker'], item['sku']), ('50% Black Friday', '3', '9725'))
        self.assertTrue(item['exact_match'])
        self.assertIn('bskeyword=', reader.urls[0])

    def test_full_page_requests_next_page_with_bscrp(self):
        cards = [modan_card(i, f'ספר {i}', 'א', '10.00', '5.00') for i in range(50)]
        reader = FakeReader([modan_page(cards, 51), modan_page([modan_card(99, 'אחרון', 'א', '10.00', '5.00')], 51)])
        result = modan_search.search('ספר', 'title', 3, reader)
        self.assertEqual((result['count'], result['complete']), (51, True))
        self.assertTrue(reader.urls[1].endswith('&bscrp=2'))

    def test_empty_marker_and_bot_challenge(self):
        empty = modan_search.search('x', 'title', 1, FakeReader(["לא נמצאו תוצאות חיפוש עבור 'x'"]))
        self.assertTrue(empty['complete'])
        blocked = modan_search.search('x', 'title', 1, FakeReader([web.BlockedError('challenge')]))
        self.assertFalse(blocked['complete'])
        self.assertEqual(blocked['products'], [])
        self.assertIn('BlockedError', blocked['errors'][0])


def ybook_card(pid, title, price, old=None, author=None):
    who = f'<span class="visually-hidden">ספק:</span><div class="caption-with-letter-spacing light">{author}</div>' if author else ''
    prices = (f'<s class="price-item price-item--regular"> ₪{old} </s><span class="price-item price-item--sale price-item--last"> ₪{price} </span>'
              if old else f'<span class="price-item price-item--regular"> ₪{price} </span>')
    return (f'<li class="grid__item"><div><h3 class="card__heading"><a href="/products/{pid}?_pos=1">{title}</a></h3>'
            f'<h3 class="card__heading h5 trr"><a href="/products/{pid}?_pos=1"> {title} </a></h3>'
            f'<div class="card-information">{who}<div class="price">{prices}</div></div></div></li>')


def ybook_product(author, availability, price):
    return ('<script type="application/ld+json">{"@type": "Product", "name": "x", "brand": {"@type": "Brand", "name": "%s"}, '
            '"offers": [{"@type": "Offer", "availability": "http://schema.org/%s", "price": %s}]}</script>' % (author, availability, price))


class YbookTests(unittest.TestCase):
    def test_title_search_verifies_exact_match_and_leaves_others_unknown(self):
        page = ('<ul>' + ybook_card(1, 'ספר דמיוני', '40.00', '98.00') + ybook_card(2, 'ספר קרוב', '40.00', '98.00') + '</ul>')
        reader = FakeReader([page, ybook_product('כותבת נעמי', 'OutOfStock', 40.0)])
        result = ybook_search.search('ספר דמיוני', 'title', 3, reader)
        self.assertTrue(result['complete'])
        first, second = result['products']
        self.assertEqual((first['formats'][0]['price'], first['formats'][0]['old_price']), (40.0, 98.0))
        self.assertEqual((first['availability'], first['authors'], first['exact_match']), ('OutOfStock', ['כותבת נעמי'], True))
        self.assertEqual((second['availability'], second['exact_match']), ('unknown', False))
        self.assertIn('/search?q=', reader.urls[0])
        self.assertTrue(reader.urls[1].endswith('/products/1'))

    def test_author_search_uses_exact_vendor_filter_and_follows_next_page(self):
        first = '<ul>' + ybook_card(1, 'א', '40.00', '98.00', 'כותבת נעמי') + '</ul><a href="?page=2">'
        second = '<ul>' + ybook_card(2, 'ב', '40.00', '98.00', 'כותבת נעמי') + '</ul>'
        reader = FakeReader([first, second])
        result = ybook_search.search('כותבת נעמי', 'author', 3, reader)
        self.assertEqual((result['count'], result['complete']), (2, True))
        self.assertTrue(all(p['exact_match'] for p in result['products']))
        self.assertIn('filter.p.vendor=', reader.urls[0])
        self.assertTrue(reader.urls[1].endswith('&page=2'))

    def test_unknown_author_is_incomplete_not_absence_and_challenge_is_blocked(self):
        empty = ybook_search.search('אין כזה', 'author', 1, FakeReader(['<ul></ul>']))
        self.assertFalse(empty['complete'])
        self.assertIn('not proof of absence', empty['errors'][0])
        blocked = ybook_search.search('x', 'title', 1, FakeReader([web.BlockedError('challenge')]))
        self.assertFalse(blocked['complete'])
        self.assertIn('BlockedError', blocked['errors'][0])


class FakeResponse:
    def __init__(self, body, url):
        self.body, self.url = body.encode(), url

    def __enter__(self): return self
    def __exit__(self, *a): return False
    def geturl(self): return self.url
    def read(self, n=-1): return self.body[:n]


class FakeOpener:
    def __init__(self, outcome):
        self.outcome, self.requests = outcome, []

    def open(self, request, timeout=None):
        self.requests.append(request)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


class WebReaderTests(unittest.TestCase):
    def reader(self, outcome):
        return web.WebReader({'example.test'}, opener=FakeOpener(outcome), sleep=lambda s: None, delay=0)

    def test_challenge_page_and_denials_are_blocked_without_retry(self):
        challenge = FakeResponse('<html><head><title>Just a moment...</title></head></html>', 'https://example.test/a')
        reader = self.reader(challenge)
        with self.assertRaises(web.BlockedError):
            reader.get('https://example.test/a')
        for code in (403, 429):
            reader = self.reader(HTTPError('https://example.test/a', code, 'x', {}, None))
            with self.assertRaises(web.BlockedError):
                reader.get('https://example.test/a')
            self.assertEqual(reader.opener.requests.__len__(), 1)

    def test_other_hosts_and_plain_http_are_refused_before_any_request(self):
        reader = self.reader(FakeResponse('ok', 'https://example.test/'))
        for url in ('https://other.test/', 'http://example.test/', 'https://user@example.test/'):
            with self.assertRaises(web.WebError):
                reader.get(url)
        self.assertEqual(reader.opener.requests, [])

    def test_requests_use_browser_agent_and_no_cookies_or_credentials(self):
        reader = self.reader(FakeResponse('ok', 'https://example.test/a'))
        reader.get('https://example.test/a')
        request = reader.opener.requests[0]
        self.assertIn('Mozilla', request.get_header('User-agent'))
        self.assertIsNone(request.get_header('Cookie'))
        self.assertIsNone(request.get_header('Authorization'))


if __name__ == '__main__':
    unittest.main()
