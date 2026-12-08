# ידיעות ספרים / ybook.co.il

## Search entry point

```sh
python3 scripts/ybook_search.py "BOOK_TITLE" --mode title
python3 scripts/ybook_search.py "AUTHOR_NAME" --mode author --max-pages 3
```

Public entry: https://www.ybook.co.il/ (Yedioth Books, a Shopify store; it runs the annual Hanukkah sale). The script does the lookups an agent would otherwise do by hand:

- **Title mode** reads the store search page `/search?q=QUERY&type=product` (24 cards per page, `&page=N` for later pages) and returns title, product URL, listed price, the crossed-out price and a sale flag. For up to five exact-title matches it also opens the main product page and reads its product data: author, price and availability (`InStock` or `OutOfStock`).
- **Author mode** reads the catalog filtered by the exact author name, `/collections/all?filter.p.vendor=NAME`, which lists every book by that author with the author name on each card. Spelling must match the store's (the store calls the author the vendor). No match returns an incomplete result, not absence: try the title search or another spelling.

The store's search is fuzzy. It returns near matches and even unrelated books for a nonsense query, so use `exact_match` and check author and edition. Search cards do not show availability; only the verified exact matches carry it, and every other result says `unknown`. The Hanukkah sale (2.12.2026 to 15.12.2026 or while stock lasts, per the store's sale terms page) changes prices during the sale; report the observation time with the price. The price on a card or product page is not a delivery or checkout total.

Exit 0 means complete for this one public query; exit 2 means incomplete or blocked, never absence. The store sits behind a Cloudflare check that can answer a plain script with HTTP 403. The script then stops with `incomplete` and a BlockedError and does not retry or bypass it. Use the browser procedure below in that case. One search per request, sequential requests two seconds apart, a normal browser user agent, no cookies, logins or CAPTCHA handling.

## Browser procedure (fallback)

1. Open https://www.ybook.co.il/ and search with the site's search field, or open `/search?q=<URL-encoded query>&type=product`. For an author, open `/collections/all?filter.p.vendor=<URL-encoded exact author name>`.
2. Check the results heading and count. A blank or failed page is not zero results.
3. Open the main product page `/products/<id>`. Match title, author and edition. Read price and availability there, not from a banner or a related-products card. The "אזל המלאי" text inside a card's add button is a hidden template label, not a sold-out sign.
4. Report title, author, product URL, observation time, price (and the crossed-out price) and availability, or say which is unknown.

Do not add to cart, check out, or sign in as part of a book lookup.

## Limits

Verified on 2026-12-04 from a real browser session: search, author catalog and product pages parse correctly in the offline fixtures taken from that markup. A plain script request (curl) received the Cloudflare check at that time, so the script is untested live from a plain HTTP client. Read [site limits](site-limits.md) first.
