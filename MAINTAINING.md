# Maintaining this profile

This repository powers the README shown on [github.com/anselhyan](https://github.com/anselhyan).
It must stay **public** for GitHub to display it. Nothing in it comes from, or may
point into, a private repository.

## Layout

| Path | What it is | Edit by hand? |
| --- | --- | --- |
| `README.md` | The profile page itself (text + image layout) | Yes |
| `data/profile.json` | Content for every generated graphic | Yes |
| `assets/banner.svg` | Hero banner, generated (text from `data/profile.json` → `banner`) | **No** — regenerate |
| `assets/src/axel-o6-bust.webp` | Axel portrait used in the banner (Aiichiro character, outfit O6) | Replace to change the art |
| `assets/src/michi.webp` | Michi illustration (owner-supplied, background removed); eye/tag positions in `scripts/michi.py` | Replace + update `EYES`/`TAG` |
| `assets/fonts/` | Cinzel, Oswald, Plus Jakarta Sans (OFL), subset into every SVG | No |
| `data/icons.json` | Toolkit logos from Simple Icons (CC0); categories in `profile.json` → `toolkit` | Via the generator |
| `assets/emblem.svg` | Optional monogram avatar (not applied to the account) | Optional |
| `assets/generated/` | Themed SVGs built from `data/profile.json` | **No** — regenerate |
| `scripts/` | Asset generator, stats card, project discovery, quality gate | Rarely |
| `.github/workflows/` | Automation (below) | Rarely |
| `output` branch | Daily snake + activity card, written by Actions | **No** |

## Common changes

**Change taglines, journey, toolkit, interests or links shown in graphics**

1. Edit `data/profile.json`.
2. Run `pip install -r requirements.txt` once, then `python scripts/build_assets.py`.
3. Commit `data/profile.json`, `assets/banner.svg` and `assets/generated/`. The *Quality* workflow fails
   if the generated files are out of date.

**Change About / Journey / project descriptions** — edit the text in `README.md`.

**Design system** — the aiichiro.id dark mode: background `#0b0a0d`, panels `#131116`/`#17141b`,
ivory `#f2ede4`, gold `#c9a45c`/`#e2c792`, red `#ff2e55`, maroon `#8c1028`, purple `#b026ff`
(maroon glow left, purple glow right, red/purple corner brackets, red→gold progress lines).
Light theme uses the site's light tokens. Type: Cinzel (display), Oswald (labels), Plus Jakarta
Sans (text). Colours live in `THEMES` in `scripts/build_assets.py`; no neon or flashing effects.

**Add a featured project card**

1. Add an object to `projects` in `data/profile.json` (`id`, `label`, `name`,
   `subtitle`, `status`, `tags`, `stack`; `featured: true` gives the large card with
   the abstract UI sketch).
2. Run the generator, then copy an existing `<a><picture>…</picture></a>` block in
   the *Projects* section of `README.md` and change the file names to
   `project-<id>-dark.svg` / `project-<id>-light.svg`.

**List a public repository automatically** — give the repository the topic
`showcase` (repo page → ⚙ next to *About* → Topics). The weekly *Discover public
projects* workflow adds it to the table between the `PROJECTS` markers. Only
public, non-fork, non-archived repositories you own are eligible.

**Add a social link** — add it to `links` in `data/profile.json`, run the
generator, then copy a button block in the *Connect* section of `README.md`.
Only add accounts you have verified; never add a personal e-mail or phone number.

## Automation

| Workflow | When (WIB) | What it does | Permissions |
| --- | --- | --- | --- |
| Refresh profile assets | Daily 00:30 | Contribution snake + activity card → `output` branch | `contents: write` |
| Discover public projects | Monday 08:00 | Updates the public project table in `README.md` | `contents: write` |
| Quality | Every push, Sunday 09:00 | Generated assets current, README paths, SVG sanity, leak patterns, link check | `contents: read` |
| Workflow health | Wednesday 10:00 | Checks the last runs + asset freshness, keeps schedules enabled | `actions: write`, `contents: read` |

All workflows use only the built-in `GITHUB_TOKEN` — no personal tokens, no paid
services — and every third-party action is pinned to a full commit SHA. When a
scheduled run fails, GitHub e-mails the account owner automatically. Every
workflow can also be started by hand from the *Actions* tab (**Run workflow**).

**About the activity numbers.** The card and snake mirror the public contribution
graph. Work in private repositories only counts there if you switch on
*Settings → Public profile → Contributions & activity → Include private
contributions*; GitHub then adds anonymous counts — never repository names.

## Local preview

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

Open `http://127.0.0.1:8765/assets/generated/` to inspect graphics. Before any
commit: `python scripts/check_readme.py` and `gitleaks dir --redact --no-banner`.
