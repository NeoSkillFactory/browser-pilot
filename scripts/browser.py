#!/usr/bin/env python3
"""browser-pilot: Core automation engine.

Accepts a JSON action spec via stdin or --actions CLI arg,
drives a headless Chromium browser via Playwright, and returns
JSON results on stdout.

Usage:
    echo '{"actions": [...]}' | python3 browser.py
    python3 browser.py --actions '{"actions": [...]}'
    python3 browser.py --actions '...' --cookies /path/to/cookies.json
"""

import argparse
import asyncio
import json
import os
import sys

# Add parent scripts dir to path for extract module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import extract as extractor

VENV_DIR = os.path.expanduser("~/.local/share/browser-pilot/venv")
EXTRA_LIBS = os.path.expanduser("~/.local/lib/browser-pilot-deps")
DEFAULT_TIMEOUT = 30000

# Ensure Chromium can find system libs installed by install.sh
if os.path.isdir(EXTRA_LIBS):
    existing = os.environ.get("LD_LIBRARY_PATH", "")
    if EXTRA_LIBS not in existing:
        os.environ["LD_LIBRARY_PATH"] = f"{EXTRA_LIBS}:{existing}" if existing else EXTRA_LIBS


def ensure_playwright():
    """Ensure playwright is importable, activating venv if needed."""
    try:
        import playwright  # noqa: F401
        return
    except ImportError:
        pass

    # Try venv site-packages
    venv_site = os.path.join(
        VENV_DIR, "lib",
        f"python{sys.version_info.major}.{sys.version_info.minor}",
        "site-packages"
    )
    if os.path.isdir(venv_site):
        sys.path.insert(0, venv_site)
        try:
            import playwright  # noqa: F401
            return
        except ImportError:
            pass

    print(json.dumps({
        "ok": False,
        "error": "Playwright not installed. Run: bash scripts/install.sh"
    }))
    sys.exit(1)


async def execute_action(page, context, action):
    """Execute a single action and return a result dict."""
    action_type = action.get("type")
    timeout = action.get("timeout", DEFAULT_TIMEOUT)

    if action_type == "goto":
        url = action["url"]
        wait_until = action.get("wait_until", "load")
        response = await page.goto(url, wait_until=wait_until, timeout=timeout)
        status_code = response.status if response else None
        return {
            "status": "ok",
            "status_code": status_code,
            "title": await page.title(),
            "url": page.url
        }

    elif action_type == "click":
        selector = action["selector"]
        await page.click(selector, timeout=timeout)
        return {"status": "ok"}

    elif action_type == "type":
        selector = action["selector"]
        text = action["text"]
        if action.get("clear", False):
            await page.fill(selector, "", timeout=timeout)
        await page.fill(selector, text, timeout=timeout)
        return {"status": "ok"}

    elif action_type == "select":
        selector = action["selector"]
        value = action["value"]
        # Try by value first, fall back to label
        try:
            await page.select_option(selector, value=value, timeout=timeout)
        except Exception:
            await page.select_option(selector, label=value, timeout=timeout)
        return {"status": "ok"}

    elif action_type == "check":
        selector = action["selector"]
        checked = action["checked"]
        if checked:
            await page.check(selector, timeout=timeout)
        else:
            await page.uncheck(selector, timeout=timeout)
        return {"status": "ok"}

    elif action_type == "upload":
        selector = action["selector"]
        files = action["files"]
        await page.set_input_files(selector, files, timeout=timeout)
        return {"status": "ok"}

    elif action_type == "scroll":
        direction = action["direction"]
        amount = action.get("amount", 500)
        selector = action.get("selector")

        scroll_map = {
            "down": f"window.scrollBy(0, {amount})",
            "up": f"window.scrollBy(0, -{amount})",
            "right": f"window.scrollBy({amount}, 0)",
            "left": f"window.scrollBy(-{amount}, 0)",
        }

        if selector:
            js = {
                "down": f"el.scrollTop += {amount}",
                "up": f"el.scrollTop -= {amount}",
                "right": f"el.scrollLeft += {amount}",
                "left": f"el.scrollLeft -= {amount}",
            }
            await page.eval_on_selector(selector, f"el => {{ {js[direction]} }}")
        else:
            await page.evaluate(scroll_map[direction])
        return {"status": "ok"}

    elif action_type == "wait":
        selector = action["selector"]
        state = action.get("state", "visible")
        await page.wait_for_selector(selector, state=state, timeout=timeout)
        return {"status": "ok"}

    elif action_type == "screenshot":
        path = os.path.expanduser(action["path"])
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        selector = action.get("selector")
        full_page = action.get("full_page", False)

        if selector:
            element = await page.query_selector(selector)
            if element:
                await element.screenshot(path=path)
            else:
                return {"status": "error", "error": "element_not_found", "selector": selector}
        else:
            await page.screenshot(path=path, full_page=full_page)
        return {"status": "ok", "path": path}

    elif action_type == "pdf":
        path = os.path.expanduser(action["path"])
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        await page.pdf(path=path)
        return {"status": "ok", "path": path}

    elif action_type == "extract":
        target = action["target"]
        selector = action.get("selector")

        if target == "table":
            data = await extractor.extract_table(page, selector, timeout=timeout)
        elif target == "links":
            data = await extractor.extract_links(page, selector, timeout=timeout)
        elif target == "text":
            data = await extractor.extract_text(page, selector, timeout=timeout)
        elif target == "structured":
            spec = action.get("spec", {})
            data = await extractor.extract_structured(page, spec, timeout=timeout)
        elif target == "meta":
            data = await extractor.extract_meta(page)
        else:
            return {"status": "error", "error": f"Unknown extract target: {target}"}

        return {"status": "ok", "data": data}

    elif action_type == "evaluate":
        expression = action["expression"]
        result = await page.evaluate(expression)
        return {"status": "ok", "result": result}

    elif action_type == "cookies_export":
        path = os.path.expanduser(action["path"])
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        cookies = await context.cookies()
        with open(path, "w") as f:
            json.dump(cookies, f, indent=2)
        return {"status": "ok", "path": path, "count": len(cookies)}

    elif action_type == "cookies_import":
        path = os.path.expanduser(action["path"])
        with open(path) as f:
            cookies = json.load(f)
        await context.add_cookies(cookies)
        return {"status": "ok", "count": len(cookies)}

    else:
        return {"status": "error", "error": f"Unknown action type: {action_type}"}


