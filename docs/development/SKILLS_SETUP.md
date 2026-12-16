# Skills and Development Environment Setup

**Verified:** 2026-12-16  
**Host:** macOS 27.2.1, Apple Silicon (`arm64`)

## Setup scope

The repository is still at Phase 00. The Python toolchain and the packages needed for development and the selected research skills are installed. Scientific candidates remain optional extras, and later-phase solver, backend, and frontend packages remain unselected. This keeps the setup aligned with the phase gates in `ROADMAP.md` and `AGENTS.md`.

## Host toolchain

| Tool | Available version | Notes |
|---|---:|---|
| Homebrew | 7.0.19 | Already installed |
| Python | 3.12.16 | Homebrew interpreter at `/opt/homebrew/bin/python3.12`; pinned for this project in `.python-version` |
| `uv` | 0.13.7 | Project and lockfile manager |
| Node.js | 26.13.1 | Already installed; `npx` is available for the Playwright skill |
| npm | 11.20.0 | Already installed |
| Git | 2.54.0 | Already installed |
| GitHub CLI | 2.103.3 | Installed; its saved CLI credentials are invalid, but the Codex GitHub integration was verified separately |
| Codex CLI | 0.174.0 | Already installed |

The shell's bare `python3` still resolves to macOS Python 3.9.6. Use the project environment below for project and skill scripts; it uses Python 3.12.16 and satisfies the engine's `>=3.11` requirement.

## Python environment

`engine/pyproject.toml` now defines three optional extras. `engine/uv.lock` pins the resolved package set. The virtual environment is `engine/.venv/`, which the repository already ignores.

| Extra | Purpose | Packages |
|---|---|---|
| `dev` | Project quality and schema checks | pytest, Ruff, mypy, jsonschema |
| `scientific-candidates` | Optional Phase 00 evaluation dependencies; not engine runtime requirements | NumPy, SciPy, Pydantic v2, PyYAML |
| `agent-skills` | Local analysis and research scripts for the selected skills; marked Python 3.12+ | NumPy, SciPy, Matplotlib, pandas, Pint, uncertainties, requests, pydoe |

Installed versions in `engine/.venv/`:

| Package | Version |
|---|---:|
| NumPy | 2.5.3 |
| SciPy | 1.18.1 |
| Pydantic | 2.14.4 |
| PyYAML | 6.0.5 |
| jsonschema | 4.26.0 |
| pytest | 9.2.0 |
| Ruff | 0.17.7 |
| mypy | 2.4.1 |
| Matplotlib | 3.11.2 |
| pandas | 3.0.6 |
| Pint | 0.26.1 |
| uncertainties | 3.2.3 |
| requests | 2.34.2 |
| pydoe | 1.5.0 |

