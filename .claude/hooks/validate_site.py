#!/usr/bin/env python3
"""
PostToolUse hook: security & quality gate for index.html.

Runs automatically after Claude Code edits or writes a file. If the file is
index.html it checks the page; on any failure it exits with code 2 so the
problems are fed straight back to Claude to fix. On success it shows a short
"passed" message to the user.

Can also be run by hand:  python3 .claude/hooks/validate_site.py index.html
"""
import json
import os
import re
import sys

REQUIRED_SECTIONS = ["hero", "how-we-help", "testimonials", "enquiry", "contact"]
DISCLAIMER = "does not constitute financial advice"
# Patterns that look like leaked credentials
SECRET_PATTERNS = {
    "OpenAI/Anthropic-style key": r"\bsk-(ant-)?[A-Za-z0-9_-]{20,}",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "Private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}


def target_file():
    """Path from the hook's stdin JSON, or from argv when run by hand."""
    if len(sys.argv) > 1:
        return sys.argv[1]
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return None
    tool_input = data.get("tool_input") or {}
    tool_response = data.get("tool_response") or {}
    return tool_input.get("file_path") or tool_response.get("filePath")


def check(html):
    """Return a list of (passed, label) results."""
    results = []

    def add(ok, label):
        results.append((bool(ok), label))

    # --- Security -----------------------------------------------------------
    ext_scripts = re.findall(r"<script[^>]+src=[\"']?(https?:)?//", html, re.I)
    add(not ext_scripts, "No third-party <script src> (supply-chain risk)")

    css_hosts = re.findall(r"<link[^>]+rel=[\"']stylesheet[\"'][^>]*href=[\"']https?://([^/\"']+)", html, re.I)
    bad_css = [h for h in css_hosts if h != "fonts.googleapis.com"]
    add(not bad_css, "Stylesheets only from Google Fonts" + (f" (found: {', '.join(bad_css)})" if bad_css else ""))

    leaks = [name for name, pat in SECRET_PATTERNS.items() if re.search(pat, html)]
    add(not leaks, "No API keys or secrets in the page" + (f" (found: {', '.join(leaks)})" if leaks else ""))

    m = re.search(r"const\s+FORM_ACTION\s*=\s*[\"']([^\"']*)[\"']", html)
    add(m and m.group(1).startswith("https://"), "Form endpoint (FORM_ACTION) uses HTTPS")

    unsafe_blank = [a for a in re.findall(r"<a\b[^>]*target=[\"']_blank[\"'][^>]*>", html, re.I)
                    if "noopener" not in a]
    add(not unsafe_blank, "External links use rel=\"noopener\"" + (f" ({len(unsafe_blank)} missing)" if unsafe_blank else ""))

    add('name="_gotcha"' in html, "Spam honeypot field present")

    # --- Integrity ----------------------------------------------------------
    missing = [s for s in REQUIRED_SECTIONS if not re.search(rf'id=["\']{s}["\']', html)]
    add(not missing, "All nav sections present" + (f" (missing: {', '.join('#' + s for s in missing)})" if missing else ""))

    add(DISCLAIMER in html, "Compliance disclaimer present")

    cards = len(re.findall(r'class=["\']t-card\b', html))
    add(cards == 3, f"Three testimonial cards ({cards} found)")

    imgs_no_alt = [i for i in re.findall(r"<img\b[^>]*>", html, re.I) if not re.search(r"\balt=", i)]
    add(not imgs_no_alt, "Every <img> has alt text" + (f" ({len(imgs_no_alt)} missing)" if imgs_no_alt else ""))

    return results


def main():
    path = target_file()
    if not path or os.path.basename(path) != "index.html" or not os.path.isfile(path):
        return 0  # not our file: stay silent

    with open(path, encoding="utf-8") as f:
        results = check(f.read())

    failed = [label for ok, label in results if not ok]
    if failed:
        print("Site check FAILED for index.html. Fix these before continuing:", file=sys.stderr)
        for label in failed:
            print(f"  ✗ {label}", file=sys.stderr)
        return 2  # exit 2 = blocking: stderr goes back to Claude

    print(json.dumps({
        "systemMessage": f"✅ Site check passed: {len(results)}/{len(results)} security & quality checks on index.html"
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
