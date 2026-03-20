"""Data extraction helpers for browser-pilot.

Called as a library by browser.py. Each function receives a Playwright Page
object and extraction parameters, returning structured Python data.
"""


async def extract_table(page, selector, timeout=30000):
    """Extract an HTML table into a list of dicts (header -> value per row)."""
    await page.wait_for_selector(selector, timeout=timeout)

    data = await page.evaluate("""(selector) => {
        const table = document.querySelector(selector);
        if (!table) return null;
        const headers = [];
        const headerCells = table.querySelectorAll('thead th, tr:first-child th, tr:first-child td');
        headerCells.forEach(cell => headers.push(cell.textContent.trim()));

        if (headers.length === 0) {
            const firstRow = table.querySelector('tr');
            if (firstRow) {
                firstRow.querySelectorAll('td, th').forEach(cell => headers.push(cell.textContent.trim()));
            }
        }

        const rows = [];
        const bodyRows = table.querySelectorAll('tbody tr, tr');
        const startIndex = headerCells.length > 0 ? 1 : 0;

        for (let i = startIndex; i < bodyRows.length; i++) {
            const cells = bodyRows[i].querySelectorAll('td, th');
            if (cells.length === 0) continue;
            const row = {};
            cells.forEach((cell, idx) => {
                const key = idx < headers.length ? headers[idx] : `col_${idx}`;
                row[key] = cell.textContent.trim();
            });
            rows.push(row);
        }
        return rows;
    }""", selector)

    if data is None:
        return []
    return data


async def extract_links(page, selector=None, timeout=30000):
    """Extract links as [{text, href}]."""
    if selector:
        await page.wait_for_selector(selector, timeout=timeout)

    js_selector = selector or "body"
    data = await page.evaluate("""(selector) => {
        const container = document.querySelector(selector);
        if (!container) return [];
        const links = container.querySelectorAll('a[href]');
        return Array.from(links).map(a => ({
            text: a.textContent.trim(),
            href: a.href
        }));
    }""", js_selector)

    return data or []


async def extract_text(page, selector, timeout=30000):
    """Extract cleaned text content from an element."""
    await page.wait_for_selector(selector, timeout=timeout)

    text = await page.evaluate("""(selector) => {
        const el = document.querySelector(selector);
        return el ? el.textContent.trim().replace(/\\s+/g, ' ') : null;
    }""", selector)

    return text or ""


async def extract_structured(page, spec, timeout=30000):
    """Extract structured data from a map of {field: selector}.

    Args:
        spec: dict like {"title": "h1", "price": ".price-tag"}
    Returns:
        dict like {"title": "Product Name", "price": "$9.99"}
    """
    result = {}
    for field, sel in spec.items():
        try:
            await page.wait_for_selector(sel, timeout=timeout)
            value = await page.evaluate("""(selector) => {
                const el = document.querySelector(selector);
                return el ? el.textContent.trim() : null;
            }""", sel)
            result[field] = value or ""
        except Exception:
            result[field] = None
    return result


async def extract_meta(page):
    """Extract page metadata: title, description, og tags, canonical URL."""
    data = await page.evaluate("""() => {
        const getMeta = (name) => {
            const el = document.querySelector(`meta[name="${name}"], meta[property="${name}"]`);
            return el ? el.getAttribute('content') : null;
        };
        const canonical = document.querySelector('link[rel="canonical"]');
        return {
            title: document.title || null,
            description: getMeta('description'),
            og_title: getMeta('og:title'),
            og_description: getMeta('og:description'),
            og_image: getMeta('og:image'),
            og_url: getMeta('og:url'),
            canonical: canonical ? canonical.href : null,
            url: window.location.href
        };
    }""")

    return data or {}
