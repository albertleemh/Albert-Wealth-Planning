# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A one-page marketing website for a financial planning firm, delivered as a **single self-contained file: `index.html`** (HTML, CSS and vanilla JS, no frameworks, no build step, no dependencies). Keep it a single file: no external JS/CSS other than Google Fonts, and icons stay as inline SVG.

## Running / checking

There is no build, lint or test tooling. Open `index.html` directly in a browser.

For headless checks, Playwright is available here (`require('playwright')`, `chromium.launch()`). Scroll-reveal content stays invisible until it has been scrolled into view, so a full-page screenshot taken straight after load shows blank sections. Scroll through the page first (e.g. `scrollTo` in steps), then take the screenshot. Check at a phone width (~390px) and a desktop width (~1280px).

## Where editable content lives (keep these grouped)

Site-wide settings are split across three places on purpose, and the top-of-file comment documents this:

1. **`<head>`**: title, meta description, Open Graph tags and favicon, all marked `EDIT:`. These are hard-coded so crawlers can read them without running JS.
2. **`:root` CSS variables**: brand colours and fonts. `--accent` (#13A579) is too light for text on the off-white background, so emerald *text* uses `--accent-text` (#0D7A59), and primary buttons put navy text on the emerald fill. Keep text at WCAG AA contrast.
3. **`CONFIG` and `FORM_ACTION` at the top of the `<script>`** (end of `<body>`): firm name, tagline, contact details, hours and social links.

## How the JS wires things together

- **Content injection:** on load, elements with `data-config="key"` get `CONFIG[key]` as their text, elements with `data-config-href="key"` get an href (from `CONFIG.social`, plus the derived `phoneHref`/`emailHref`), and `data-config-list="hours"` is rebuilt from `CONFIG.hours`. To make new text configurable, add a key to `CONFIG` and tag the element. Don't hard-code the firm name in the body.
- **Reveal animations:** the script adds a `js` class to `<html>`; `.js .reveal` starts hidden and an IntersectionObserver adds `.visible`. Without JS, or with `prefers-reduced-motion`, everything shows immediately.
- **Testimonials:** a CSS scroll-snap carousel below 900px that becomes a 3-column grid at 900px and up. The dots are generated from `#t-track`'s children, so adding or removing a `<li class="t-card">` needs no JS change. Placeholder testimonials are marked `PLACEHOLDER TESTIMONIAL`.
- **Enquiry form:** validation rules live in the `validators` object, keyed by each field's `name`. A field is validated only if it has an entry there, and it shows its error by toggling `.invalid` on its `.field` wrapper, which reveals the `.error-msg` already in the markup. The honeypot field is named `_gotcha` (Formspree's convention); if it is filled in, the form fakes a success. While `FORM_ACTION` contains `YOUR_FORM_ID` the form runs in **demo mode**: it simulates success and sends nothing. Otherwise it POSTs `FormData` with `Accept: application/json`.
- **Section ids** the navigation relies on: `#hero`, `#how-we-help`, `#testimonials`, `#enquiry` (the form) and `#contact` (the footer). `scroll-padding-top` uses `--nav-h` so the sticky header doesn't cover section headings.

## Hosted preview

A private preview copy is published as a claude.ai artifact (slug `3d72c06b-ea5a-4daa-a6ff-70f7ee345446`). It doesn't update by itself: after you change `index.html`, republish it with `publish_files` to keep the preview current. Network requests are blocked inside the artifact, so only demo mode works there.

## Security scanning

`.claude/agents/security-scanner.md` is a Haiku subagent that follows the project skill `.claude/skills/cyber-security/` (checklist + `scripts/build_report.py`, which needs `python-docx`) and saves a Word report as `security/Security_Assessment_Report_<date>.docx`. It is read-only on the rest of the repo.
