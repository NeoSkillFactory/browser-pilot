#!/usr/bin/env python3
"""Tests for browser-pilot.

Runs against https://example.com (stable, minimal page) to verify
all action types work correctly end-to-end.
"""

import asyncio
import json
import os
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser.py")
PASSED = 0
FAILED = 0


def run_actions(actions_spec):
    """Run browser.py with the given action spec, return parsed JSON."""
    result = subprocess.run(
        [sys.executable, SCRIPT, "--actions", json.dumps(actions_spec)],
        capture_output=True, text=True, timeout=60
    )
    if result.returncode != 0 and not result.stdout.strip():
        return {"ok": False, "error": f"Process exited {result.returncode}: {result.stderr}"}
    return json.loads(result.stdout)


def check(name, condition, detail=""):
    global PASSED, FAILED
    if condition:
        PASSED += 1
        print(f"  PASS  {name}")
    else:
        FAILED += 1
        print(f"  FAIL  {name}  {detail}")


def test_goto():
    """Test basic page navigation."""
    print("\n[test_goto]")
    result = run_actions({"actions": [{"type": "goto", "url": "https://example.com"}]})
    check("returns ok", result.get("ok") is True, json.dumps(result))
    r = result.get("results", [{}])[0]
    check("status 200", r.get("status_code") == 200)
    check("title correct", r.get("title") == "Example Domain")
    check("url correct", r.get("url") == "https://example.com/")


def test_screenshot():
    """Test screenshot capture."""
    print("\n[test_screenshot]")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        path = f.name
    try:
        result = run_actions({"actions": [
            {"type": "goto", "url": "https://example.com"},
            {"type": "screenshot", "path": path, "full_page": True}
        ]})
        check("returns ok", result.get("ok") is True)
        check("file exists", os.path.isfile(path))
        check("file non-empty", os.path.getsize(path) > 1000)
    finally:
        if os.path.exists(path):
            os.unlink(path)


def test_extract_text():
    """Test text extraction."""
    print("\n[test_extract_text]")
    result = run_actions({"actions": [
        {"type": "goto", "url": "https://example.com"},
        {"type": "extract", "target": "text", "selector": "h1"}
    ]})
    check("returns ok", result.get("ok") is True)
    data = result.get("results", [{}, {}])[1].get("data", "")
    check("extracted h1", data == "Example Domain", f"got: {data!r}")


def test_extract_links():
    """Test link extraction."""
    print("\n[test_extract_links]")
    result = run_actions({"actions": [
        {"type": "goto", "url": "https://example.com"},
        {"type": "extract", "target": "links"}
    ]})
    check("returns ok", result.get("ok") is True)
    data = result.get("results", [{}, {}])[1].get("data", [])
    check("found links", len(data) >= 1)
    check("link has href", any("href" in l for l in data))


def test_extract_meta():
    """Test metadata extraction."""
    print("\n[test_extract_meta]")
    result = run_actions({"actions": [
        {"type": "goto", "url": "https://example.com"},
        {"type": "extract", "target": "meta"}
    ]})
    check("returns ok", result.get("ok") is True)
    data = result.get("results", [{}, {}])[1].get("data", {})
    check("has title", data.get("title") == "Example Domain")
    check("has url", "example.com" in data.get("url", ""))


def test_evaluate():
    """Test JavaScript evaluation."""
    print("\n[test_evaluate]")
    result = run_actions({"actions": [
        {"type": "goto", "url": "https://example.com"},
        {"type": "evaluate", "expression": "document.querySelectorAll('a').length"}
    ]})
    check("returns ok", result.get("ok") is True)
    val = result.get("results", [{}, {}])[1].get("result")
    check("returns number", isinstance(val, int) and val >= 1, f"got: {val!r}")


def test_scroll():
    """Test scroll action."""
    print("\n[test_scroll]")
    result = run_actions({"actions": [
        {"type": "goto", "url": "https://example.com"},
        {"type": "scroll", "direction": "down", "amount": 100}
    ]})
    check("returns ok", result.get("ok") is True)
    check("scroll ok", result.get("results", [{}, {}])[1].get("status") == "ok")


def test_cookies_roundtrip():
    """Test cookie export and import."""
    print("\n[test_cookies_roundtrip]")
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        cookie_path = f.name
    try:
        result = run_actions({"actions": [
            {"type": "goto", "url": "https://example.com"},
            {"type": "cookies_export", "path": cookie_path}
        ]})
        check("export ok", result.get("ok") is True)
        check("cookie file exists", os.path.isfile(cookie_path))

        # Import cookies back
        result2 = run_actions({"actions": [
            {"type": "cookies_import", "path": cookie_path},
            {"type": "goto", "url": "https://example.com"}
        ]})
        check("import ok", result2.get("ok") is True)
    finally:
        if os.path.exists(cookie_path):
            os.unlink(cookie_path)


