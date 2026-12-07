---
name: website-design-polish
description: Raise the visual design of a marketing or landing page to a polished, professional standard without changing its content, structure or behaviour. Use when asked to improve, modernise, refine or polish the look of a website or page.
---

# Website design polish

Improve how a page *looks and feels* while keeping what it *says and does*. Work in this order and stop at each check.

## 1. Audit first
Take a full-page screenshot at 1280px and at 390px (scroll through first so scroll-reveal content is visible). Note the three weakest areas against this list:
- **First screen:** does it have one strong visual, or just text on a background?
- **Hierarchy:** is there one obvious focal point per section, and is the main call to action the most prominent element?
- **Rhythm:** do sections alternate in tone, or does the page read as one long, flat column?
- **Proof:** are numbers and social proof given visual weight, or buried in small text?
- **Finish:** consistent radii, shadows, icon style and spacing?

## 2. Design rules
- **One visual idea from the subject.** Give the hero a picture that shows the outcome the customer wants (for a planning firm: a plan that is on track), built in HTML/CSS or inline SVG. No stock photos, no emoji.
- **Colour discipline.** Keep the brand palette: one dominant, one support and one accent. Use the dark brand colour as full-width bands to create rhythm. Accent colours only for actions and highlights.
- **Type scale.** Four sizes at most. Serif display for headings and key numbers, sans-serif for everything else. Headings use `text-wrap: balance` and slightly tight letter-spacing.
- **Spacing.** Use an 8px-based scale. Give desktop sections more air than mobile ones.
- **Depth.** Use soft, layered shadows (a tight shadow plus a wide, faint one), never one heavy shadow. Use one corner radius family.
- **Motion.** One purposeful entrance animation plus hover feedback. Everything is disabled under `prefers-reduced-motion`.
- **Don't add claims.** Never invent statistics, ratings, awards or testimonials to fill a design. Reuse the facts already on the page.

## 3. Preserve
- All section ids, anchor links, form field names, validation and config hooks.
- Accessibility: WCAG AA contrast (check text on every new background), visible focus states, labelled controls, alt text or `aria-hidden` on decorative art.
- Any single-file or no-dependency constraint in the project's CLAUDE.md.

## 4. Verify
- Re-screenshot at 1280px and 390px, and compare with the audit screenshots side by side.
- Confirm there is no horizontal scroll at 360px and that the form still validates and submits.
- Report what changed, section by section, in plain language.
