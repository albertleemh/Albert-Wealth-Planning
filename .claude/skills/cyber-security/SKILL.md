---
name: cyber-security
description: Security-scan this static website repository (index.html, deploy workflow, Claude Code config and all tracked files) and produce a Security Assessment Report as a Word (.docx) file in the security/ folder. Use when asked for a security scan, security review, vulnerability check, security audit or security assessment report of the site.
---

# Cyber security assessment

A repeatable security assessment for this one-page marketing site. It combines an automated scan with a short manual review, and ends with a Word report in `security/`.

The site is static (GitHub Pages), so the real risks are: leaked secrets in a public repo, third-party code, how visitors' personal data (names, emails, phone numbers) is collected and sent, browser-side script injection, missing security headers, privacy compliance (Singapore PDPA), and the CI/CD deploy pipeline.

## Steps

Run everything from the repository root.

1. **Automated scan.** Write the results into the work file:

   ```bash
   python3 .claude/skills/cyber-security/scripts/scan_site.py --repo . --out security/findings-$(date +%F).json
   ```

2. **Manual review.** Read the JSON, then check what the script cannot judge:
   - **innerHTML lines** listed in the "HTML injection points" finding: open each line in `index.html`. If it only writes fixed text or numbers the page computed itself, leave the Info finding and say so in its evidence. If any visitor-supplied or fetched value reaches it, raise it to **High** (XSS).
   - **Form submission code** (`FORM_ACTION`, `fetch`, `FormData`): confirm data only goes to the HTTPS endpoint, nothing personal is logged to the console in production mode, and the honeypot is checked.
   - **Links and redirects**: `wa.me`, `mailto:`, `tel:`, social links built from `CONFIG`; confirm none take a value from the URL (`location`, query strings, hash) without validation (open redirect).
   - **Deploy workflow** in `.github/workflows/`: what is published, which permissions the token has, and which actions run.
   - **Claude Code hooks** in `.claude/settings.json` and `.claude/hooks/`: what commands run automatically.
   - **Privacy**: consent checkboxes, privacy policy link, what personal data is visible on the page.

   Edit the JSON to record your conclusions:
   - Adjust a finding's `severity`, `evidence` or `recommendation` where the review changes it.
   - Add new findings with `"source": "manual"`, using the same fields (`id`, `title`, `severity`, `category`, `location`, `evidence`, `impact`, `recommendation`).
   - Renumber ids `SEC-01`, `SEC-02`, … in severity order (Critical, High, Medium, Low, Info).
   - Add a top-level `"executive_summary"`: 2–3 short paragraphs in plain English for a non-technical business owner (overall risk, the most important fixes, what is already done well). Separate paragraphs with a blank line (`\n\n`).
   - Never put a real secret value in the JSON or the report: write the file and line, and mask the value (e.g. `sk-ant-…`).

3. **Build the Word report:**

   ```bash
   python3 .claude/skills/cyber-security/scripts/build_report.py security/findings-$(date +%F).json security/Security-Assessment-Report-$(date +%F).docx
   ```

   If it says python-docx is missing, run `pip install python-docx` and retry.

4. **Finish.** Keep the findings JSON next to the report (it lets the next scan be compared). Do not edit `index.html` or any other site file: this skill reports, it does not fix.

## Severity rules

| Rating | Use when |
|---|---|
| Critical | Exploitable right now with serious impact: a live secret in the repo, a script that can steal form data. |
| High | Likely to be exploited, or personal data exposed: form data over HTTP, unsanitised user input into innerHTML, unpinned third-party script without SRI. |
| Medium | Weakens defences or compliance: no CSP, missing privacy policy, no spam protection, broad CI permissions. |
| Low | Hardening gap with limited impact: no noopener, actions pinned to tags, personal email published. |
| Info | Observation or operational issue: demo-mode forms, review notes, outdated tooling. |

## Report contents

`build_report.py` produces: title page with overall rating, executive summary with severity counts and priority actions, scope and methodology, findings summary table, detailed findings (location, evidence, impact, recommendation), passed checks, limitations, and a severity appendix.
