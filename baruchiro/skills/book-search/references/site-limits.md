# Site access and helper limits

Check each store's current robots.txt, terms and access restrictions before use. Robots permissions are not a legal license or permission to crawl without limits. Use sequential small searches, avoid bulk crawling, stop on access denial/CAPTCHA/rate limiting, and wait for any stated Retry-After before another permitted request. Never use login cookies or buy/reserve without separate permission.

Rebooks uses a theme-specific HTML parser, not a supported public API. No affiliation is claimed. The observed robots.txt on 2026-10-27 did not disallow the public product search path; it disallows admin, logs and add-to-cart paths. Terms permitting automation were not established. Keep access read-only and small; seek site permission for ongoing/high-volume work.

The helper retries network failures and transient HTTP 408/425/5xx responses up to three times (30-second timeout per attempt; 1/2-second retry sleeps). Other HTTP errors, including 403 and 429, are propagated immediately. It does not implement Retry-After or delay between successful pages, and can run a long time with max_pages=30. Do not use it for unattended crawling. If denied or rate-limited, stop externally rather than repeating runs.

The initial URL is hostname-checked, but urllib follows redirects without rechecking the final hostname. This is not an SSRF security boundary; use only trusted public Rebooks URLs, not arbitrary URL input. No cookies or credentials are sent by this helper.

Parser limits: Hebrew search heading expected; theme-specific title, author and price markup remains required. HTML-aware div matching bounds extracted metadata to the product card/main product, but malformed card markup raises an error. Only instock/outofstock markers are recognized. Unknown stock remains `unknown`; malformed/blocked pages usually raise ValueError. An explicit empty marker is required for empty results, but fixtures do not prove immunity to every soft-block page. Independently verify main product identity and stock; related recommendation cards must not supply availability.

A broad live title search timed out in preparation. Offline tests passing does not establish current live search reliability. macOS and Windows are intended by stdlib-only implementation but were not exercised. Website data, cover images, inventory and terms are not covered by the code's MIT license and are not bundled.

## Modan

The small browser check on 2026-11-18 used Modan's visible public search field and main product pages, not a private API. The observed https://www.modan.co.il/robots.txt disallows a number of legacy/internal paths, including advanced-search variants, account/cart/print routes, office files and PDFs. Do not infer that these exclusions authorize bulk access elsewhere. Terms permitting automated crawling were not established. `modan_search.py` reads the public search page, covered by the same owner decision (2026-11-29): one small search per request. The site uses a Cloudflare bot check. When it challenges a script, the script returns an incomplete result with a blocked error; it never retries, solves or works around the check. Use the [Modan procedure](modan.md) in a real browser then.

## Steimatzky

The small browser check on 2026-11-19 used Steimatzky's visible public search field and main product pages, not a private API. The observed https://www.steimatzky.co.il/robots.txt generally allows `/` but disallows the search-results route (`/catalogsearch/result/` and any `?q=` URL) along with promo, wishlist, filter-parameter and admin paths. `steimatzky_search.py` reads that search route anyway. The owner (Baruch) decided on 2026-11-29 that a user-requested search acts for a person browsing, so the robots disallow is not a blocker for one small search per request. Keep it to that: no bulk queries, no parallel requests, no filter-parameter or wishlist paths. Terms permitting automated crawling were not established. Stop on denial or rate limiting.

## ybook

The observed https://ybook.co.il/robots.txt (2026-12-04) allows `/search` and `/collections/all` with a single filter, and disallows cart, checkout, account, sort_by and multi-filter collection URLs, none of which the script uses. The store also publishes agent guidance asking agent traffic to identify itself and to use its shopping tools for cart and checkout actions. `ybook_search.py` makes read-only public page requests only, covered by the same owner decision (2026-11-29): one small search per request, acting for a person browsing. It never touches the cart or checkout. The site uses a Cloudflare check that can answer a script with HTTP 403; the script then returns an incomplete, blocked result and never retries or works around it. Use the [ybook procedure](ybook.md) in a real browser then.

## Public catalog script

`overdrive_search.py` and `storytel_search.py` checks robots per fixed host, sends no cookies or credentials, uses sequential GETs and at least two-second spacing, restricts redirect destinations, and returns partial/error JSON with exit 2. OverDrive page-parameter pagination is not fetched because observed robots disallows it. Storytel follows opaque public search tokens up to the caller's cap. No denied/rate-limited request is retried. The undocumented public endpoint and embedded JSON can change; missing schema is an error, not absence. See [OverDrive reference](overdrive.md) and [Storytel reference](storytel.md).

## Store search scripts (Modan, Steimatzky, e-vrit, Tzomet, ybook)

`modan_search.py`, `steimatzky_search.py`, `evrit_search.py`, `tzomet_search.py` and `ybook_search.py` share `_web_common.py`: fixed host per script, https only, sequential requests at least two seconds apart, a normal browser user agent, no cookies or credentials, same-host redirects only, an 8 MB cap, and no retries. HTTP 401/403/429/503 or a bot-challenge page ends the run as blocked. They do not log in, handle CAPTCHAs or buy or reserve anything. Run one search per user request.

e-vrit has no HTML search page; its own search box calls `POST /api/search`, which robots.txt disallows. The script uses that call under the owner decision above, then reads at most `--max-pages` main product pages for price and availability. Booknet (Tzomet) robots.txt does not disallow `/חיפוש`, but it disallows `/author*`, which the script does not fetch. Markup is not a supported API and can change: unrecognised pages are errors, not empty results. Fixtures in the tests are fictional pages in each site's observed markup. Offline tests do not prove current live reliability.