The skill packages follow the pinned versions documented by the selected [K-Dense scientific agent skills](https://github.com/K-Dense-AI/scientific-agent-skills/tree/v2.72.0). The project extras are optional; no scientific dependency was added to the engine's required runtime dependencies. Python 3.12 is pinned while `engine/pyproject.toml` continues to support Python 3.11 and later. The tested Matplotlib release supports Python 3.11 and later ([PyPI release metadata](https://pypi.org/project/matplotlib/3.11.2/)); pandas 3.0.6 supports Python 3.11 and later ([PyPI release metadata](https://pypi.org/project/pandas/3.0.6/)).

### Recreate and use the environment

From the repository root:

```bash
uv --directory engine sync --python 3.12 --extra dev --extra scientific-candidates --extra agent-skills --no-install-project
source engine/.venv/bin/activate
python --version
```

The `--no-install-project` option is intentional while the engine package remains scaffolded. The extras are recorded in `pyproject.toml`, and the exact resolution is recorded in `uv.lock` using uv's optional dependency support ([uv dependency documentation](https://docs.astral.sh/uv/concepts/projects/dependencies/)).

## Installed skills

### Project skills

Six project skills are installed under `.agents/skills/`:

- `polyhouse-geometry`
- `cfd-engineering`
- `multiphysics-coupling`
- `scientific-validation`
- `simulation-debugging`
- `phase-gate-review`

Their instructions were checked and edited to use current roadmap evidence instead of carrying stale phase status forward. The geometry skill's coordinate wording was corrected to state `+z` upward and `z = 0` for the ground plane.

### K-Dense scientific skills

Eight skills from `K-Dense-AI/scientific-agent-skills`, tag `v2.72.0`, are installed under `.agents/skills/`:

- `scientific-visualization`
- `scientific-critical-thinking`
- `matplotlib`
- `experimental-design`
- `literature-review`
- `scientific-writing`
- `citation-management`
- `uncertainty-and-units`

The upstream skill contents were preserved. Their local dependencies needed for numerical, plotting, unit, uncertainty, design, and citation CLI workflows are installed in the `agent-skills` environment extra.

### Playwright

The OpenAI `playwright` skill is installed under `.agents/skills/playwright/`. Its wrapper is executable and invokes `@playwright/cli` through `npx`; the locally cached CLI is version 0.1.26. A blank browser page was opened, snapshotted, and closed successfully. The generated temporary snapshot was removed after the check. The skill source is [OpenAI's curated Playwright skill](https://github.com/openai/skills/tree/main/skills/.curated/playwright).

### Superpowers

The official `obra/superpowers` Codex plugin is enabled at version 6.3.0 (Codex catalog revision `31d70cc1`). All ten requested skill files are present:

- `using-git-worktrees`
- `test-driven-development`
- `systematic-debugging`
- `executing-plans`
- `finishing-a-development-branch`
- `brainstorming`
- `writing-plans`
- `requesting-code-review`
- `receiving-code-review`
- `verification-before-completion`

The verification skill was discovered and activated in a fresh Codex process. The plugin source is [obra/superpowers](https://github.com/obra/superpowers).

## Integrations

| Integration | Installed version | Verification |
|---|---:|---|
| Context7 | 1.0.2; marketplace revision `703318e2fdcfb5329c0478df587f077a78353841` | A fresh Codex process resolved and retrieved documentation for all ten requested libraries; no authentication prompt occurred. See the [verification report](SKILLS_VERIFICATION_REPORT.md). |
| GitHub | 0.1.12; OpenAI curated catalog revision `31d70cc1` | Read-only repository search and a GitHub Actions workflow-run lookup both succeeded. |
| GitHub code review | GitHub plugin plus built-in `review-agent` and Superpowers review skills | Review skill files are present; no PR mutation was performed. |
| Playwright | OpenAI skill; CLI 0.1.26 via `npx` | CLI help and a blank-page browser smoke check succeeded. |

Context7 setup follows its [Codex integration instructions](https://github.com/upstash/context7/blob/master/docs/clients/codex.mdx). The GitHub integration's plugin connection works; the separate `gh` shell command needs a fresh `gh auth login` before command-line GitHub operations because its saved credentials are invalid. No credential values were read into the report.

## Phase-gated packages not installed

These technologies appear as provisional options in project documentation, but their phase decisions are not complete. They were not installed or added as hard dependencies:

| Technology | Reason |
|---|---|
| OpenFOAM or another external CFD engine | Phase 00 solver evaluation and an approved ADR are required first. |
| Gmsh or another mesher | Phase 00 evaluation and Phase 01 implementation have not selected a meshing tool. |
| PyVista and meshio | Postprocessing and mesh I/O choices are not active project requirements. Their documentation was retrieved through Context7 only. |
| FastAPI and Celery/RQ/ARQ | Backend README places these in Phase 08; the worker choice is explicitly TBD. |
| React, TypeScript, Vite, Three.js, React Three Fiber | Frontend README marks this stack provisional for Phase 08. Node/npm are present, but no frontend package manifest or app dependencies were created. |

Pydantic v2 is available only as an optional candidate extra. No OpenFOAM, external CFD solver, FastAPI backend, or frontend application was installed or implemented.

## Optional skill features not installed

- `pandoc` and `xelatex` are absent, so the literature-review skill's optional PDF export is unavailable until those system tools are installed.
- `scholarly` is absent; it is optional and used only by the citation skill's Google Scholar helper.
- `ipympl` is absent; interactive Jupyter widgets are optional. Matplotlib's local static plotting is installed.
- No OpenRouter or Parallel API credentials were configured or used.

## Change boundary

No application source modules in `engine/src/`, `backend/`, or `frontend/` were changed. The environment changes are limited to `.python-version`, `engine/pyproject.toml`, `engine/uv.lock`, the project skills, and these setup/verification records.