async def run(action_spec, cookies_path=None):
    """Run the action spec and return results."""
    ensure_playwright()
    from playwright.async_api import async_playwright

    headless = action_spec.get("headless", True)
    actions = action_spec.get("actions", [])

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        context = await browser.new_context()

        # Import cookies if provided
        if cookies_path:
            expanded = os.path.expanduser(cookies_path)
            if os.path.isfile(expanded):
                with open(expanded) as f:
                    cookies = json.load(f)
                await context.add_cookies(cookies)

        page = await context.new_page()
        results = []
        all_ok = True

        for action in actions:
            try:
                result = await execute_action(page, context, action)
                results.append(result)
                if result.get("status") == "error":
                    all_ok = False
                    if not action.get("continue_on_error", False):
                        break
            except Exception as e:
                error_type = type(e).__name__
                error_msg = str(e)
                result = {
                    "status": "error",
                    "error": error_type,
                    "message": error_msg
                }
                if "selector" in action:
                    result["selector"] = action["selector"]
                results.append(result)
                all_ok = False
                if not action.get("continue_on_error", False):
                    break

        # Save cookies if requested
        save_cookies = action_spec.get("save_cookies")
        if save_cookies:
            path = os.path.expanduser(save_cookies)
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            cookies = await context.cookies()
            with open(path, "w") as f:
                json.dump(cookies, f, indent=2)

        await browser.close()

    return {"ok": all_ok, "results": results}


def main():
    parser = argparse.ArgumentParser(description="browser-pilot: headless browser automation")
    parser.add_argument("--actions", type=str, help="JSON action spec (alternative to stdin)")
    parser.add_argument("--cookies", type=str, help="Path to cookies JSON file for session restore")
    args = parser.parse_args()

    # Read action spec from --actions or stdin
    if args.actions:
        raw = args.actions
    elif not sys.stdin.isatty():
        raw = sys.stdin.read()
    else:
        print(json.dumps({"ok": False, "error": "No action spec provided. Use --actions or pipe JSON via stdin."}))
        sys.exit(1)

    try:
        action_spec = json.loads(raw)
    except json.JSONDecodeError as e:
        print(json.dumps({"ok": False, "error": f"Invalid JSON: {e}"}))
        sys.exit(1)

    if "actions" not in action_spec:
        print(json.dumps({"ok": False, "error": "Action spec must contain 'actions' array"}))
        sys.exit(1)

    result = asyncio.run(run(action_spec, cookies_path=args.cookies))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
