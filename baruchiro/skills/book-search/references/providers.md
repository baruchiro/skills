# Sources and targets

The machine-readable [sources.json](../sources.json) is the central source registry. Each target has exactly one source reference and one same-named search entry point. Shared modules beginning with an underscore are internal implementation code, not extra targets. Select sources with the user; do not silently search all sources.

| Target | Source reference | Search entry point | Capability |
|---|---|---|---|
| rebooks | [סיפור חוזר / Rebooks](rebooks.md) | [rebooks_search.py](../scripts/rebooks_search.py) | scripted_search |
| evrit | [עברית / e-vrit](evrit.md) | [evrit_search.py](../scripts/evrit_search.py) | scripted_search |
| steimatzky | [סטימצקי / Steimatzky](steimatzky.md) | [steimatzky_search.py](../scripts/steimatzky_search.py) | scripted_search |
| tzomet | [צומת ספרים / Tzomet Sfarim](tzomet.md) | [tzomet_search.py](../scripts/tzomet_search.py) | scripted_search |
| overdrive | [Israel Digital / OverDrive / Libby](overdrive.md) | [overdrive_search.py](../scripts/overdrive_search.py) | scripted_search |
| storytel | [Storytel Israel](storytel.md) | [storytel_search.py](../scripts/storytel_search.py) | scripted_search |
| modan | [מודן / Modan](modan.md) | [modan_search.py](../scripts/modan_search.py) | scripted_search |
| ybook | [ידיעות ספרים / ybook](ybook.md) | [ybook_search.py](../scripts/ybook_search.py) | scripted_search |

Every entry point accepts QUERY, --mode title/author, --max-pages 1-10 (default 3) and --output PATH outside the package. Every common result includes provider, query, mode, checked_at, capability, reference, entry_url, status, complete, products, count and errors. Provider-specific identity/availability fields remain distinct. Exit 0 means complete for the stated public query only; exit 2 means incomplete/error/blocked, never absence.

All eight sources have a search script. Rebooks, OverDrive and Storytel use their own catalogs. Modan, Steimatzky, e-vrit, Tzomet and ybook read the stores' public search pages (e-vrit its search-box request) and report listed price and website availability markers only; each reference states what the script cannot establish. Modan and ybook can answer a script with a Cloudflare challenge, which is reported as blocked and not bypassed. Existing e-vrit JSON-LD verification is kept in evrit_verify.py; the public-library marker still needs the browser procedure.

Browser procedures: Modan (https://www.modan.co.il/, [procedure](modan.md)), Steimatzky (https://www.steimatzky.co.il/, [procedure](steimatzky.md)), e-vrit ([procedure](evrit.md)) and Tzomet ([procedure](tzomet.md)) are the fallback when a script is blocked or a detail (stock, library marker) is missing. Keep price, format and availability separate.
