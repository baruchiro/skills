# צומת ספרים / Tzomet Sfarim

## Search entry point

```sh
python3 scripts/tzomet_search.py "BOOK_TITLE" --mode title
python3 scripts/tzomet_search.py "AUTHOR_NAME" --mode author --max-pages 3
```

Public entry: https://www.booknet.co.il/ . `scripts/tzomet_search.py` reads `/חיפוש?q=QUERY` (30 cards per page, `&page=N`) and returns title, author, publisher, price with the format label, the old price when shown and the product URL. Results can include non-books. The card carries no stock text, so availability is `unknown` and the raw card status id is reported; verify on the main product page before saying a copy is available. Exit 0 means complete for this one public query; exit 2 means incomplete or blocked, never absence. One search per request, sequential requests two seconds apart, a normal browser user agent, no cookies, logins or CAPTCHA handling, and no retry after a block.

## Manual discovery and verification

Use the site's visible title search, then author search/page, and open each candidate's exact product page. If site search is unavailable, use site-scoped web discovery as a lead, not stock evidence. Do not invent endpoints. Record each attempted title/author search and its limits. Verify the main book's full title, author, language, edition and volume; exclude recommendations. Deduplicate by source and canonical product ID/URL. Follow permitted visible pagination or mark coverage incomplete.

## Availability and limits

Record formats separately. Require explicit main-product availability text; a price, buy button or search snippet does not prove stock. Online stock is not branch stock. Missing or blocked evidence is unknown, not sold out or absent. Save source URL, observed marker and timestamp outside the package. Read [site limits](site-limits.md); no anti-bot bypass, purchase, reservation or account change. No tested store-specific adapter or live validation is shipped. Other open contributions are not silently imported or merged here.
