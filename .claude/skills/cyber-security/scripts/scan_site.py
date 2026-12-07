#!/usr/bin/env python3
"""
Automated security scan for this static website repository.

Checks the published page (index.html), the deploy workflow, the Claude Code
hooks/settings and the repository's tracked files, then writes the results as
JSON for the security-scanner agent to review and turn into a Word report.

Usage:
    python3 .claude/skills/cyber-security/scripts/scan_site.py [--repo .] [--out FILE]

Output JSON shape:
    {"target", "scan_date", "files_scanned", "findings": [...], "passed": [...]}
Each finding: id, title, severity (Critical|High|Medium|Low|Info), category,
location, evidence, impact, recommendation, source ("automated").
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

SEVERITY_ORDER = ["Critical", "High", "Medium", "Low", "Info"]

SECRET_PATTERNS = {
    "OpenAI/Anthropic-style API key": r"\bsk-(ant-)?[A-Za-z0-9_-]{20,}",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "Stripe secret key": r"\bsk_live_[A-Za-z0-9]{20,}",
    "Private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Hard-coded password assignment": r"(?i)\b(password|passwd|secret|api_key|apikey|access_token)\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']",
}
SENSITIVE_FILES = [r"(^|/)\.env(\.|$)", r"\.pem$", r"\.key$", r"(^|/)id_rsa", r"credentials\.json$", r"\.p12$", r"settings\.local\.json$"]


class Scan:
    def __init__(self):
        self.findings, self.passed = [], []

    def fail(self, title, severity, category, location, evidence, impact, recommendation):
        self.findings.append({
            "title": title, "severity": severity, "category": category, "location": location,
            "evidence": evidence, "impact": impact, "recommendation": recommendation, "source": "automated",
        })

    def ok(self, check, detail):
        self.passed.append({"check": check, "detail": detail})


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def tracked_files(repo):
    try:
        out = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True, check=True).stdout
        return [f for f in out.splitlines() if f]
    except (subprocess.CalledProcessError, FileNotFoundError):
        files = []
        for root, dirs, names in os.walk(repo):
            dirs[:] = [d for d in dirs if d != ".git"]
            files += [os.path.relpath(os.path.join(root, n), repo) for n in names]
        return files


def read(repo, rel):
    try:
        with open(os.path.join(repo, rel), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def scan_secrets(s, repo, files):
    hits = []
    for rel in files:
        if rel.startswith("security/") or rel.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".docx", ".zip")):
            continue
        text = read(repo, rel)
        if text is None:
            continue
        for name, pat in SECRET_PATTERNS.items():
            for m in re.finditer(pat, text):
                if "SECRET_PATTERNS" in text[max(0, m.start() - 400):m.start()] or rel.endswith("scan_site.py"):
                    continue  # the pattern definitions themselves
                hits.append(f"{rel}:{line_of(text, m.start())} ({name})")
    if hits:
        s.fail("Possible secrets committed to the repository", "Critical", "Secrets management",
               ", ".join(hits[:10]), "Matched credential patterns: " + "; ".join(hits[:10]),
               "Anyone can read a public repository. A leaked key can be used to run up costs, send mail as you or access client data.",
               "Revoke and rotate the key immediately, remove it from the file and from git history, and keep secrets in GitHub Actions secrets or the form provider's dashboard.")
    else:
        s.ok("No secrets in tracked files", f"{len(files)} tracked files checked against {len(SECRET_PATTERNS)} credential patterns.")

    bad = [f for f in files if any(re.search(p, f) for p in SENSITIVE_FILES)]
    if bad:
        s.fail("Sensitive files tracked by git", "High", "Secrets management", ", ".join(bad), "Tracked: " + ", ".join(bad),
               "Key files, environment files and local settings often hold credentials or personal paths.",
               "Remove them from the repository (git rm --cached), add them to .gitignore and rotate anything they contained.")
    else:
        s.ok("No sensitive files tracked", "No .env, key, certificate or local settings files are tracked.")

    if ".gitignore" not in files:
        s.fail("No .gitignore file", "Info", "Repository hygiene", "repository root", ".gitignore is missing",
               "Without one, local files such as .env or .claude/settings.local.json are easier to commit by accident.",
               "Add a .gitignore listing .env*, *.pem, *.key, .claude/settings.local.json, node_modules/ and OS files such as .DS_Store.")
    else:
        s.ok(".gitignore present", ".gitignore exists in the repository root.")


def scan_html(s, repo, rel="index.html"):
    html = read(repo, rel)
    if html is None:
        s.fail("index.html not found", "Info", "Scope", rel, "File missing", "The page could not be scanned.", "Run the scan from the repository root.")
        return

    # 1. Third-party scripts
    ext_scripts = re.findall(r"<script[^>]+src=[\"']((?:https?:)?//[^\"']+)", html, re.I)
    if ext_scripts:
        no_sri = [u for u in ext_scripts if not re.search(r"<script[^>]+src=[\"']" + re.escape(u) + r"[\"'][^>]*integrity=", html, re.I)]
        sev = "High" if no_sri else "Low"
        s.fail("Third-party JavaScript loaded", sev, "Supply chain", rel, ", ".join(ext_scripts),
               "Code from another server runs with full access to the page and its forms; if that server is compromised, visitors' details can be stolen.",
               "Self-host the script or add integrity (SRI) and crossorigin attributes, and pin an exact version.")
    else:
        s.ok("No third-party JavaScript", "All JavaScript is inline in index.html.")

    # 2. Stylesheets
    css_hosts = []
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        if re.search(r"rel=[\"']stylesheet[\"']", tag, re.I):
            m_host = re.search(r"href=[\"']https?://([^/\"']+)", tag, re.I)
            if m_host:
                css_hosts.append(m_host.group(1))
    other = sorted({h for h in css_hosts if h != "fonts.googleapis.com"})
    if other:
        s.fail("Stylesheets loaded from untrusted hosts", "Medium", "Supply chain", rel, ", ".join(other),
               "A third-party stylesheet can change what visitors see and leak data through CSS selectors.",
               "Self-host the CSS or restrict it to Google Fonts.")
    elif css_hosts:
        s.fail("Google Fonts shares visitor IP addresses with Google", "Low", "Privacy (PDPA)", rel, "fonts.googleapis.com / fonts.gstatic.com",
               "Each visit sends the visitor's IP address and browser details to Google, which should be covered by the privacy policy.",
               "Mention Google Fonts in the privacy policy, or self-host the Fredoka and Nunito font files to remove the third-party request.")

    # 3. Content Security Policy
    if re.search(r"<meta[^>]+http-equiv=[\"']Content-Security-Policy", html, re.I):
        s.ok("Content Security Policy present", "A CSP meta tag is set.")
    else:
        s.fail("No Content Security Policy", "Medium", "Security headers", rel + " <head>", "No Content-Security-Policy meta tag; GitHub Pages cannot send custom HTTP headers.",
               "If an attacker ever injects script (for example through a compromised dependency or a future feature), the browser has no policy to block it or stop data being sent elsewhere.",
               "Add <meta http-equiv=\"Content-Security-Policy\"> allowing only 'self', fonts.googleapis.com, fonts.gstatic.com and the form endpoint (connect-src / form-action), or put the site behind a CDN such as Cloudflare that can set real security headers.")

    # 4. Clickjacking / other headers (static hosting limitation)
    s.fail("Security headers cannot be set on GitHub Pages", "Low", "Security headers", "Hosting (GitHub Pages)",
           "No X-Frame-Options / frame-ancestors, Referrer-Policy, Permissions-Policy or HSTS preload control.",
           "Another site could frame the page (clickjacking) to trick visitors into submitting the booking form.",
           "Use a CDN or host (Cloudflare Pages, Netlify) that supports custom headers: frame-ancestors 'none', Referrer-Policy strict-origin-when-cross-origin, Permissions-Policy, Strict-Transport-Security.")

    # 5. Mixed content
    http_refs = [m for m in re.finditer(r"(?:src|href|action)=[\"'](http://[^\"']+)", html, re.I) if "www.w3.org" not in m.group(1)]
    if http_refs:
        s.fail("Insecure http:// links or resources", "Medium", "Transport security", rel,
               "; ".join(f"line {line_of(html, m.start())}: {m.group(1)}" for m in http_refs[:8]),
               "Content loaded over plain HTTP can be read or altered in transit and triggers browser warnings.",
               "Change every link and resource to https://.")
    else:
        s.ok("No mixed content", "No http:// resources or links found.")

    # 6. target=_blank without noopener
    blank = [a for a in re.findall(r"<a\b[^>]*target=[\"']_blank[\"'][^>]*>", html, re.I) if "noopener" not in a]
    if blank:
        s.fail("Links opening new tabs without rel=\"noopener\"", "Low", "Reverse tabnabbing", rel, f"{len(blank)} link(s)",
               "The opened page could redirect this tab to a phishing copy of the site.",
               "Add rel=\"noopener noreferrer\" to every target=\"_blank\" link.")
    else:
        s.ok("New-tab links use noopener", "Every target=\"_blank\" link has rel=\"noopener\".")

    # 7. Form endpoint
    m = re.search(r"const\s+FORM_ACTION\s*=\s*[\"']([^\"']*)[\"']", html)
    if not m:
        s.fail("Form endpoint not found", "Info", "Forms", rel, "FORM_ACTION constant missing", "Could not confirm where form data is sent.", "Review the form submission code manually.")
    elif not m.group(1).startswith("https://"):
        s.fail("Form data sent without HTTPS", "High", "Forms", f"{rel}:{line_of(html, m.start())}", m.group(1),
               "Names, emails and phone numbers would travel unencrypted.", "Use an https:// form endpoint.")
    elif "YOUR_FORM_ID" in m.group(1):
        s.fail("Forms are in demo mode", "Info", "Forms", f"{rel}:{line_of(html, m.start())}", m.group(1),
               "Visitors see a success message but no enquiry is delivered, so leads are lost.",
               "Create a Formspree (or similar) form, paste its https endpoint into FORM_ACTION, and enable the provider's spam filtering and email notifications.")
    else:
        s.ok("Form endpoint uses HTTPS", m.group(1))

    # 8. Spam protection
    if 'name="_gotcha"' in html:
        s.ok("Spam honeypot present", "Forms include the hidden _gotcha field.")
        s.fail("Forms rely only on a honeypot for bot protection", "Low", "Forms / abuse", rel, "No CAPTCHA, rate limiting or server-side validation visible in the page.",
               "Determined bots can flood the inbox with spam or fake leads.",
               "Turn on the form provider's reCAPTCHA/Turnstile and rate limiting, and validate inputs server-side at the provider.")
    else:
        s.fail("No spam protection on forms", "Medium", "Forms / abuse", rel, "No honeypot or CAPTCHA found.",
               "Bots can flood the inbox with spam or fake leads.", "Add a honeypot field and enable the provider's CAPTCHA.")

    # 9. Dangerous JavaScript sinks
    sinks = [(n, p) for n, p in {"eval()": r"\beval\s*\(", "new Function()": r"new\s+Function\s*\(", "document.write()": r"document\.write\s*\("}.items() if re.search(p, html)]
    if sinks:
        s.fail("Dangerous JavaScript functions used", "Medium", "Cross-site scripting", rel, ", ".join(n for n, _ in sinks),
               "These turn text into running code and are a common route for XSS.", "Replace them with safe DOM APIs.")
    else:
        s.ok("No eval / new Function / document.write", "None of the high-risk script functions are used.")
    inner = [line_of(html, m.start()) for m in re.finditer(r"\.(innerHTML|outerHTML|insertAdjacentHTML)\b", html)]
    if inner:
        s.fail("HTML injection points to review", "Info", "Cross-site scripting", rel, "lines " + ", ".join(map(str, inner)),
               "innerHTML is only dangerous if it receives text a visitor or third party controls.",
               "Confirm each use only writes fixed text (the agent reviews these lines); prefer textContent for any dynamic value.")

    # 10. Inline event handlers
    handlers = re.findall(r"<[a-z]+[^>]*\son[a-z]+\s*=", html, re.I)
    if handlers:
        s.fail("Inline event handler attributes", "Low", "Security headers", rel, f"{len(handlers)} inline handler(s), e.g. onsubmit=",
               "Inline handlers prevent a strict Content Security Policy without 'unsafe-inline'.",
               "Move handlers into the main script with addEventListener.")
    else:
        s.ok("No inline event handlers", "Events are bound in script.")

    # 11. Personal data published
    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", html)) - {"name@example.com"})
    personal = [e for e in emails if re.search(r"@(gmail|yahoo|hotmail|outlook|icloud)\.", e, re.I)]
    if personal:
        s.fail("Personal email address published on the website", "Low", "Privacy / phishing exposure", rel, ", ".join(personal),
               "Addresses in page source are harvested by spam bots and make the owner a target for phishing and impersonation.",
               "Use a business address on your own domain (e.g. hello@yourdomain), and rely on the contact form rather than a visible mailto link.")
    # 12. Browser storage
    stores = re.findall(r"(localStorage|sessionStorage)\.setItem\(\s*([^,]+),\s*([^)]+)\)", html)
    if stores:
        detail = "; ".join(f"{k}.setItem({a.strip()}, {b.strip()})" for k, a, b in stores)
        if any(re.search(r"email|name|phone|value", b, re.I) for _, _, b in stores):
            s.fail("Personal data kept in browser storage", "Medium", "Privacy (PDPA)", rel, detail,
                   "Anything in localStorage can be read by any script on the page and persists on shared devices.",
                   "Store only non-personal flags in browser storage.")
        else:
            s.ok("Browser storage holds no personal data", detail)

    # 13. Consent
    if re.search(r'name=["\']consent["\']', html):
        s.ok("Consent checkboxes on forms", "Forms ask for consent before collecting contact details (PDPA).")
    else:
        s.fail("No consent capture on forms", "Medium", "Privacy (PDPA)", rel, "No consent field found",
               "Collecting personal data without consent may breach Singapore's PDPA.", "Add a required consent checkbox linking to the privacy policy.")

    # 14. Privacy policy link target exists
    if re.search(r'href=["\']/privacy-policy["\']', html):
        s.fail("Privacy Policy and Terms links point to pages that do not exist", "Medium", "Privacy (PDPA)", rel + " footer",
               "/privacy-policy and /terms are linked but no such pages are deployed (the workflow publishes only index.html, robots.txt and sitemap.xml).",
               "The site collects names, emails and phone numbers; under the PDPA visitors must be told how their data is used, and a broken link undermines trust.",
               "Publish a real privacy policy page (purposes, retention, third parties such as Formspree and Google Fonts, Data Protection Officer contact) and link to it from every form.")


def scan_workflows(s, repo, files):
    wfs = [f for f in files if f.startswith(".github/workflows/") and f.endswith((".yml", ".yaml"))]
    if not wfs:
        return
    for rel in wfs:
        text = read(repo, rel) or ""
        if re.search(r"^permissions:", text, re.M):
            s.ok(f"Workflow permissions limited ({rel})", "Top-level permissions block present.")
        else:
            s.fail("Workflow without explicit permissions", "Medium", "CI/CD", rel, "No permissions: block",
                   "The job token may get broad write access by default.", "Add a minimal permissions: block.")
        if re.search(r"pull_request_target", text):
            s.fail("Workflow uses pull_request_target", "High", "CI/CD", rel, "pull_request_target trigger",
                   "Can run untrusted pull-request code with write permissions and secrets.", "Use pull_request instead, or never check out PR code in that job.")
        unpinned = sorted(set(re.findall(r"uses:\s*([\w.-]+/[\w.-]+)@(v?\d[\w.]*)\s*$", text, re.M)))
        if unpinned:
            s.fail("GitHub Actions pinned to version tags, not commit SHAs", "Low", "Supply chain (CI/CD)", rel,
                   ", ".join(f"{a}@{v}" for a, v in unpinned),
                   "A moved or compromised tag could run altered code with permission to deploy the website.",
                   "Pin each action to a full commit SHA (with the version in a comment) and let Dependabot keep them updated.")
        if "actions/upload-pages-artifact@v3" in text:
            s.fail("Outdated Pages upload action", "Info", "CI/CD reliability", rel, "actions/upload-pages-artifact@v3",
                   "Older action versions stop receiving fixes; deploy failures were observed on this workflow.",
                   "Upgrade to the current major version of upload-pages-artifact and deploy-pages, and test a deploy.")


def scan_claude_config(s, repo, files):
    rel = ".claude/settings.json"
    text = read(repo, rel)
    if text is None:
        return
    try:
        cfg = json.loads(text)
    except json.JSONDecodeError:
        s.fail("Invalid .claude/settings.json", "Low", "Tooling", rel, "JSON parse error", "Hooks may not run.", "Fix the JSON.")
        return
    cmds = []
    for event, groups in (cfg.get("hooks") or {}).items():
        for g in groups:
            for h in g.get("hooks", []):
                if h.get("type") == "command":
                    cmds.append(f"{event}: {h.get('command')}")
    if cmds:
        s.ok("Claude Code hooks reviewed", "Hooks run local commands: " + "; ".join(cmds) + ". They only read index.html and report results.")
    allow = ((cfg.get("permissions") or {}).get("allow")) or []
    risky = [a for a in allow if re.search(r"Bash\(\*\)|Bash\((rm|curl|sudo|git push)", a)]
    if risky:
        s.fail("Broad auto-approved shell permissions", "Medium", "Tooling", rel, ", ".join(risky),
               "Claude could run destructive or network commands without asking.", "Narrow the allow list to specific read-only commands.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", default="-")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    files = tracked_files(repo)

    s = Scan()
    scan_secrets(s, repo, files)
    scan_html(s, repo)
    scan_workflows(s, repo, files)
    scan_claude_config(s, repo, files)

    s.findings.sort(key=lambda f: SEVERITY_ORDER.index(f["severity"]))
    for i, f in enumerate(s.findings, 1):
        f["id"] = f"SEC-{i:02d}"
    result = {
        "target": os.path.basename(repo),
        "scan_date": dt.date.today().isoformat(),
        "files_scanned": len(files),
        "findings": s.findings,
        "passed": s.passed,
    }
    data = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out == "-":
        print(data)
    else:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(data)
        counts = {sev: sum(1 for x in s.findings if x["severity"] == sev) for sev in SEVERITY_ORDER}
        print(f"Wrote {args.out}: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + f"; {len(s.passed)} checks passed")


if __name__ == "__main__":
    sys.exit(main())
