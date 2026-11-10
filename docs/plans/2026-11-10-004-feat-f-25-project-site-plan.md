---
title: F-25 The project site - Plan
type: feat
date: 2026-11-10
origin: docs/PRD.md
artifact_contract: ce-unified-plan/v1
artifact_readiness: implementation-ready
product_contract_source: legacy-requirements
execution: code
---

# F-25 The project site - Plan

## Goal Capsule

- **Objective.** A developer who hears about Map opens one page, understands Map in one screen, and can install it from that page. Every command and every number on the page is true on the day of the build. This is F-25 (the project site) in EP-09 (release and adoption).
- **Means.** A static site in `site/`. One standard-library Python script builds it from the same source files as the README. The default test suite checks it. One workflow builds it, and the deploy job of that workflow waits for David. The choices are under Key Technical Decisions.
- **Authority.** AGENTS.md first. Then docs/PRD.md and docs/EPICS.md. Then the shared decisions in docs/plans/INDEX-release.md. Then this plan. When two disagree, the higher one wins, and the lower one changes in the same commit.
- **Execution profile.** Two pull requests into `main` build the site. The first holds the build pipeline and a plain page. It starts when two things are in `main`. One is `docs/install-lines.json` of F-23 (install in one step). The other is the feature table of F-24 (the public comparison), with its read functions. This follows the order in docs/ROADMAP.md and docs/plans/INDEX-release.md. The second holds the design, and it needs David's choice of a direction. A go-live step follows, and only David starts it. That step has one small pull request for the public address. The two pull requests are separate because David reviews and merges each one (AGENTS.md, "Git"). A script review and a visual review do not fit one sitting.
- **Stop and ask David when:**
  - a step would make anything public, turn Pages on, set the site variable, or start a deploy;
  - a step needs a token, an account, or a paid plan;
  - a source file that another release plan owns must change before the site can read it;
  - a design choice looks like the Converse shoe brand;
  - a check needs a real API key;
  - the example result needs its index, and a first index costs money, so it starts only when David asks for it (shared decision 4).
- **Tail.** The review gate in AGENTS.md runs on each pull request head. David merges. Only David starts a deploy, at go-live and after it.

---

## Product Contract

### Summary

Build a one-page site for Map in `site/`. The page says what Map is and shows the install line. It explains the three lenses and what leaves the machine. It shows the comparison, names the skills, and places Map in the Converse Insights family. A build script fills the page from source files that three other plans own. They are F-23 (install in one step), F-24 (the public comparison), and F-26 (setup and usage skills). So the page holds no copy of a fact. Content that does not exist yet shows an honest empty state, and David names the empty states that may ship. A placeholder blocks a deploy. The look comes from a design process that uses the installed UI and UX skills. That process gives David three directions to choose from. Everything works while the repo is private: a local preview and a workflow artifact. The deploy job exists, and it runs only when David starts it, after he confirms the site target.

### Problem Frame

Map works, but a new person meets it through a checkout and a long README. EP-09 (release and adoption) says why that fails. A tool that is hard to install is not tried. A claim with no numbers is not believed. The story of F-25 (the project site) asks for one screen that explains Map and one line that installs it. David asked on 2026-11-10 for a GitHub site that uses the UI and UX skills to make "something really cool and funky".

Three conditions shape the work. The repo is private, and it stays private until David says otherwise (AGENTS.md hard rule 10). F-23 (install in one step) plans the install line, and F-24 (the public comparison) plans the data files. Neither is built yet. The published run of that comparison waits for F-18 (symbol lookup) and for the record of F-21 (the Augment comparison). The symbols lens of F-18 (symbol lookup) is not built, so the page cannot present three working lenses today.

### Requirements

**What the page says**

- **One screen (the story of F-25, the project site).** The first screen says what Map is, shows the install line, and shows one example result. Quality bars names the two screen sizes.
- **Install (the acceptance of F-25, the project site).** The page shows the install line of F-23 (install in one step). It is the uv line over HTTPS of the active source. A person can copy it.
- **How it works.** The page explains the three lenses: meaning, exact text, and symbols. It explains the local index. It says what leaves the machine.
- **Comparison.** The page shows the feature table and the benchmark charts of F-24 (the public comparison).
- **Skills.** The page names the setup skill and the usage skill of F-26 (setup and usage skills). It links to the steps that install them.
- **Family, docs, license.** The page says that Map is one member of the Converse Insights family. It links to the docs. It names the license.

**Honesty**

- **A number is measured or it is absent (shared decision 5; risk R1, vendor quality claims).** The page shows a benchmark number only when the record of F-24 (the public comparison) holds it. Each such number shows its tool version, its date, and the command that produced it.
- **A quoted fact needs David's yes.** A list price in the feature table is a quoted fact, not a measured number. The plan of F-24 (the public comparison) asks David if the table can hold one. This plan does not assume his answer. On his yes, a feature cell shows the fact as the feature table holds it. The cell also shows its source and its check date. Until then, the table holds no list price, and the page shows none.
- **A token count has its label.** The page prints the token label of F-24 (the public comparison) whenever it shows a token count. The label names the count endpoint, the model, and the word "estimate". The record holds a token count only on David's yes in that plan.
- **"Not run" is a state (the acceptance of F-24, the public comparison; AGENTS.md hard rule 8).** A tool that was not run says "not run". A loss for Map looks the same as a win.
- **No early claim (AGENTS.md hard rule 7; shared decision 6).** No text says that Map replaces Augment.
- **Missing content says so.** Three regions can be empty. They are a lens that is not built, a benchmark that has not run, and skills that are not merged. Each one shows an honest empty state. David names the empty states that may ship.
- **No private data (shared decision 5).** The page shows no name, no path, and no code of a private repo. A check with a deny list enforces this.

**One source for each fact**

- **Not a copy (the acceptance of F-25, the project site; shared decision 7).** The build reads the install line and the numbers from the same source files as the README.
- **One place for the repo address (shared decision 2).** The site reads the repo URL from `docs/install-lines.json` of F-23 (install in one step). This plan keeps no second copy, so a repo rename stays a one-file change.

**Reach**

- **Phone, keyboard, light and dark (the acceptance of F-25, the project site).** The page works on a phone, with a keyboard only, and in both themes.
- **Reduced motion and no JavaScript.** The page respects the reduced-motion setting. Its core content works with JavaScript off.

**Speed and privacy**

- **Fast.** The page meets the thresholds under Quality bars.
- **No trackers, no accounts (shared decision 9).** The page loads nothing from another host. It sets no cookie.

**Brand**

