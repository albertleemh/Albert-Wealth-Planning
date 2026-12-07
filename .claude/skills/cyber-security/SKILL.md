---
name: cyber-security
description: Security-scan a static website or small web repo (HTML, inline JS/CSS, forms, CI workflows, Claude Code config) and record findings with severity, evidence and fixes. Use when asked for a security scan, security audit, vulnerability check or security assessment report.
---

# Cyber security scan

A defensive, read-only review. Never exploit, never send requests to third-party hosts, never change project files except the report outputs.

## 1. Scope and inventory
- List the tracked files: `git ls-files`. Note what is shipped to users (for this repo: only `index.html`, per `.github/workflows/deploy-pages.yml`) versus repo-only files.
- Record the commit scanned: `git rev-parse --short HEAD`.
- Run the existing gate first and include its output as evidence: `python3 .claude/hooks/validate_site.py index.html`.

## 2. Checks (work through every row)
| Area | What to look for |
|---|---|
| Secrets | API keys, tokens, private keys, passwords in any tracked file or git history (`git log -p \| grep -nE 'sk-\|AKIA\|ghp_\|AIza\|PRIVATE KEY'`). |
| XSS / DOM injection | `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, `new Function`, string `setTimeout`, inline `on*=` handlers fed by data, `javascript:` URLs. Is any user/URL input reflected? |
| Third-party code | `<script src>`, stylesheets, fonts, iframes from other origins; missing Subresource Integrity; `preconnect` hosts. |
| Links | `target="_blank"` without `rel="noopener noreferrer"`; `http://` (mixed content); `mailto:`/`tel:` built safely. |
| Forms | Action URL is HTTPS; method POST; client-side validation present (and noted as not a security control); honeypot/anti-spam; no sensitive data requested unnecessarily (financial firm: no account numbers, ID numbers); error messages don't leak internals; demo mode can't be mistaken for real submission. |
| Security headers | CSP (meta or host), `Referrer-Policy`, `X-Content-Type-Options`, frame protection (`frame-ancestors`), HSTS, Permissions-Policy. Note that GitHub Pages cannot set custom headers, so recommend `<meta http-equiv="Content-Security-Policy">` / `<meta name="referrer">` where possible. |
| Privacy / compliance | Trackers or analytics, cookies, privacy-notice link near the form, financial-advice disclaimer, PII handling (GDPR/PDPA). |
| CI / supply chain | GitHub Actions pinned to tags vs SHAs, `permissions:` least privilege, `pull_request_target`, secrets in workflows, untrusted input in `run:`. |
| Claude Code config | `.claude/settings.json` hooks and permissions (commands that run automatically), skills from external sources (see `.claude/skills/SOURCES.md`), anything that runs network or shell code. |
| Dependencies | Any `package.json`, `requirements.txt`, lockfiles: outdated or vulnerable packages. |

Optional dynamic check (local only): load `index.html` with Playwright from a `file://` URL, capture console errors and every network request, and confirm only expected hosts (Google Fonts) are contacted.

## 3. Rate each finding
Severity: **Critical** (exploitable now, data/secret exposure) · **High** (likely exploit or serious exposure) · **Medium** (defence-in-depth gap with real impact) · **Low** (hardening) · **Info** (good practice observed / no action).
Each finding needs: id (SEC-01…), title, severity, location (`file:line`), evidence (the exact snippet or command output), impact, recommendation. Do not invent findings; if a check passes, record it under "Controls verified".

## 4. Report
Write the findings to a JSON file in the scratchpad or `/tmp` with this shape, then build the Word report:

```json
{
  "title": "Security Assessment Report",
  "target": "Albert Wealth Planning website",
  "commit": "abc1234",
  "date": "2026-12-07",
  "assessor": "security-scanner agent (Claude Code)",
  "scope": ["index.html", "..."],
  "methodology": ["Static review of ...", "..."],
  "executive_summary": "Two to four sentences: overall risk and top actions.",
  "overall_risk": "Low",
  "findings": [
    {"id": "SEC-01", "title": "...", "severity": "Medium", "location": "index.html:123",
     "evidence": "...", "impact": "...", "recommendation": "..."}
  ],
  "controls_verified": ["No third-party scripts", "..."],
  "recommendations": ["Prioritised action 1", "..."]
}
```

```bash
python3 .claude/skills/cyber-security/scripts/build_report.py findings.json security/Security_Assessment_Report_YYYY-MM-DD.docx
```

The script needs `python-docx` (`pip install python-docx` if missing). Confirm the `.docx` exists and is non-empty before reporting back.
