# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A one-page marketing website for a financial planning firm, delivered as a **single self-contained file: `index.html`** (HTML, CSS and vanilla JS, no frameworks, no build step, no dependencies). Keep it a single file: no external JS/CSS other than Google Fonts, and icons stay as inline SVG.

## Running / checking

There is no build, lint or test tooling. Open `index.html` directly in a browser.

For headless checks, Playwright is available here (`require('playwright')`, `chromium.launch()`). Scroll-reveal content stays invisible until it has been scrolled into view, so a full-page screenshot taken straight after load shows blank sections. Scroll through the page first (e.g. `scrollTo` in steps), then take the screenshot. Check at a phone width (~390px) and a desktop width (~1280px).

## Where editable content lives (keep these grouped)

Site-wide settings are split across three places on purpose, and the top-of-file comment documents this. Search for `EDIT:` to find every placeholder.

1. **`<head>`**: title, meta description, keywords, canonical URL, Open Graph/Twitter tags, favicon and the **JSON-LD structured data** (`FinancialService`, `Person`, `WebSite`, `FAQPage`). These are hard-coded so crawlers can read them without running JS. The `FAQPage` answers must match the visible FAQ text word for word.
2. **`:root` CSS variables**: the cute, family-friendly palette (coral, sun, mint, sky, lilac on a warm cream background) and fonts (Fredoka headings, Nunito body). Coral and yellow are too light for text, so coloured *text* uses `--coral-text` / `--mint-text`, and buttons put dark `--ink` text on coloured fills. Keep text at WCAG AA contrast.
3. **`CONFIG` and `FORM_ACTION` at the top of the `<script>`** (end of `<body>`): phone, WhatsApp number and message, email, address, checklist PDF URL, hours, social links, the popup delay, and `CONFIG.event` (the lunch-talk invitation: title, speaker, date, start/end time, venue, perks, popup delay). When the event changes, also update the `Event` object in the `<head>` JSON-LD.

`robots.txt` and `sitemap.xml` sit next to `index.html` and are deployed with it; update the domain in both, and in the `<head>`, when the real domain is known.

## How the JS wires things together

- **Content injection:** elements with `data-config="key"` get `CONFIG[key]` as their text; elements with `data-config-href="key"` get an href from `CONFIG.social` plus the derived `phoneHref`, `emailHref`, `whatsappHref` and `checklistUrl`; `data-config-list="hours"` is rebuilt from `CONFIG.hours`.
- **Reveal animations:** the script adds a `js` class to `<html>`; `.js .reveal` starts hidden and an IntersectionObserver adds `.visible`. Stats with `data-count` count up when seen. Without JS, or with `prefers-reduced-motion`, everything shows immediately and all CSS animations are switched off.
- **Savings calculator** (`#calculator`): goal pills load presets, four range sliders feed a future-value calculation (monthly compounding), and the result updates the monthly figure, the "you put in / growth" legend and the jar SVG. A summary is written into the hidden `calc_summary` field of the calculator's email form.
- **Lead forms:** every `form.lead-form` (calculator report, checklist download, checklist popup, consultation booking) shares one handler. Every `[required]` field is validated by its type (email, tel ≥ 8 digits, checkbox, radio group, or text ≥ 2 chars) and shows its error by toggling `.invalid` on its `.field` wrapper. Each form's `data-form-type` is sent as `form_type`. On success the form hides and its next sibling `.success` shows, with confetti. The honeypot field is `_gotcha`. While `FORM_ACTION` contains `YOUR_FORM_ID`, forms run in **demo mode**: they simulate success and send nothing.
- **Lead capture extras:** a mobile sticky CTA bar (shown after the hero, hidden over the booking form), a desktop WhatsApp bubble, and a checklist `<dialog>` that opens on exit intent (desktop) or after `CONFIG.popupDelaySeconds` (mobile), at most once per session and never after a lead is captured (`localStorage` key `alwp_lead`). A second `<dialog id="event-pop">` invites visitors to the lunch talk after `CONFIG.event.popupDelaySeconds` (10s): once per visit, never after an RSVP (`alwp_event_rsvp`), not while another dialog is open or the visitor is typing, and never after the event ends (Singapore time). Its RSVP form uses `form_type` `event_rsvp`. The checklist popup never opens on top of another dialog.
- **AI chat widget** (bottom-right `#chat-launch` / `#chat-panel`): a retrieval-augmented assistant that runs in the browser. `CHAT_KB` in the script is the knowledge base (title `t`, sample question `q`, keywords `k`, answer `a`, optional `cta`); questions are tokenised (with the `SYN` synonym map and `STOP` words) and ranked with BM25, and the best entry is shown with its source. Below a score of 1.5 the bot hands over to Albert instead of guessing. To answer something new, add a `CHAT_KB` entry. If `CONFIG.chat.endpoint` is set to an HTTPS URL, the top entries are POSTed there as `{question, context, history}` and its `{answer}` is shown (fallback: local answer). Never put an AI API key in the page. All chat text is rendered with `textContent`.
- **Voice greeting:** on the visitor's first click (browsers only allow speech after a user gesture), `speechSynthesis` speaks `CONFIG.chat.greeting` once per visit, and the same text shows in the `#chat-tip` bubble. The 🔊 button in the chat header turns it off (`localStorage` key `alwp_voice_off`). The desktop WhatsApp bubble sits bottom-left so it doesn't overlap the chat launcher.
- **Analytics:** events (`cta_click`, `form_start`, `generate_lead`, `calculator_used`, `popup_shown`, `chat_open`, `chat_question`, `voice_greeting`) are pushed to `window.dataLayer` for Google Tag Manager / GA4.
- **Testimonials:** a scroll-snap carousel below 900px that becomes a 3-column grid at 900px and up; dots are generated from `#t-track`'s children. Placeholders are marked `PLACEHOLDER TESTIMONIAL`.
- **Section ids:** `#hero`, `#how-we-help` (services), `#how`, `#calculator`, `#freebie`, `#about`, `#testimonials`, `#faq`, `#enquiry` (booking form) and `#contact` (footer). The validation hook requires `#hero`, `#how-we-help`, `#testimonials`, `#enquiry` and `#contact`. `scroll-padding-top` uses `--nav-h` so the sticky header doesn't cover headings.

## Security scanning

The project sub-agent `security-scanner` (`.claude/agents/security-scanner.md`, runs on Haiku) follows the `cyber-security` skill: `scripts/scan_site.py` scans the page, workflow, Claude config and tracked files into `security/findings-<date>.json`, the agent adds its manual review, and `scripts/build_report.py` writes `security/Security-Assessment-Report-<date>.docx` (needs `python-docx`). It only writes inside `security/`. Ask for "a security scan" or invoke the agent by name.

## Hosted preview

A private preview copy is published as a claude.ai artifact (slug `3d72c06b-ea5a-4daa-a6ff-70f7ee345446`). It doesn't update by itself: after you change `index.html`, republish it with `publish_files` to keep the preview current. Network requests are blocked inside the artifact, so only demo mode works there.
