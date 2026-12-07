# Installed skills

Project-level Agent Skills for this repo. Claude Code loads every folder here that has a `SKILL.md`.

| Skill | Source (listed on skills.sh) | Pinned commit | Licence |
|---|---|---|---|
| `frontend-design` | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/frontend-design) | `c82f95b` | Apache-2.0 (LICENSE.txt) |
| `webapp-testing` | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/webapp-testing) | `c82f95b` | Apache-2.0 (LICENSE.txt) |
| `web-design-guidelines` | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) | `5a37a63` | MIT (per upstream README) |
| `website-design-polish` | Written for this project | — | — |
| `cyber-security` | Written for this project (used by the `security-scanner` agent) | — | — |

Installed by copying the folders from GitHub (the same files `npx skills add <owner/repo>` installs).
Every file was read before it was added. `web-design-guidelines/references/command.md` matches its published SHA-256
`d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234`.

To update one, re-copy its folder from the upstream repo and review the diff before committing.