def test_error_handling():
    """Test graceful error on nonexistent selector."""
    print("\n[test_error_handling]")
    result = run_actions({"actions": [
        {"type": "click", "selector": "#does-not-exist", "timeout": 2000}
    ]})
    check("returns not ok", result.get("ok") is False)
    r = result.get("results", [{}])[0]
    check("error status", r.get("status") == "error")
    check("has error type", "error" in r)


def test_continue_on_error():
    """Test continue_on_error flag."""
    print("\n[test_continue_on_error]")
    result = run_actions({"actions": [
        {"type": "click", "selector": "#nope", "timeout": 2000, "continue_on_error": True},
        {"type": "goto", "url": "https://example.com"}
    ]})
    check("has 2 results", len(result.get("results", [])) == 2)
    check("first is error", result["results"][0].get("status") == "error")
    check("second is ok", result["results"][1].get("status") == "ok")


def test_unknown_action():
    """Test handling of unknown action type."""
    print("\n[test_unknown_action]")
    result = run_actions({"actions": [
        {"type": "nonexistent_action"}
    ]})
    check("returns not ok", result.get("ok") is False)
    r = result.get("results", [{}])[0]
    check("error mentions unknown", "Unknown action type" in r.get("error", ""))


def test_invalid_json():
    """Test handling of invalid JSON input."""
    print("\n[test_invalid_json]")
    proc = subprocess.run(
        [sys.executable, SCRIPT, "--actions", "not-valid-json"],
        capture_output=True, text=True, timeout=10
    )
    output = json.loads(proc.stdout)
    check("reports error", output.get("ok") is False)
    check("mentions JSON", "JSON" in output.get("error", ""))


def test_missing_actions_key():
    """Test handling of spec without 'actions' key."""
    print("\n[test_missing_actions_key]")
    proc = subprocess.run(
        [sys.executable, SCRIPT, "--actions", '{"something": "else"}'],
        capture_output=True, text=True, timeout=10
    )
    output = json.loads(proc.stdout)
    check("reports error", output.get("ok") is False)
    check("mentions actions", "actions" in output.get("error", ""))


def test_stdin_mode():
    """Test piping JSON via stdin."""
    print("\n[test_stdin_mode]")
    spec = json.dumps({"actions": [{"type": "goto", "url": "https://example.com"}]})
    proc = subprocess.run(
        [sys.executable, SCRIPT],
        input=spec, capture_output=True, text=True, timeout=60
    )
    result = json.loads(proc.stdout)
    check("stdin returns ok", result.get("ok") is True)
    check("stdin got title", result["results"][0].get("title") == "Example Domain")


def test_multi_step_workflow():
    """Test chaining multiple actions."""
    print("\n[test_multi_step_workflow]")
    result = run_actions({"actions": [
        {"type": "goto", "url": "https://example.com"},
        {"type": "extract", "target": "text", "selector": "h1"},
        {"type": "evaluate", "expression": "document.title"},
        {"type": "scroll", "direction": "down"},
        {"type": "extract", "target": "links"}
    ]})
    check("returns ok", result.get("ok") is True)
    check("5 results", len(result.get("results", [])) == 5)
    check("text correct", result["results"][1].get("data") == "Example Domain")
    check("title via js", result["results"][2].get("result") == "Example Domain")


if __name__ == "__main__":
    print("=" * 60)
    print("browser-pilot test suite")
    print("=" * 60)

    tests = [
        test_goto,
        test_screenshot,
        test_extract_text,
        test_extract_links,
        test_extract_meta,
        test_evaluate,
        test_scroll,
        test_cookies_roundtrip,
        test_error_handling,
        test_continue_on_error,
        test_unknown_action,
        test_invalid_json,
        test_missing_actions_key,
        test_stdin_mode,
        test_multi_step_workflow,
    ]

    for test in tests:
        try:
            test()
        except Exception as e:
            FAILED += 1
            print(f"  CRASH  {test.__name__}: {e}")

    print("\n" + "=" * 60)
    print(f"Results: {PASSED} passed, {FAILED} failed out of {PASSED + FAILED} checks")
    print("=" * 60)
    sys.exit(1 if FAILED > 0 else 0)