- **Distinctive (David's request, 2026-11-10).** The design process uses the installed UI and UX skills, and the result does not look like a template.
- **Not the shoe brand.** The page uses no star mark and no wordmark like the Converse shoe brand. The name is always "Converse Insights Map", or "Map" next to "Converse Insights".

**Private until David says**

- **All build and design work finishes while the repo is private (shared decision 1).** A local preview and a workflow artifact are enough to review it.
- **The deploy waits for David (the acceptance of F-25, the project site; AGENTS.md hard rule 10).** The site is one of the four public targets. It needs David's typed confirm for that target. Each later deploy is also David's act.
- **A placeholder blocks a deploy.** A page with a marked placeholder cannot go live.
- **An empty state blocks a deploy until David names it.** A page with an empty state goes live only when `ships_empty` holds that region.

**Proof**

- **One workflow (the acceptance of F-25, the project site; "Done when" of EP-09, release and adoption).** The site builds from files in this repo and deploys with one workflow.
- **No key, no network (AGENTS.md "Tests"; shared decision 8).** The default suite passes with neither.

### Scope Boundaries

- **Out of scope (EP-09, release and adoption; the request).** A docs platform, a blog, analytics, sign-up forms, accounts, and telemetry.
- **Other plans.** F-23 (install in one step) owns the install lines and `docs/install-lines.json`. F-24 (the public comparison) owns the feature table, the benchmark record, the harness, and the comparison page in the docs. F-26 (setup and usage skills) owns the plugin and the skills. This plan owns `site/`, the two site scripts, and `.github/workflows/site.yml`. No plan owns a Converse Insights family site.

Considered and not built:

- **A Lighthouse run in CI.** It needs Node and a pinned npm package on the runner. The local browser checks measure the same page. Add it if a regression reaches `main` unseen.
- **Screenshots in CI.** A headless capture adds a flaky step. The agent that opens the pull request makes local captures. Add it if reviewers cannot run the preview.
- **A preview at a URL for each pull request.** GitHub Pages has no private preview on this plan, and a public preview breaks shared decision 1. The artifact is the preview.
- **A contrast calculator in the suite.** Lighthouse measures the rendered text pairs in both themes. The browser pass reads the other pairs, and the pull request lists each one. A token table would miss pairs.
- **A custom 404 page.** The site has one page, and relative addresses break on a 404 path.
- **A switch that hides repo links.** The strict link check blocks a deploy with dead links. Add the switch only if David wants the site public before the repo.
- **A Markdown renderer for README sections.** The standard library has none. The page keeps its own short copy and links to the README.
- **A test that asks the example question on a live index.** It needs a key. A test compares the keys of the example with a hit from the stubbed index.
- **A second parser for the comparison files.** The site calls the read functions of F-24 (the public comparison).
- **A CSS framework.** Tailwind needs a build tool that this repo does not have.
- **A config key for the address of a family site.** No family site exists. The link is a one-line change later.
- **A family-wide name for the theme key, and a second token prefix.** No family site exists, and browser storage belongs to one origin. Add them when a family site shares the origin.
- **A deploy on each push to `main`.** Each deploy is David's act (see Decisions for David).
- **The plugin install line on the page.** F-26 (setup and usage skills) adds that line to `docs/install-lines.json`. The page links to the README steps. Add one more key to the reader if David wants the line on the page.
- **A new README section.** docs/plans/INDEX-phase-1.md fixes the list of README sections. Shared decision 12 gives this plan one row in the README "Docs" table, and no section. The build commands go in `site/README.md`.

#### Deferred to Follow-Up Work

- Adoption by a Converse Insights family site, when that site exists. The link from the header to that site comes with it.
- A second page, if the comparison grows too long for one page.

### Sources

- docs/PRD.md: F-25 (the project site), F-23 (install in one step), F-24 (the public comparison), F-26 (setup and usage skills), F-18 (symbol lookup), F-21 (the Augment comparison), goals, constraints, and risk R1 (vendor quality claims). docs/EPICS.md: EP-09 (release and adoption). docs/ROADMAP.md: the release track. docs/plans/INDEX-release.md: the worklist and shared decisions 1 to 13. docs/plans/INDEX-phase-1.md: the list of README sections. AGENTS.md: hard rules 5, 7, 8, 9, and 10, "Git", "Review gate", "Tools", "Tests", and "Conventions". README.md: "Install", "First index", "Search", "What leaves the machine", and "Status".
- Repo facts, read on 2026-11-10:
  - `scripts/openrouter_live_check.py` and `tests/test_live_check.py` show the pattern for a tested script.
  - `src/converse_map/cli.py` has the commands `index`, `status`, `search`, `exact`, and `serve`, and no `symbol` command. `build_parser()` builds them. The package has no public list of commands.
  - A search hit has eight fields: `path`, `start_line`, `end_line`, `snippet`, `found_by`, `kind`, `name`, and `truncated` (`src/converse_map/search.py`).
  - With no key, `conv-map index` exits 2 and writes nothing (README.md, "First index").
  - `tests/conftest.py` copies the fixture repo to a temporary folder and makes it a git repo there.
  - `.github/workflows/test.yml` runs on `ubuntu-latest`, with `actions/checkout@v4` and `astral-sh/setup-uv@v6`.
  - `pyproject.toml` names the license MIT.
  - README.md names Miela and Ablefy.
  - docs/plans/INDEX-release.md records one name check, from 2026-11-10. It found no trademark and no company named "Converse Insights". It did not read the official US and UK search sites.
- Sibling plans, read on 2026-11-10. Other agents revise them at the same time, so each borrowed name cites its plan:
  - `docs/plans/2026-11-10-001-feat-f-23-install-in-one-step-plan.md`, F-23 (install in one step): `docs/install-lines.json` and the table of its keys, the tags `v0.2.0` and `v0.3.0`, and a recorded `uv build` run. That plan builds no publish job before David confirms a target.
  - `docs/plans/2026-11-10-003-feat-f-24-public-comparison-plan.md`, F-24 (the public comparison): the two data files, the three read functions in its harness file, the constant `PRIVATE_NAMES` in that file, its folder name `benchmark/` (decided on 2026-11-10), the three fixed phrases, `docs/COMPARISON.md`, and its edit of the README section "First index".
  - `docs/plans/2026-11-10-002-feat-f-26-setup-and-usage-skills-plan.md`, F-26 (setup and usage skills): the two skill paths, the frontmatter with `name` and `description`, and its plugin lines in `docs/install-lines.json`. The two skill names are working names until David decides.
- David's site skills, read on 2026-11-10: `~/.claude/skills/dt-github-site-refresh/SKILL.md` and `~/.claude/skills/html-scope-brief/SKILL.md`.
- GitHub, checked on 2026-11-10:
  - A Pages site is public on the internet even when its repository is private, if the plan allows Pages for that repository. An account on GitHub Free needs a public repository for Pages. For a private repository, Actions usage costs money after the included amount of the plan. https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site
  - GitHub Free lists "GitHub Pages in public repositories". GitHub Pro adds GitHub Pages in private repositories. https://docs.github.com/en/get-started/learning-about-github/githubs-plans
  - A privately published site needs an organization on GitHub Enterprise Cloud. https://docs.github.com/en/enterprise-cloud@latest/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site
  - Limits: a published site of at most 1 GB, and a soft limit of 100 GB of bandwidth each month. A deploy times out after 10 minutes. Pages is not a free host for an online business. https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits
  - A project site lives at `<owner>.github.io/<repositoryname>`. https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages
  - A custom workflow uses `actions/upload-pages-artifact` and `actions/deploy-pages`. It deploys to an environment named `github-pages`, which GitHub creates when it is missing. GitHub recommends a rule so that only the default branch can deploy to that environment. https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site
  - The deploy job needs `pages: write` and `id-token: write`. https://github.com/actions/deploy-pages
  - When a job names any permission, every permission that it does not name is set to none. https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
  - A workflow that has run once can be dispatched against any branch or tag, through the API or the `gh` tool. https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
  - A subdomain needs a CNAME record that points to `<user>.github.io`. With a custom workflow, a `CNAME` file is ignored. DNS changes and the HTTPS option can each take up to 24 hours. GitHub says to add the custom domain to the Pages site before the DNS record. If not, another person can host a site on the subdomain. https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site
  - GitHub recommends that you verify a custom domain first, to prevent a takeover. A custom domain on a user site also serves each project site at `<domain>/<repository>`. A disabled Pages site with a DNS record still in place can be taken over. https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/about-custom-domains-and-github-pages
  - On GitHub Free, Pro, and Team, required reviewers for an environment exist only in public repositories. A rule for deployment branches also works in a private repository on GitHub Pro or Team. https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments
  - On GitHub Free, a person can set up environments only for public repositories. https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
  - In a personal repository, a collaborator can create a repository variable. Only the owner can create a variable for an environment. https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables
  - Latest releases, read from the GitHub API: `actions/checkout` v7.0.1, `actions/configure-pages` v6.0.0, `actions/upload-pages-artifact` v5.0.0, `actions/deploy-pages` v5.0.1, `actions/upload-artifact` v7.0.2, `actions/download-artifact` v8.0.2, `astral-sh/setup-uv` v10.3.3, `cloudflare/wrangler-action` v4.1.3.
  - The `ubuntu-24.04` runner image has Google Chrome 156, Node.js 22, and Python 3.12. The label `ubuntu-latest` moves to Ubuntu 26.04 in November 2026. The site workflow needs only uv and Python, so the image version does not matter to it. https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2404-Readme.md
  - This repo is private and has no Pages site (GitHub API, read only). David's GitHub plan: not verified.
  - Whether a job that names `github-pages` starts in a private repo before Pages is on: not verified.
- Cloudflare, checked on 2026-11-10:
  - Cloudflare recommends Workers static assets for a new static site, and it keeps Pages working. https://developers.cloudflare.com/workers/best-practices/workers-best-practices/
  - Pages on the Free plan: 500 builds each month, 20,000 files for each site, and 25 MiB for each file. https://developers.cloudflare.com/pages/platform/limits/
  - Pages preview deployments are public by default. Cloudflare Access can restrict them. https://developers.cloudflare.com/pages/configuration/preview-deployments/
  - A workflow can upload a built folder with `cloudflare/wrangler-action`, an API token, and an account id. https://developers.cloudflare.com/pages/how-to/use-direct-upload-with-continuous-integration/
  - A Worker needs a domain whose nameservers are at Cloudflare. A route can serve only some paths of a domain. Requests for static assets are free. https://developers.cloudflare.com/workers/static-assets/migration-guides/migrate-from-pages/
  - Cloudflare Access can protect the previews of a Worker, or all its traffic. https://developers.cloudflare.com/workers/configuration/cloudflare-access/
- Standards, checked on 2026-11-10:
  - WCAG 2.2: text contrast of at least 4.5:1, large text 3:1, non-text contrast 3:1, and reflow at 320 CSS pixels. https://www.w3.org/TR/WCAG22/
  - WCAG 2.2: a pointer target is at least 24 by 24 CSS pixels. A link inside a sentence is exempt. https://www.w3.org/TR/WCAG22/#target-size-minimum
  - Core Web Vitals: a good LCP is at most 2.5 seconds, and a good CLS is at most 0.1. https://web.dev/articles/vitals
- Lighthouse and axe, checked on 2026-11-10:
  - The contrast audit of Lighthouse is the axe rule `color-contrast`, which reads text. https://github.com/GoogleChrome/lighthouse/blob/main/core/audits/accessibility/color-contrast.js
  - The axe rule list has no rule for non-text contrast. So Lighthouse cannot fail a faint focus ring. https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md
- Tools on this machine, checked on 2026-11-10:
  - The `lighthouse_audit` tool of the Chrome DevTools MCP server reports accessibility, SEO, and best practices. It excludes performance. It has a navigation mode and a snapshot mode. A performance trace covers performance.
  - Whether a navigation audit keeps an emulated color scheme: not verified. The dark theme uses the snapshot mode.
  - No Refero MCP server is configured. The installed refero-design skill holds only its `SKILL.md`.
  - No `imagegen` skill is installed. The ui-brand-kit skill needs it.
  - Node v26.3.0 is installed. The impeccable skill runs its scripts with Node.
  - The impeccable skill says that a missing PRODUCT.md never blocks a scoped request. So its `critique` and `audit` commands run without that file (`~/.claude/skills/impeccable/SKILL.md`).
  - The dt-visual-evidence skill says that `gh` cannot attach an image. It also says that a private repo cannot show one from a raw address (`~/.claude/skills/dt-visual-evidence/SKILL.md`).
  - No skill named `ie-review` is installed. The installed skill is `fit-review`, in the Expectation Fit plugin.
- DNS, from a review of this plan on 2026-11-10: `converseinsights.com` uses Cloudflare nameservers, and `map.converseinsights.com` has no record. Not checked again in this revision.

---

## Planning Contract

### Key Technical Decisions

- **The stack is a Python build script with no new dependency.** The script uses only the standard library. The stack comparison below gives the reasons.
- **The template is a real page with marked data regions.** `site/index.html` opens in a browser as it is. Each fact sits in a marked region that holds a marked stand-in, and no real value. The build replaces a region only when its source exists. So design work needs no build, and a typo in a region name stops the build.
- **A data region has three states.** A region is real, an empty state, or a placeholder. The table under High-Level Technical Design defines each state and its effect on a deploy.
- **One reader for each fact.** The script holds one small function and one path constant for each source. The sources are the install file, the comparison files, the skills, the lens states, the example result, and the license. The table below names each source. A change in a source format changes one function.
- **The install line comes from `docs/install-lines.json`.** This plan calls it the install file. F-23 (install in one step) owns that file, and its plan lists the keys. The reader takes three values. The install line is `sources.<active_source>.install`, which is the uv line over HTTPS. The other two are `repo_url` and `version`. One function here holds these key names.
- **No second parser for the comparison files.** F-24 (the public comparison) gives three read functions in its harness file: `load_features`, `load_record`, and `benchmark_rows`. The site loads that file by its path and calls them. `load_record` returns `None` when no run is published, and the benchmark region is then an empty state.
- **The page prints the fixed phrases of F-24 (the public comparison) as they come.** They are "not run", "not counted", and "not reported", each with its reason. A feature cell with no source says "not verified".
- **The build shows a number only with its proof.** `benchmark_rows` gives each value with its version, its date, and its command. `load_record` rejects a record that lacks them, and the build then exits 2. This is shared decision 5 as code, and F-24 (the public comparison) owns the rule.
- **A loss looks like a win.** Rows keep the order of the feature table. A color can name a tool. No color, weight, or mark names a winner.
- **Sample data is for design work only.** A default build never reads `site/sample/`. Only `--sample-data` reads it. The sample files use made-up tool names, such as "Tool A", and the same read functions load them. Every sample region keeps the placeholder mark, so a sample number can never go live (shared decision 5).
- **Lens states come from the command parser.** The script reads the subparser choices of `build_parser()` in `converse_map.cli`. The package has no public list of commands, so a test covers this read. A lens is "available" when its command exists. The symbols lens reads "planned, not built yet" until F-18 (symbol lookup) adds `conv-map symbol`. No person edits that text.
- **The site reads the raw number of each cell.** A cell of a row from `benchmark_rows` holds its raw numbers, and it holds the same numbers as page text. The data contract of F-24 (the public comparison) fixes the field names before this work starts. Its draft name for the raw numbers is `values`. The script draws each chart from the raw numbers. It never parses the page text.
- **Charts are drawn at build time.** The script writes each chart as static markup, next to a table with the same values. The markup is inline SVG, or bars inside the table. The dataviz step picks the simpler form that reads well. The page needs no chart library and no JavaScript to show a chart. A cell with a fixed phrase is an outlined mark with that phrase, never a bar of length zero.
- **Addresses are relative.** No link and no asset address starts with `/`. The page then works at a subdomain, at a path, and under a project address.
- **One config file holds what David decides.** `site/site.toml` has two keys: `site_url` and `ships_empty`. Both stay empty until David decides. The repo URL is not in this file.
- **One list of private names, and F-24 (the public comparison) owns it.** The deny list of the private-data check is `PRIVATE_NAMES`, a constant in the harness file of that plan. The site already loads that file by its path. `scripts/check_site.py` reads the constant, and it keeps no list of its own. So the comparison page and the site check the same names.
- **Three regions can ship empty, and each has a fixed name.** The names are `benchmark`, `symbols`, and `skills`. `ships_empty` takes only these names.
- **Build and check are two scripts.** `scripts/build_site.py` writes `_site/`. `scripts/check_site.py` reads `_site/`, `site/site.toml`, and `PRIVATE_NAMES` in the harness file, and it writes nothing. Each name says what the script does (AGENTS.md hard rule 9).
- **The checks have exit codes.** The check script exits 0 when every required check passes. It exits 1 when a check fails, and 2 for bad use or bad setup. A check that did not run prints a skip line with its reason (AGENTS.md hard rule 8).
- **The deploy gate has four conditions in the workflow.** The run is a manual dispatch on `main`. The repository variable `PUBLISH_SITE` is `yes`. The typed host equals the host in `site_url`. The strict check passes.
- **The variable carries David's confirm, and the typed host stops a mistake.** An agent's pull request sets `site_url`, so that text is in the repo for anyone to type. David sets the variable when he confirms the site target. The variable is not in any file of the repo.
- **Three barriers sit outside the workflow.** Pages stays off until David turns it on. The `github-pages` environment allows only `main`, and David sets that rule before the first dispatch. David is the required reviewer of that environment. Go-live waits for a public repo, so that rule works on every GitHub plan.
- **The environment rule is the lock against a changed workflow.** A dispatch can target any branch, and the run then uses that branch's copy of the workflow. A branch copy can drop every condition. Only the environment rule stops that run.
- **These locks stop an accident, not a person with push access.** A collaborator can dispatch a workflow and can create a repository variable. `gh` on this machine acts as David. So AGENTS.md hard rule 10 binds every agent: no agent sets the variable, turns Pages on, or dispatches a deploy.
- **The output is neutral to the host.** `_site/` is a plain folder. Only the deploy job knows the host. The default deploy job targets GitHub Pages, because David asked for a GitHub site.
- **A pull request gets an artifact, never an address.** The workflow uploads `_site/` as an artifact. While the repo is private, only collaborators can read it.
- **The workflow runs on changed paths.** A pull request or a push starts it only when a site input changed. A run uses Actions minutes while the repo is private.
- **The footer names the build.** It shows the Map version and the short commit of the build. The workflow passes the commit with `--commit`, and a local build says "local build". So a public page that is behind `main` is visible.
- **One design authority.** The refero-design method leads: references first, one reference lock, one decision ledger. Other skills supply rules and reviews. None of them starts a second design.
- **Tokens live in one file.** Two groups, marked by comments, hold them: neutrals, type, and spacing, then the accent and the chart colors. Every name starts with `--map-`.
- **Themes work without JavaScript.** CSS follows the system setting. A script only adds the toggle and saves the choice. The toggle has three states: system, light, and dark.
- **Motion answers the user.** Motion runs on a user action, plus at most one load moment that the chosen direction defines. No scroll animation. Reduced motion turns all of it off.
- **Fonts are local.** The page uses a system font stack, or at most two font files. The files live in the repo under an open license.
- **Asset names carry a content hash.** The build renames each stylesheet, script, font, and image with a hash of its bytes. A new page never loads an old cached stylesheet (dt-github-site-refresh).

### Where each fact comes from

| Fact | Source | Owner |
|---|---|---|
| The install line, the repo URL, and the Map version | `docs/install-lines.json`, with the keys `active_source`, `sources.<active_source>.install`, `repo_url`, and `version`. The install line is the uv line over HTTPS. | F-23 (install in one step) |
| The feature table | `benchmark/public/features.toml`, read with `load_features` | F-24 (the public comparison) |
| The benchmark numbers | `benchmark/public/record.json`, read with `load_record` and `benchmark_rows`. No file means no published run. | F-24 (the public comparison) |
| The three read functions | `benchmark/compare.py`, the harness file, loaded by its path | F-24 (the public comparison) |
| The long comparison page | `docs/COMPARISON.md`, as a link | F-24 (the public comparison) |
| The two skills | The `name` and the `description` in the frontmatter of `plugins/conv-map/skills/conv-map-setup/SKILL.md` and of `plugins/conv-map/skills/conv-map-usage/SKILL.md` | F-26 (setup and usage skills) |
| The steps that install the skills | The README section "Use from an agent", as a link | F-26 (setup and usage skills) |
| The lens states | The subparser choices of `build_parser()` in `src/converse_map/cli.py` | This repo today. F-18 (symbol lookup) adds `symbol`. |
| The license | `pyproject.toml` | This repo today |
| The example result | `site/data/example-result.json` | This plan |
| The deny list of private names | `PRIVATE_NAMES`, a constant in `benchmark/compare.py`, the harness file | F-24 (the public comparison) |

Each borrowed name comes from its owning plan, read on 2026-11-10. Those plans are revised at the same time as this one. So check each name against its plan before the first commit. If a plan changes a path, one constant changes in the script, and this table changes with it. Shared decision 13 makes these files contracts between plans. A pull request that changes a key, a path, or a schema number also changes its reader here and the sample files. Only this table names the paths of the comparison folder. David chose the folder name `benchmark/` on 2026-11-10, and the three paths in this table already use it.

### Stack comparison

| Stack | For | Against |
|---|---|---|
| Plain HTML, CSS, and JS, with no build step | Nothing to run. Any host serves it. | The page would hold a copy of the install line and the numbers. F-25 (the project site) says "not from a copy". Charts would need hand edits or a script in the browser. |
| A Python build script, standard library only (chosen) | The repo already has Python 3.12, uv, and pytest. No new dependency (AGENTS.md "Conventions"). The facts come from the source files by construction. The tests join the default suite. | No component library. The skills that write Tailwind or React do not fit. |
| Astro or a similar tool in `site/`, with its own lockfile | Components, image tools, and a large ecosystem. The ui.sh skills fit. | A Node toolchain, a second lockfile, and a second CI setup for one page. It still needs custom code to read the repo's source files. It surprises a reader of a Python repo. |

### Hosting options

David decides the host (see Decisions for David). The facts:

| Host | Works while the repo is private | Private preview at an address | Extra parts | Address choices |
|---|---|---|---|---|
| GitHub Pages from this repo | Only on GitHub Pro or higher, and the site is public anyway. On GitHub Free the repo must be public. | No | None. No token. | `davidteren.github.io/converse-map`, or a custom subdomain |
| A separate public site repo | Yes | No | A second repo, and a deploy key or token as a secret | The second repo's Pages address, or a custom subdomain |
| Cloudflare (Workers static assets, or Pages) | Yes | Yes, with Cloudflare Access | An API token and an account id as secrets, a small config file, and Node on the runner | A subdomain, or a path such as `converseinsights.com/map` |

### High-Level Technical Design

How a fact reaches the public page:

```mermaid
flowchart TB
  Install[docs/install-lines.json of F-23] --> Build
  Compare[Feature table and record of F-24, through its read functions] --> Build
  Skills[Skill files of F-26] --> Build
  Parser[Command parser in the package] --> Build
  Example[site/data/example-result.json] --> Build
  Config[site/site.toml] --> Build
  Template[site/index.html and site/static] --> Build
  Build[scripts/build_site.py] --> Out[_site folder]
  Out --> Check[scripts/check_site.py]
  Check --> Suite[Default test suite]
  Check --> Artifact[Artifact on a pull request]
  Check --> Gate{Deploy gate}
  Gate -->|David set the site variable, dispatches, and types the host| Live[Public site]
  Gate -->|anything else| Stop[No deploy]
```

In the diagram, F-23 is install in one step, F-24 is the public comparison, and F-26 is setup and usage skills.

The page, in reading order:

| Section | What it says | Source | When the source is missing |
|---|---|---|---|
| Header | "Converse Insights", then "Map". A theme toggle. A link to the source. | The template. The repo URL in the install file. | Source link: placeholder. |
| First screen | One sentence on what Map is. The install line with a copy button. One example result: a question, then a file, a line range, and a snippet. | The template. The install file. `site/data/example-result.json`. | Install line: placeholder. Example: placeholder, until David records it. |
| How it works | The three lenses, each with its command and its state. The local index. What leaves the machine. | The command parser. The template, checked against the README in review. | Symbols: empty state, "Planned. Not built yet." Its region name is `symbols`. |
| Comparison | The feature table. A chart and a table for each measure. The facts of the run, with the token label when the record holds a token count. One line that says Map does not claim to replace Augment. A link to the long comparison page. | The two comparison files, through the three read functions | Table: placeholder. Charts: empty state, "No published run yet." Its region name is `benchmark`. A tool with no run: "not run", with its reason. |
| Skills | The setup skill and the usage skill, each with its description. A link to the install steps in the README. | The two skill files | Empty state, "Not released yet." Its region name is `skills`. |
| Family | Map is one member of the Converse Insights family. | The template | Does not apply. The family name is plain text until a family site exists. |
| Docs | Links to the README and to the docs that exist in the repo. | The repo URL in the install file, and paths in this checkout | Placeholder. |
| Footer | The license. The source link. "No trackers." The Map version and the commit of the build. | `pyproject.toml`. The install file. `--commit`. | Does not apply. |

The table "Where each fact comes from" names each file and its owning plan.

The states of a data region:

| State | Meaning | Mark in the HTML | Effect on a strict check |
|---|---|---|---|
| Real | The source exists, and the region shows its value. | None | Passes |
| Empty state | The content does not exist yet, and the page says so in plain words. Only `benchmark`, `symbols`, and `skills` can have this state. | `data-empty-state` | Fails, unless `ships_empty` in `site/site.toml` names the region |
| Placeholder | A stand-in for content that must exist before launch, or sample data for design work. | `data-placeholder` | Always fails |

The deploy gate:

```mermaid
flowchart TB
  A[A workflow run starts] --> B{Manual dispatch on main?}
  B -->|no| C[Build, check, upload the artifact, and stop]
  B -->|yes| N{Does the github-pages environment allow the run?}
  N -->|no| R[GitHub does not start the deploy job]
  N -->|yes| V{Is the site variable yes?}
  V -->|no| E[Fail before the deploy step, with one line that names the cause]
  V -->|yes| D{Typed host equals the host in site_url?}
  D -->|no| E
  D -->|yes| F{Strict check passes?}
  F -->|no| E
  F -->|yes| G{Has David enabled Pages?}
  G -->|no| H[The deploy step fails, and nothing is public]
  G -->|yes| I[Deploy]
```

A changed workflow on another branch can drop every condition in this diagram. Only the environment rule and the Pages setting still hold. That is why David sets the environment rule before the first dispatch.

### Output Structure

```text
site/
  index.html              the template: a full page with marked data regions
  site.toml               site_url, ships_empty
  README.md               how to build, preview, and check the site
  DESIGN.md               the brief, the references, the chosen direction, the ledger
  data/
    example-result.json   one search result, recorded by David on a copy of the fixture repo
  sample/                 two sample comparison files with made-up tool names, never deployed
  static/
    tokens.css            one set of tokens in two groups, light and dark
    site.css
    site.js               the theme toggle and the copy button, nothing else
    fonts/                at most two font files, and their license
    favicon.svg           the page icon, with no star in it
    og.png                the social image, 1200 by 630
scripts/
  build_site.py           builds _site/ from site/ and the source files
  check_site.py           checks a built _site/ folder
tests/
  test_site.py            the builder
  test_site_checks.py     the checks and the workflow gate
.github/workflows/
  site.yml                build, check, artifact, and the gated deploy job
_site/                    build output, ignored by git
```

### Design pipeline

Each step names its skill and its one job. The steps run in this order.

| Step | Skill | Its job here | Output |
|---|---|---|---|
| 1. Brief | refero-design, dt-github-site-refresh | Write the brief in the refero format. Take the central visual from the product itself: a question in, a file and lines out. | The brief in `site/DESIGN.md` |
| 2. References | refero-design | Research before any design. Collect at least six real sites across three visual angles, and list what each one gives. | The reference table |
| 3. Three directions | refero-design, frontend-design:frontend-design, emil-color, emil-typography, emil-unslop-design | Write one reference lock for each direction, with no averaging. Sketch tokens in OKLCH and a type scale. Reject each generic default. | Three locks and three small prototypes |
| 4. Side by side | visual-explainer (`compare`) | Show the three directions at 375 and 1280 pixels, in light and dark, with a trade-off table and a recommendation. | David's choice |
| 5. Build | refero-design, emil-marketing-pages, emil-typography, emil-color, dataviz, emil-animations | Build the chosen direction from its decision ledger. The dataviz skill sets the chart form, the palette, and the light and dark rules. | The styled page |
| 6. Critique loop | emil-unslop-design, impeccable (`critique`), interface-craft (Design Critique) | Find the AI tells, score the UX, and check hierarchy and spacing. Fix and repeat, at most three rounds. | A findings list that shrinks |
| 7. Accessibility | emil-touch-and-accessibility, impeccable (`audit`) | Check tap targets, hover against touch, focus, labels, and reduced motion. | The accessibility bars pass |
| 8. Performance | emil-marketing-pages, impeccable (`optimize`, only when a bar fails) | Preload fonts, stop layout shift, and keep the weight under the budget. | The speed bars pass |
| 9. Polish and code review | emil-ui-polish, emil-ui-review | Finish focus rings, selection, tabular numbers, and anchor offsets. Review the diff as a design engineer does. | A clean diff |
| 10. Independent review | dte-skills:dte-ux (review mode) | Give one last findings document with Lighthouse scores. | The review record in the pull request |

Skills from the candidate list that this plan does not use:

- **ui and ui-design.** They build Tailwind UI from the ui.sh guideline system. This site has no Tailwind. The refero-design skill also forbids a second design authority.
- **ui-make-responsive and ui-add-dark-mode.** Both retrofit an existing Tailwind UI, and both say they are not for new design. This page is responsive and themed from its first commit.
- **ui-ideas.** Its picker loads a script from ui.sh and expects a Tailwind class. The side-by-side step uses screenshots.
- **ui-brand-kit.** It needs the `imagegen` skill, which is not installed. One board also shows one direction, not three.
- **interface-craft, Storyboard and DialKit parts.** Both are React tools. Only its Design Critique part is used.
- **impeccable, `init`, `craft`, and `live`.** `init` writes PRODUCT.md and DESIGN.md at the repo root, next to docs/PRD.md. The design record stays in `site/DESIGN.md`.
- **dte-skills:dte-ux, build mode.** It runs the ui.sh skills. Only its review mode is used.

This plan takes six things from dt-github-site-refresh, David's own site skill:

- the palette that starts from a seed;
- the semantic tokens for both themes;
- the theme that applies before the first paint;
- the hashed asset names;
- the social image;
- the live proof after a deploy.

It takes plain wording and sentence-case headings from html-scope-brief. It does not take that skill's teal document layout, which suits a brief. Two skills outside the candidate list also help. emil-unslop-writing checks the page copy. dt-visual-evidence gives the rule for captures on a pull request in a private repo: a person drags them in.

### Quality bars

| Bar | Threshold | How it is measured | When |
|---|---|---|---|
| One screen | At 1280 by 800 pixels, the first screen holds three parts. They are the sentence, the whole install block, and the first line of the example result. At 375 by 667 pixels, the first screen holds the sentence and the whole install block. | Browser at each size, with no scroll: the bottom edge of each named part is above the bottom of the screen | Design pull request head, and live |
| Phone | No sideways scroll at 320 and at 375 CSS pixels. No element is wider than the screen, except a labelled scroll container. Body text of at least 16 pixels. Each button, and each link that stands alone, has a box of at least 44 by 44 pixels. A link inside a sentence is exempt. | Browser at each width. The document is as wide as the screen. The agent reads the box of each control and the computed size of the body text. | Design pull request head, and live |
| Keyboard | Tab reaches every link, button, and scroll container in reading order. A skip link comes first. Focus is always visible. No trap. | A manual keyboard pass, and the Lighthouse accessibility audit | Design pull request head |
| Light and dark | The page follows the system theme with JavaScript off. The toggle keeps its choice, and it can return to the system theme. No flash on load. | Browser with each color scheme emulated | Design pull request head, and live |
| Reduced motion | No animation and no transition runs. | Browser with reduced motion emulated: zero running animations | Design pull request head |
| Contrast of text | Text 4.5:1. Large text 3:1. Both themes. | Lighthouse in each color scheme. The dark theme uses the snapshot mode, after the color scheme is emulated. | Design pull request head |
| Contrast of other parts | Focus rings, control borders, the toggle icon, and chart marks 3:1 against what is behind them. Both themes. | The browser reads the computed colors of each pair, and the ratio is computed. The pull request lists each pair with its ratio. The dataviz validator covers the chart colors. | Design pull request head |
| Lighthouse | Accessibility 100. Best Practices 100. SEO at least 95. Mobile and desktop. | The `lighthouse_audit` tool | Design pull request head, and live |
| Load speed | LCP at most 2.0 seconds, and CLS at most 0.01, on Slow 4G with a 4 times CPU slowdown at 375 pixels. | A performance trace in the browser tool | Design pull request head |
| Load speed, live | A Lighthouse performance score of at least 95 on mobile. | PageSpeed Insights on the public address (not verified as a tool) | After go-live |
| Page weight | First load of at most 300 KB on disk, without the social image. HTML 60 KB, CSS 40 KB, JS 10 KB, fonts 120 KB in at most two files, images 70 KB. At most 8 requests. | `scripts/check_site.py` | Every suite run and every workflow run |
| Layout shift | Every image has a width and a height. Each font file has a preload link. | `scripts/check_site.py`, and the trace | Every run |
| Trackers | No asset address on another host. No cookie. One storage key, for the theme. | `scripts/check_site.py` for the asset addresses. The browser for the network list, the cookies, and the storage. | Every run for the addresses. Design pull request head and live for the rest. |
| JavaScript off | The text of every section, the install line, the tables, and the charts are in the HTML. Controls that need script start hidden. | `scripts/check_site.py`, and one manual pass with JavaScript off | Every run |

### Assumptions

These are this plan's bets. David did not confirm them.

- One page is enough. The long comparison stays in the docs page of F-24 (the public comparison), and the site links to it.
- The thresholds under Quality bars are this plan's choice. So are the two screen sizes of the "One screen" bar. On a phone, the example result can start below the first screen.
- The board order means this: the first pull request waits for the source files, and go-live waits for the rest. David can read it another way (see Decisions for David).
- F-23 (install in one step) keeps the key names of `docs/install-lines.json` that its plan lists. That plan says that a change of a key name is a change for the site.
- F-26 (setup and usage skills) keeps the two skill folder names. They are working names until David decides. A rename changes the two skill paths in the table and in the script.
- The plans of F-24 (the public comparison) and F-26 (setup and usage skills) keep the paths in the table "Where each fact comes from".
- The three read functions of F-24 (the public comparison) keep their names and what they return. The data contract of that plan fixes the shape of a row of `benchmark_rows` before this work starts.
- The symbols lens stays "planned" on the page until F-18 (symbol lookup) adds the `symbol` command.
- David records the example result once, on a copy of the fixture repo `tests/fixtures/sample_repo`. The page labels it as recorded on a sample repo.
- The package build does not ship `site/` or `scripts/`. The plan of F-23 (install in one step) records a `uv build` run. The wheel holds only the package. The sdist holds `README.md`, `pyproject.toml`, and `src/`.
- The default deploy job targets GitHub Pages with a custom subdomain, until David answers the hosting decision.
- David owns `converseinsights.com`, and its DNS is at Cloudflare. A review found Cloudflare nameservers. Who owns the domain: not verified.
- `PRIVATE_NAMES` in the harness file of F-24 (the public comparison) starts with "Miela" and "miela_app". David names each other name that must stay off the page, and it goes into that one list.
- A later Converse Insights family site can adopt the page without a rewrite. Relative addresses and the family name in the header keep that cheap. No doc asks for this.
- The page is in English only.
- The public copy uses no board ids. A visitor does not know them.

### Risks and Dependencies

| Risk | Mitigation |
|---|---|
| A source file of another plan has another shape. | Each fact has one reader, and the comparison files go through their own read functions. A new shape changes one function. If the source itself must change, stop and ask. |
| The page copy drifts from the README, most of all "What leaves the machine". | The copy is short and links to that README section, which is the source for the fact (shared decision 7). A pull request that changes the section changes the page copy in the same commit. The review compares the two. The claims check guards the Augment line. |
| "Cool and funky" breaks the weight or the motion bars. | The budget fails the suite. The motion decision limits motion. The critique loop measures after each round. |
| The look reads as the Converse shoe brand. | The brief lists the forbidden marks. Each critique round has a brand check. The name check fails on "Converse" alone. David sees three options. |
| An agent starts a deploy. | Four conditions in the workflow, and three barriers outside it. AGENTS.md hard rule 10. These stop an accident, not a person with push access. |
| A dispatch runs a changed workflow from a branch. | The `github-pages` environment allows only `main`. David sets that rule before the first dispatch. |
| The site is public while the repo is private. | No required reviewer exists then. The variable, the environment rule, and hard rule 10 are the guard. |
| The public page falls behind `main` after a release. | The footer shows the version and the commit. The runbook says to deploy again after each release tag. |
| Another person takes over the subdomain. | David verifies the domain first. He adds it to Pages before the DNS record. He removes the DNS record before Pages goes off. |
| A private name, a local path, or a key reaches the page. | The private-data check fails the suite and the workflow. |
| A design skill pulls toward Tailwind or React. | The pipeline names which skill does which job, and which skills are out. |
| GitHub Pages is not available for a private repo on David's plan. | The output is neutral to the host. The hosting table gives two other hosts. |
| A link to the private repo is dead on the public page. | The strict check with `--external` fails on it, so the deploy stops. |
| A vendor number for another tool reaches the page (risk R1, vendor quality claims). | The record loader rejects a number with no tool version, date, or command, and the build stops. |
| The README names private names, and the site links to the README. | The site shows none of them. F-24 (the public comparison) removes the cost line that was measured on Miela. The section "Before the repo is public" in docs/plans/INDEX-release.md owns the question of the names. |
| The site tests break when another plan lands. | No site test asserts today's state of another plan's file. The tests use stub parsers and files in a temporary folder. |

The first pull request depends on two merges. Pull request one of F-23 (install in one step) gives `docs/install-lines.json`. The part "F-24 table, harness, and page" of F-24 (the public comparison) gives the feature table and the three read functions. The first pull request needs nothing else from the other release plans. Go-live needs more, and the go-live group lists it.

### System-Wide Impact

- **AGENTS.md.** One line changes: browser work is allowed for the site, and only for the site.
- **The default suite.** It gains the site tests. It still needs no key and no network.
- **CI.** A second workflow runs on a pull request or a push to `main` that changes a site input. It uses Actions minutes while the repo is private.
- **The package.** Nothing under `src/converse_map/` changes. The build script only reads the command parser. No pull request of this plan sets a version, because none changes what a user installs (shared decision 10).
- **The repo.** `.gitignore` gains `_site/`. The README "Docs" table gains one row, and the README gets no new section.
- **The other release plans.** Three other plans also edit the README: F-23 (install in one step), F-24 (the public comparison), and F-26 (setup and usage skills). This plan touches only the "Docs" table. Shared decision 12 names the owner of each part of a shared file. A rename of a source file in those plans changes one constant and the `paths` filter here.

---

## Implementation Units

### First pull request: the build pipeline and a plain page

Waits on: two merges.

- Pull request one of F-23 (install in one step), which gives `docs/install-lines.json`.
- The part "F-24 table, harness, and page" of F-24 (the public comparison), which gives the feature table and the three read functions.

It does not wait for these:

- the published run of F-24 (the public comparison);
- pull request two of F-23 (install in one step);
- F-26 (setup and usage skills).

### The site builder and the plain page (F-25)

- **Goal.** One command writes `_site/` from `site/` and the source files. The page holds every section. A region with a source shows the real value. A region with no source keeps its mark.
- **Requirements.** What the page says. Honesty. One source for each fact.
- **Dependencies.** `docs/install-lines.json` of F-23 (install in one step). The harness file and the feature table of F-24 (the public comparison).
- **Files.** `scripts/build_site.py` (new), `site/index.html` (new), `site/site.toml` (new), `site/static/site.css` (new, plain readable styles only), `site/sample/` (new: `features.toml` and `record.json`, with made-up tool names), `tests/test_site.py` (new), `.gitignore`.
- **Approach.**
  1. Read `site/site.toml`, the template, and each source. The path of each source is one constant at the top of the script.
  2. Give each fact one reader. A reader returns a value, or it says that the source is missing.
  3. Read the install file. Take `sources.<active_source>.install`, `repo_url`, and `version`.
  4. Load the harness file by its path, as `tests/test_live_check.py` loads a script. Call `load_features`, `load_record`, and `benchmark_rows`. Write no second parser. A `source` of a feature cell is an `https://` address, or it is a path from the repo root. Make a path into a link built from `repo_url`, by the same rule as the docs links of step 9.
  5. Read the `name` and the `description` from the frontmatter of each skill file.
  6. Take the lens states from the subparser choices of `build_parser()`, and the license name from `pyproject.toml`.
  7. Replace a region only when its reader has a value. Escape every inserted value.
  8. Draw each chart as static markup, next to a table with the same values. Take each chart value from the raw numbers of its cell, never from the page text. Print the facts of the run under the charts. When the record holds a token count, print the token label there. The record holds the count endpoint and the model under `token_basis`.
  9. Build the docs links from the repo URL and from a list of doc paths. A listed path that does not exist stops the build.
  10. Copy the static files under hashed names, and write those names into the page.
  11. Build the whole page in memory, then write `_site/`. A failed build leaves no partial page.
  12. Print one line for each region: its name and its state. A missing source also prints its path.
  13. With `--sample-data`, read the two comparison files from `site/sample/`. Add a visible "Sample data" banner, and keep the placeholder mark on every sample region. A default build never reads `site/sample/`.
  14. With `--commit`, write the short commit into the footer. With no `--commit`, the footer says "local build".
- **Exit codes.** 0 when the page is built. 2 for bad use or bad setup:
  - no template;
  - a region with no reader, or a reader with no region;
  - a source that cannot be parsed, or that its read function rejects;
  - an install file with no `install` line for its active source;
  - a listed doc path that does not exist.
- **Patterns to follow.** `scripts/openrouter_live_check.py` for a script that imports the package and returns an exit code. `tests/test_live_check.py` for a test that loads a script by path.
- **Test scenarios** (all in `tests/test_site.py`). Each test builds from a temporary folder. That folder holds a copy of the install file and small comparison files in the shapes that the read functions accept.
  - Happy path. The built page holds the exact install line of the active source.
  - Happy path. A change to that line in the copy changes the built page, and no other output changes.
  - Happy path. With a second source in the copy and `active_source` set to it, the page holds the line of that source.
  - Happy path. The page holds each cell of the feature table. A cell that has a source shows that source and its check date. The page holds each number of the record with its tool version, date, and command.
  - Happy path. A feature cell whose `source` is a repo path links to an address that starts with `repo_url`. A cell whose `source` is an `https://` address keeps that address.
  - Happy path. With a token count in the record, the page holds the token label: the count endpoint, the model, and the word "estimate". With no token count, the page holds no token label.
  - Happy path. Two builds of the same inputs give the same bytes.
  - Same sources. With the real files of this checkout, the install line in `_site/index.html` equals the line in `docs/install-lines.json`. Each feature cell equals what `load_features` returns for the committed table. When the committed record exists, each number equals what `benchmark_rows` returns for it.
  - Same sources. The template `site/index.html` holds no install line and no number. Each data region holds only its marked stand-in text.
  - Integration. With the real sources of this checkout, the build exits 0. One state line prints for each region, and each region has one of its allowed states.
  - Edge. A missing source leaves its region with its mark, and the state line names the region and the path. The page holds no sample value.
  - Edge. With no record file, the `benchmark` region is the empty state "No published run yet."
  - Edge. With no skill files, the `skills` region is an empty state.
  - Edge. A row with the phrase "not run" shows those words and the reason. Its chart mark is an outline with no number. The same holds for "not counted" and "not reported".
  - Edge. Two tools swap their numbers. The markup of each row keeps its form, and only the numbers move.
  - Edge. A cell whose page text differs from its raw numbers gives a chart mark from the raw numbers.
  - Edge. A value that holds `<`, `&`, and a quote arrives escaped in the page.
  - Edge. With a stub parser that has `search` and `exact`, those two lenses are "available", and the symbols lens is "planned". With a stub parser that also has `symbol`, all three are "available". With the real parser, each lens has one of the two states.
  - Edge. No `href` and no `src` in the built page starts with `/`. Every asset address names a file in `_site/`.
  - Edge. A one-byte change in a stylesheet changes its file name and the address in the page.
  - Edge. With `--sample-data`, the page holds the banner, and every sample region holds the placeholder mark.
  - Edge. No tool name and no slug in `site/sample/` is in the committed feature table.
  - Edge. With `--commit abc1234`, the footer holds `abc1234`. With no `--commit`, it says "local build".
  - Error path. A record with no tool version, no date, or no command exits 2. The message names the file and the field.
  - Error path. An install file with no `install` line for its active source exits 2. The message names the file and the missing key.
  - Error path. A region in the template with no reader exits 2 and names the region. A reader with no region does the same.
  - Error path. A source that cannot be parsed exits 2 and names the file. `_site/` holds no new page.
  - Error path. A listed doc path that does not exist exits 2, and the message names the path.
- **Verification.** The suite passes with no key and no network. A person can build the page, serve `_site/` on localhost, and read every section.

### The example result, recorded by David (F-25)

- **Goal.** The first screen shows one real answer of Map, and a person started the index behind it.
- **Requirements.** One screen. Honesty. Shared decision 4: a first index starts only when the person asks for it.
- **Dependencies.** The site builder and the plain page. David's answer under Decisions for David.
- **Files.** `site/data/example-result.json` (new), `tests/test_site.py`.
- **Approach.**
  1. An agent copies `tests/fixtures/sample_repo` to a folder outside this repo, and it runs `git init` there. It adds none of the secret-shaped test files.
  2. The agent proposes one question in plain words. Then it stops and asks David.
  3. David runs `conv-map index` in that folder, with his key in his own shell. This is a first index, so it starts only on David's word. It sends the fixture code to OpenRouter, and it costs money. David runs the command himself here, so the key stays in his own shell.
  4. David runs `conv-map search "<question>" --json --limit 1` in that folder, and he gives the output to the agent.
  5. The agent writes the file: the question, the command, the Map version, the date, and the hit as it came. It writes no local path.
  6. The page labels the result as recorded on a sample repo, with the version and the date.
  7. Until the file exists, the example region is a placeholder. The first pull request can merge with that placeholder.
- **Test scenarios** (in `tests/test_site.py`):
  - Happy path. The keys of the hit in the example equal the keys of a hit from the stubbed index of the fixture repo. The test builds that index with the `sample_repo` and `fake_openrouter` fixtures. So a change in the real hit shape fails the test.
  - Happy path. The `path` of the hit names a file in `tests/fixtures/sample_repo`, and its line range is inside that file.
  - Edge. The file holds no absolute path and no text that looks like a key.
  - Edge. With no example file, the region is a placeholder, and the state line says so.
- **Verification.** David ran the index and the search. The file names the Map version and the date. No agent ran `conv-map index`.

### The site checks (F-25)

- **Goal.** One command reads a built `_site/` folder and says, check by check, whether the page may go live.
- **Requirements.** Honesty. Reach. Speed and privacy. Brand. A placeholder blocks a deploy. An empty state blocks a deploy until David names it.
- **Dependencies.** The site builder and the plain page. The harness file of F-24 (the public comparison), for `PRIVATE_NAMES`.
- **Files.** `scripts/check_site.py` (new), `tests/test_site_checks.py` (new).
- **Approach.** Each check prints one line: pass, fail, or skip with a reason. The script reads `_site/` and `site/site.toml`. It also loads the harness file of F-24 (the public comparison) by its path, and it reads the constant `PRIVATE_NAMES`. The checks are:
  - **Placeholders.** Listed in a normal run. A failure with `--strict`.
  - **Empty states.** With `--strict`, a failure unless `ships_empty` names the region.
  - **Config.** With `--strict`, `site_url` must be set. In every run, `ships_empty` holds only the three region names.
  - **Internal links.** Every local link and every fragment resolves.
  - **External links.** With `--external`, every link to another host must answer. Without it, the line says "not checked". An absolute address on the host of `site_url` is not an external link. It must name a file in `_site/`. So the first deploy does not wait for a site that is not live yet.
  - **Weight.** The budget under Quality bars.
  - **Other hosts.** No script, stylesheet, font, image, or frame comes from another host.
  - **JavaScript off.** Each section and its text are in the HTML. Every button has the `hidden` attribute, because every button on this page needs script.
  - **Claims.** The template holds one approved comparison line, which says that Map does not claim to replace Augment. Any other sentence that holds both "replace" and "Augment" fails.
  - **Name.** The word "Converse" is always followed by "Insights". The match is case-sensitive. It reads the visible text outside `code` and `pre` elements. It also reads the page title, the description, and the social tag values. So the package name `converse-map` in an install line passes.
  - **Private data.** No file in `_site/` holds a word from `PRIVATE_NAMES`, in any letter case. The script keeps no list of its own. No file holds a home folder path. No file holds `sk-or-` or `OPENROUTER_API_KEY=`.
  - **Layout shift.** Every image has a width and a height. Every font file has a preload link.
  - **Social tags.** With `--strict`, the social tags are present, and the address of the social image is absolute. A normal run says "not checked", because the tags and the image come with the design.
  - **Host confirm.** With `--confirm-host`, the typed host must equal the host in `site_url`.
- **Exit codes.** 0 when every required check passes. 1 when a check fails. 2 for bad use or bad setup, such as no `_site/` folder, or a harness file with no `PRIVATE_NAMES`.
- **Test scenarios** (all in `tests/test_site_checks.py`, each with a small page in a temporary folder). Each check has one page that fails it and one that passes.
  - A page with one placeholder: a normal run exits 0 and lists the region, and a strict run exits 1 and names it.
  - A page with the `benchmark` empty state: a strict run exits 1 with `ships_empty` empty, and it passes with `ships_empty = ["benchmark"]`. The same holds for `symbols` and for `skills`.
  - A `ships_empty` entry that is not a region name exits 2, and the message names the entry.
  - A strict run with an empty `site_url` exits 1.
  - A link to a fragment that does not exist exits 1 and names the link.
  - A script from another host exits 1 and names the host.
  - A page over the weight budget exits 1 and prints the sizes.
  - An image with no width exits 1. A font file with no preload link exits 1.
  - A section whose text exists only after script runs exits 1. A copy button with no `hidden` attribute exits 1.
  - The sentence "Map replaces Augment" exits 1. The comparison line of the template passes.
  - "Converse Map" in body text exits 1. "Converse Insights Map" passes. A page title of "Converse Map" exits 1.
  - An install line that holds `converse-map` inside a code block passes.
  - The test gives the check a small harness file whose `PRIVATE_NAMES` holds "Miela" and "miela_app". A page that holds "Miela" exits 1 and names the word. So does an asset file that holds "miela_app". A clean page passes.
  - A name that the test adds to that constant fails a page that holds it. This proves that the check keeps no list of its own.
  - No harness file exits 2. A harness file with no `PRIVATE_NAMES` exits 2. The check never passes with no list.
  - A page that holds a home folder path exits 1. A page that holds `sk-or-` text exits 1, and the message does not repeat that text.
  - With `--strict`, a page with no social tags exits 1. A social image with a relative address exits 1. A page with the tags and an absolute address passes.
  - In a normal run, the social tag line says "not checked", and the exit code does not change.
  - `--confirm-host` with another host exits 1, and the message names both hosts. The right host passes.
  - Without `--external`, the line says "not checked", and the exit code does not change.
  - With `--external` and a stubbed HTTP call that answers 404, the run exits 1 and names the link.
  - An absolute address under `site_url` that names a file in `_site/` passes with no HTTP call. One that names no file exits 1.
  - No `_site/` folder exits 2.
  - Integration. A page built with `--sample-data` fails a strict run.
  - Integration. The page built from this checkout passes a normal run. A strict run on it names every placeholder and every empty state that the build reported, and no other region.
- **Verification.** Every check has a test that can fail. The suite passes with no key and no network.

### The site workflow with a gated deploy job (F-25)

- **Goal.** Each pull request gets a built site as an artifact. A deploy can start only by David's hand.
- **Requirements.** One workflow. All work finishes while the repo is private. The deploy waits for David.
- **Dependencies.** The site checks.
- **Files.** `.github/workflows/site.yml` (new), `tests/test_site_checks.py`.
- **Approach.**
  1. Two triggers are a pull request and a push to `main`, each with a `paths` filter. The third is a manual dispatch with one required input, `confirm_host`.
  2. The `paths` filter names `site/`, the two scripts, the two site test files, and the workflow file. It also names each source file in the table "Where each fact comes from".
  3. Top-level permissions: `contents: read`. Both jobs run on `ubuntu-latest`, as the test workflow does.
  4. The build job checks out the code and sets up uv. Step 11 gives the action versions. It builds the site with `--commit` and runs the normal check. It writes the check lines and the Map version to the job summary. It uploads `_site/` as the artifact `site-preview`, kept for 14 days.
  5. The deploy job needs the build job. It runs only for a manual dispatch on `main`, and it names the `github-pages` environment.
  6. The deploy job lists three permissions: `contents: read`, `pages: write`, and `id-token: write`. A job that names any permission loses the others, and the checkout of a private repo needs `contents: read`.
  7. The deploy job checks out the code. It downloads the artifact of the build job in the same run, so the deployed bytes are the checked bytes.
  8. Its confirm step comes next. The step fails unless the repository variable `PUBLISH_SITE` is `yes`. Then it runs the check with `--strict`, `--external`, and `--confirm-host`. Each failure prints one line that names its cause.
  9. The typed host reaches that step through an environment variable. No `run` line holds the input expression, so a typed value cannot become shell text.
  10. Then the job uploads the Pages artifact and deploys.
  11. Use the current major versions of the GitHub actions that Sources lists: `actions/checkout`, the Pages actions, `actions/upload-artifact`, and `actions/download-artifact`. Pin each action that is not from GitHub, such as `astral-sh/setup-uv`, to a full commit (shared decision 11). The workflows of F-23 (install in one step) do the same. The deploy job holds `id-token: write`, so no step in this file runs such an action at a moving tag.
  12. The file never uses `pull_request_target`, and it needs no secret.
- **Execution note.** This unit is mostly configuration. The proof is a real pull request run that shows the artifact and the summary. The deploy job first runs at go-live, so its text checks matter.
- **Test scenarios** (in `tests/test_site_checks.py`, as text checks on the workflow file):
  - Exactly one job holds `pages: write`. The condition of that job names a manual dispatch and `refs/heads/main`.
  - That job also lists `contents: read`, and it names the `github-pages` environment.
  - In that job, the test of `PUBLISH_SITE` and the strict check with `--confirm-host` come before the deploy step.
  - No `run` line holds the `confirm_host` input expression.
  - The file does not hold `pull_request_target`.
  - The check function, given a workflow text with the variable test removed, reports that job. This proves that the test can fail.
- **Verification.** A pull request run uploads `site-preview`. A reviewer downloads it, serves the folder on localhost, and sees the page. That run shows the deploy job as skipped. No run on a push or a pull request reaches the deploy job.

### The AGENTS.md exception and the docs pointers (F-25)

- **Goal.** The repo rules allow browser work for the site, and a reader can find how to build it.
- **Requirements.** Proof.
- **Dependencies.** None. It lands in the same pull request as the workflow.
- **Files.** `AGENTS.md`, `README.md`, `site/README.md` (new), `STATUS.md`, `docs/plans/INDEX-release.md`.
- **Approach.** In AGENTS.md, under "Tools", replace one line.
  - Old: "This repo has no UI in Phase 1 or Phase 2. Do not start a browser test until a screen exists."
  - New: "This repo has no UI in Phase 1 or Phase 2, except the project site in `site/` (F-25). Browser work is for that site only: its built page on localhost, its design prototypes, its social card, and captures of reference sites."
  - The new line covers the design units. They open prototypes, a social card, and reference sites in a browser.
  - Write `site/README.md` with the build, preview, and check commands, and with the three region states.
  - Add one row for it to the README "Docs" table. Add no README section, because docs/plans/INDEX-phase-1.md fixes the section list.
  - Update the three lines of STATUS.md.
  - Tick the line "F-25 pull request one: the build pipeline and a plain page" in docs/plans/INDEX-release.md.
- **Test expectation.** None. This unit changes docs only.
- **Verification.** The new AGENTS.md line is in the same pull request as the workflow.

### Second pull request: the design

Waits on: the first pull request, merged. Its workflow gives the preview artifact, and its AGENTS.md line allows the browser work. This group is a separate pull request because David reviews each one. A script review and a visual review do not fit one sitting.

### References and three directions for David (F-25)

- **Goal.** David sees three different directions side by side and picks one.
- **Requirements.** Distinctive. Not the shoe brand.
- **Dependencies.** The first pull request.
- **Files.** `site/DESIGN.md` (new). The prototypes and the comparison page stay in a scratch folder outside the repo.
- **Approach.**
  1. Write the brief in `site/DESIGN.md`. It covers the subject, the reader, the goal, the tone, the main objection, the hook, and the limits. The tone is David's words, plus honest and fast. The hook is the product's own output.
  2. List what the design must never use: a star mark, a round badge, a wordmark like the shoe brand, and the word "Converse" alone. List the generic looks that frontend-design and emil-unslop-design name.
  3. Collect at least six references across three visual angles. Use the Refero MCP server if David connects it. If not, use sites that David names and sites from web research, each captured at 1280 and 375 pixels. Record the address, the date, and what each reference gives.
  4. Write one reference lock for each of three directions. The directions differ in at least two of these: theme stance, type, layout idea, and color strategy. One direction takes its hue from a seed, as dt-github-site-refresh describes.
  5. For each direction, sketch four to six named colors in OKLCH. Name the typefaces and their roles. State the layout idea in one sentence. Test each sketch against the generic looks, and change what fails.
  6. Build each direction as a small prototype, in both themes. It holds the first screen with the real install line, one chart, and the feature table. The chart and the table use sample data with made-up tool names.
  7. Capture each prototype at 375 and 1280 pixels, in light and dark. The 375 capture shows the install line and the feature table, which are the widest parts.
  8. Make the comparison page with the `compare` command of visual-explainer. It shows the captures side by side, a trade-off table, and a recommendation. The table rates how distinct each direction is, how well it reads, its weight in KB, its brand risk, and its effort.
  9. Record David's choice in `site/DESIGN.md`, with the chosen lock and the decision ledger. Delete the prototypes of the other directions.
- **Test expectation.** None. The output is a decision and a design record.
- **Verification.** `site/DESIGN.md` holds the brief, the references with addresses and dates, the chosen lock, and the ledger. No prototype file is in the diff. The next unit does not start before David picks.

### The chosen design, built (F-25)

- **Goal.** The page has the chosen look in both themes, at every width, inside the weight budget.
- **Requirements.** One screen. Reach. Speed and privacy. Brand.
- **Dependencies.** References and three directions for David.
- **Files.** `site/index.html`, `site/static/tokens.css` (new), `site/static/site.css`, `site/static/site.js` (new), `site/static/fonts/` (new), `site/static/favicon.svg` (new), `site/static/og.png` (new), `scripts/build_site.py`, `tests/test_site.py`, `tests/test_site_checks.py`, `site/DESIGN.md`.
- **Approach.**
  1. Write the tokens first, in one file with two groups. Every name starts with `--map-`. Each semantic role has a light value and a dark value: canvas, surface, text, muted text, border, accent, focus, and status.
  2. Make the themes follow the system setting in CSS. The toggle is a button that starts hidden. It has a text name, and it exposes its state. It has three states: system, light, and dark. The script shows it, saves the choice under one storage key, and applies a saved theme before the first paint. A blocked storage does not break the page.
  3. Lay out the page for 320 pixels first, then 768, then 1280. Keep the "One screen" bar at both of its sizes.
  4. Put the install line in a code block. The line wraps inside its block and never scrolls. Its copy button starts hidden.
  5. Put one live region in the HTML, empty, before any click. The copy confirmation and the clipboard failure text appear there. If the clipboard fails, the script selects the text and says so.
  6. Put each table and the snippet in a scroll container. Each container has `tabindex="0"`, a label, and a visible focus ring. The first column of a table stays in view.
  7. Build the example result as HTML text, not as an image.
  8. Style the charts by the dataviz skill: its form rule, its palette check in both themes, and direct labels. A color can name a tool, and it never names a winner.
  9. Keep motion inside the motion decision. Turn it all off under reduced motion.
  10. Preload each font file. Use a fallback font with matched metrics, or a system stack.
  11. Write the head: the title, the description, the canonical address when `site_url` is set, and the social tags.
  12. Make the social image from a local HTML card with a browser capture, at 1200 by 630.
  13. Show "Converse Insights" then "Map" in the header, as plain text. Name no other family member.
- **Test scenarios.**
  - In `tests/test_site_checks.py`: the built page with the real assets passes the weight check, the other-hosts check, and the JavaScript-off check.
  - In `tests/test_site_checks.py`: with `site_url` set in a temporary config, the built page passes the strict social tag check.
  - In `tests/test_site.py`: every font file that the stylesheet names is in `_site/` under its hashed name.
  - In `tests/test_site.py`: the stylesheet sets the dark theme with no script, and it holds a reduced-motion rule.
  - In `tests/test_site.py`: each scroll container in the built page has `tabindex="0"` and a label. The page holds one live region, and it is empty.
  - In `tests/test_site.py`: the social image is 1200 by 630 pixels, read from the file header.
- **Verification.** A local preview shows the page in both themes at 375, 768, and 1280 pixels. The suite passes.

### The critique loop and the measured bars (F-25)

- **Goal.** Every row under Quality bars passes, and the numbers are in the pull request.
- **Requirements.** Reach. Speed and privacy. Brand.
- **Dependencies.** The chosen design, built.
- **Files.** The files that a finding changes. In the last commit, also `STATUS.md` and `docs/plans/INDEX-release.md`.
- **Approach.**
  1. Build the page, serve `_site/` on localhost, and capture it at 375, 768, and 1280 pixels in light and dark.
  2. Run one critique round: emil-unslop-design, then the `critique` command of impeccable, then the Design Critique of interface-craft. Add one brand check against the list in the brief.
  3. Fix every finding above polish level. Capture again.
  4. Stop after a round with no finding above polish level, or after three rounds. List what remains in the pull request.
  5. Run the accessibility pass and the `audit` command of impeccable.
  6. Measure each browser row under Quality bars. Run Lighthouse for mobile and desktop in each color scheme. Run the performance trace at 375 pixels.
  7. Do the manual keyboard pass. Read the computed colors of each pair that is not text, and compute each ratio.
  8. Run emil-ui-polish, then emil-ui-review on the diff.
  9. Run dte-skills:dte-ux in review mode for the last findings document.
  10. Put each measured value in the pull request as text. Write one stand-in line for each of the six captures, and send the six files to David.
  11. David drags the captures into the pull request. `gh` cannot attach an image, and a private repo cannot show one from a raw address.
  12. Tick the line "F-25 pull request two: the design" in docs/plans/INDEX-release.md, and update STATUS.md. The STATUS.md line says that go-live still waits for David.
- **Test expectation.** None new. This unit changes only what a finding requires, and the suite already holds the page checks.
- **Verification.** The pull request shows each bar with its measured value. A bar that fails is fixed or named with its reason.

### Go-live: only David starts it

Waits on:

- David's typed confirm for the site target, and his answers under Decisions for David.
- A public repo. The section "Before the repo is public" in docs/plans/INDEX-release.md owns that step, and it lists what must be true first.
- An install line that works for a visitor: the tag exists, and the source in the line is public. F-23 (install in one step) owns the line. Step 3 of the runbook below is the proof, because the install job of F-23 runs with the token of the job.
- The example result, recorded by David.
- For each of the regions `benchmark`, `symbols`, and `skills`: real content, or its name in `ships_empty`.

### The go-live runbook (F-25)

- **Goal.** The site is public at the address David chose, and the public page equals the checked build.
- **Requirements.** The deploy waits for David. A placeholder blocks a deploy. An empty state blocks a deploy until David names it.
- **Dependencies.** Both pull requests, merged.
- **Files.** `site/site.toml`, `STATUS.md`, `docs/plans/INDEX-release.md`.
- **Approach.** The steps assume GitHub Pages with a custom subdomain. Another host changes the Pages steps, the DNS steps, and the body of the deploy job. Do the steps in this order.
  1. An agent opens a small pull request that sets `site_url` and `ships_empty` to David's answers. A strict check passes on that head.
  2. An agent builds that head and captures the comparison section in both themes. David reads the built page, because real numbers can appear here for the first time.
  3. David or an agent runs the install line on a clean machine with no GitHub login. This run is the proof that the line works for a visitor, and this plan owns it. The install job of F-23 (install in one step) runs with the token of the job, so it cannot give this proof. The site does not go live before this run passes.
  4. David verifies `converseinsights.com` in his GitHub Pages settings, before he adds the domain to the repo.
  5. David sets the Pages source to "GitHub Actions" in the repo settings.
  6. David creates the `github-pages` environment if it is missing. He limits its deployment branches to `main`, and he adds himself as its required reviewer. The repo is public at this step, because go-live waits for a public repo. So both rules work on every GitHub plan. If David chose the site before the repo, no reviewer rule exists yet, and the branch rule needs GitHub Pro. The row "The site is public while the repo is private" under Risks says what guards the deploy then.
  7. David enters the custom domain in the repo's Pages settings. Only then, he adds the CNAME record for the subdomain at Cloudflare, which points to `davidteren.github.io`. GitHub asks for this order, to prevent a takeover of the subdomain. The right proxy mode at Cloudflare for this record: not verified.
  8. David sets the repository variable `PUBLISH_SITE` to `yes`. This is his confirm for the site target.
  9. David dispatches the workflow once with a wrong host. The run must fail at the confirm step, and the log line must name both hosts. Any other failed step is a workflow bug. Fix that bug before the second dispatch.
  10. David dispatches with the right host. When GitHub offers it, he turns on "Enforce HTTPS".
  11. An agent proves the result, as dt-github-site-refresh describes. It reads the deploy run for that commit. It fetches the public page and assets, and it compares their bytes with the artifact. It opens the page at 375 and 1280 pixels in both themes. It fetches the social image and the tags. It records the live speed score.
  12. Update STATUS.md. Tick the line "F-25 go-live" in docs/plans/INDEX-release.md.
- **After go-live.**
  - Each later deploy is the same manual dispatch by David. No push deploys by itself.
  - Deploy again after each release tag, because the install line names the tag. F-23 (install in one step) and F-26 (setup and usage skills) both set versions (shared decision 10).
  - Deploy again when `active_source` changes in the install file, for example when the package goes to PyPI.
  - When F-18 (symbol lookup) merges, the symbols lens reads "available" with no edit. David then removes `symbols` from `ships_empty`, and he deploys again. The section "When F-18 (symbol lookup) merges" in docs/plans/INDEX-release.md lists this.
  - The footer shows the version and the commit of the build. So a public page that is behind `main` is visible.
- **To take the site down.** Remove the DNS record first. Then turn Pages off. Then set `PUBLISH_SITE` to `no`. A disabled site with a DNS record still in place can be taken over.
- **Test expectation.** None. The gate has its tests in the first pull request, and the wrong-host dispatch proves it on the real workflow.
- **Verification.** The public bytes equal the artifact of the deployed commit. The record says what is built, pushed, deployed, and seen in a browser.

---

## Verification Contract

| Gate | How | When |
|---|---|---|
| Suite with no key and no network | `uv run pytest` | After each unit, and on each pull request head |
| Build | `uv run python scripts/build_site.py` | Before any browser check |
| Same sources | The two "Same sources" tests in `tests/test_site.py`. The page equals the install file and the comparison files. The template holds no copy. | Every suite run |
| Check | `uv run python scripts/check_site.py`, with `--strict` only for go-live | After each build, and in the workflow |
| Local preview | `python3 -m http.server --directory _site 8000` | Before any browser check |
| Browser checks | The Chrome DevTools MCP tools on the localhost page: Lighthouse, a performance trace, and captures at 375, 768, and 1280 pixels in both themes. Also by hand: the keyboard pass, and the contrast of the parts that are not text. | On the design pull request head |
| Workflow | `.github/workflows/site.yml` uploads `site-preview` | On a pull request or a push to `main` that changes a site input |
| Deploy gate | The workflow text checks in `tests/test_site_checks.py`. A pull request run that shows the deploy job as skipped. The wrong-host dispatch in the go-live runbook. | Every suite run, the first pull request, and go-live |
| Review gate | The review gate in AGENTS.md, as it reads on the day of the pull request. It is `/ce-code-review`, then `/fit-review`, then `/cubic-loop` in local mode. AGENTS.md has named `/fit-review` since 2026-11-10. | On each pull request head commit |
| Live proof | The proof step of the go-live runbook | After each deploy by David |

Each acceptance sentence of F-25 (the project site) in docs/PRD.md has a unit and a check. The last row is its story.

| Acceptance sentence | Unit | Check |
|---|---|---|
| "The site builds from files in this repo and deploys with one workflow." | "The site builder and the plain page". "The site workflow with a gated deploy job". | The build tests in the suite. A pull request run that uploads `site-preview`. The deploy job is in the same workflow file, and the Deploy gate row covers it. |
| "It takes the install line (F-23) and the numbers (F-24) from the same source files as the README, not from a copy." | "The site builder and the plain page". | The Same sources row. The tests of F-23 (install in one step) and F-24 (the public comparison) prove the README side. |
| "It works on a phone, with a keyboard, and in light and dark mode." | "The chosen design, built". "The critique loop and the measured bars". | The rows "Phone", "Keyboard", and "Light and dark" under Quality bars, measured on the design pull request head. |
| "It goes live only when David says the content can be public." | "The site workflow with a gated deploy job". "The go-live runbook". | The Deploy gate row. The strict check, which fails on a placeholder and on an empty state that David did not name. |
| "I understand it in one screen and can install it from the page." | "The site builder and the plain page". "The example result, recorded by David". "The chosen design, built". | The row "One screen" under Quality bars. The install line tests. |

---

## Definition of Done

F-25 (the project site) is done when the site builds from this repo and the deploy gate holds. A live site is not part of done. It needs David's word.

- `scripts/build_site.py` writes `_site/` with every section, and it prints the state of each region.
- The page takes the install line, the feature table, the numbers, the skills, and the lens states from their sources. The template holds no copy of them, and a test proves it.
- A missing source gives a marked region. A tool that was not run says "not run". A number with no proof stops the build.
- A default build never reads `site/sample/`.
- `scripts/check_site.py` has a failing test and a passing test for each check.
- The workflow uploads the preview artifact on a pull request. Its deploy job runs only on a manual dispatch on `main`. Its deploy step comes after the variable test, the host confirm, and the strict check.
- AGENTS.md names the site as the one place for browser work.
- David chose one of three directions, and `site/DESIGN.md` records the choice, the references, and the ledger.
- Each row under Quality bars that names the design pull request head passes on that head. The pull request shows the measured values. The rows that name the live site belong to the go-live runbook.
- The page uses no star mark and never the word "Converse" alone.
- The example result is recorded by David, or its region is still a placeholder that blocks a deploy.
- No file under `src/converse_map/` changed. No dependency was added.
- No test uses a real key or the network. No agent ran `conv-map index`. The diff holds no prototype, no debug code, and no abandoned attempt.
- Nothing is public. No agent set `PUBLISH_SITE`, turned Pages on, or dispatched a deploy.
- The review gate passed on each pull request head. STATUS.md and docs/plans/INDEX-release.md are up to date. If the result differs from F-25 (the project site) in docs/PRD.md or from EP-09 (release and adoption) in docs/EPICS.md, those docs change in the same commit.

---

## Open Questions

- **Cross-plan: do the merged files keep the planned names?** The other three plans are revised at the same time as this one. Before the first commit, compare the table "Where each fact comes from" with the merged files. If a merged file differs from its plan, follow the file.
- **Cross-plan: the install line for the plugin.** F-26 (setup and usage skills) adds its plugin lines to `docs/install-lines.json`. This plan links to the README steps and shows no second line. If David wants the plugin line on the page, the reader takes one more key from that file.
- **Cross-plan: the README names Miela and Ablefy.** F-24 (the public comparison) removes the cost line that was measured on Miela. The names stay, and the site links to the README. The section "Before the repo is public" in docs/plans/INDEX-release.md owns this question, and David decides there.
- **Deferred to implementation: which typefaces?** The chosen direction decides. The limit is two local files under an open license, inside the font budget.
- **Deferred to go-live: does the deploy job start before Pages is on?** It names the `github-pages` environment, and this repo has no such environment yet. The wrong-host dispatch in the runbook answers it.
- **Deferred to go-live: the proxy mode of the Cloudflare DNS record.** GitHub must be able to issue the certificate. Check the certificate state in the Pages settings before "Enforce HTTPS". A proxied record can also add a cookie. The "Trackers" bar checks for cookies on the live page.

---

## Decisions for David

Each decision has a recommendation and one reason. They are in the order in which the work needs them.

Before the first pull request:

- **When may the first pull request start?** Recommended: when `docs/install-lines.json` and the first part of F-24 (the public comparison) are in `main`. The page then reads real files from its first commit, and the board order holds. An earlier start needs a stand-in reader and an edit to docs/ROADMAP.md.
- **May the site workflow use Actions minutes while the repo is private?** Recommended: yes, on changed paths only. It is one small Linux job. The plan of F-23 (install in one step) asks the same question for its workflows and gives the price.
- **Is the deploy job built in the first pull request, or at go-live?** Recommended: in the first pull request, with its gate. The acceptance of F-25 (the project site) asks for one workflow that deploys, and the text checks cover the gate. The plan of F-23 (install in one step) recommends the other way for its publish jobs. Its reason is that no run tests such a job before the day of use. If you choose that way here, the deploy job moves to the go-live pull request.
- **Will you record the example result with your key?** Recommended: yes. It is one first index of the small fixture repo, and the first screen then shows a real answer. If no, the example is an exact search result, which needs no key and shows less.
- **May the page show a quoted fact and a token count?** Recommended: yes to both. A quoted fact, such as a list price, then shows its source and its check date. A token count then shows the token label of F-24 (the public comparison). That plan asks the same two questions, and one answer covers both plans. Until you answer, the page shows no list price and no token count (shared decision 5).
- **Does the first screen show a second line, the setup command?** Recommended: yes. The install line alone gives a visitor the command and no agent connection. The exit of the release track in docs/ROADMAP.md counts one install command and one setup command. The line is `lines.setup` in `docs/install-lines.json`. So the reader takes one more key, and the page keeps no copy. The cost is a fuller first screen, and the line names one client, Claude Code. If no, nothing changes in this plan. A visitor then finds the setup command in the README Quickstart of F-23 (install in one step). This plan does not build the second line until you answer.

Before the design:

- **Which design direction?** No recommendation yet. It comes with the side-by-side page. You pick one of three.
- **Should the Refero MCP server be connected for reference research?** Recommended: not now. It needs an account and a token, and the method works with live sites and your own picks.

Before go-live:

- **Which host serves the site?** Recommended: GitHub Pages from this repo. You asked for a GitHub site, and it needs no token and no second repo. The other two hosts are in the Hosting options table.
- **Which address?** Recommended: `map.converseinsights.com`. A subdomain works on every host, hides the account name, and leaves the main domain free for a family site. A path such as `converseinsights.com/map` needs Cloudflare or a repo rename.
- **Is your GitHub account on Pro?** Confirm it once, before pull request one opens, as the row in docs/plans/INDEX-release.md says. GitHub Pages serves a private repo only on Pro or higher, and the site is public even then. The branch rule of the environment also needs Pro while the repo is private.
- **In which order do the four targets go public?** Recommended: the repo first, then the site. The site needs only the repo, because the install line of the active source is the git line. The package and the image are follow-ups of F-23 (install in one step). Each one can go public at any time after the repo, and each still needs its own typed confirm. When the package goes to PyPI, `active_source` changes, and you deploy the site again.
- **Do you want the site public before the repo?** Recommended: no, never the site before the repo, as the row in docs/plans/INDEX-release.md says. If yes, the site needs GitHub Pro or Cloudflare, and a small change removes the repo links. The install line also fails for a visitor until the repo is public.
- **Which regions may ship empty?** Recommended: `benchmark` and `symbols`. The run waits for F-18 (symbol lookup) and for the record of F-21 (the Augment comparison). The page says so in plain words. Name `skills` only if F-26 (setup and usage skills) is not merged by then. The strict check blocks each region until you name it.
- **Which other names go on the list of private names?** Recommended: add "Ablefy" to "Miela" and "miela_app". The README names it, and the check then keeps it off the page. The list is `PRIVATE_NAMES` in the harness file of F-24 (the public comparison). So one answer serves the comparison page and the site.
- **Does the name need a trademark check before the first public target?** Recommended: yes, once, before the repo is public. The repo is the first target, and the same name is on the site, in the package, and in the plugin. docs/plans/INDEX-release.md records one check from 2026-11-10 that found no conflict. That check did not read the official US and UK sites, so a lawyer has not confirmed it. The shoe brand is the known risk. This is a legal call.

After go-live:

- **May a push to `main` deploy by itself?** Recommended: no. Each deploy stays your act. Look again when the repo is public and you are the required reviewer of the environment.
