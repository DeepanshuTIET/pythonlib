# Contributing

Thanks for your interest in improving **data-energy-ff**! This guide covers the
day-to-day development workflow and how releases are cut.

## Development setup

```bash
git clone https://github.com/shubhquant1125ff-commits/pythonlib.git
cd pythonlib
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Running the tests

```bash
pytest
```

The plotting tests run headless. If you run the suite in an environment without a
display, set the Matplotlib backend first:

```bash
MPLBACKEND=Agg pytest
```

## Making changes

1. Create a branch off `main`.
2. Keep the public API stable, or note breaking changes in `CHANGELOG.md`.
3. Add or update tests for any behavior you change.
4. Make sure `pytest` passes locally.
5. Open a pull request describing the change. CI must be green before merge.

## Releasing (maintainers)

Publishing to PyPI is automated via `.github/workflows/publish.yml` using PyPI
**Trusted Publishing** (OIDC — no API token stored in the repo).

One-time setup on PyPI:

1. Create the project owner/maintainer account and (optionally) reserve the
   `data-energy-ff` name with a first manual upload, or configure a
   "pending publisher".
2. On PyPI, go to the project's **Publishing** settings and add a GitHub Actions
   trusted publisher:
   - Owner: `shubhquant1125ff-commits`
   - Repository: `pythonlib`
   - Workflow file: `publish.yml`
   - Environment: `pypi`

To cut a release:

1. Bump `version` in `pyproject.toml` (follow SemVer).
2. Move the notes under `## [Unreleased]` in `CHANGELOG.md` into a new version section.
3. Commit, then tag: `git tag v0.1.0 && git push --tags`.
4. Create a GitHub **Release** for that tag. The publish workflow builds the sdist +
   wheel and uploads them to PyPI automatically.

### Token-based fallback

If you prefer an API token instead of Trusted Publishing, add a repository secret
named `PYPI_API_TOKEN` and swap the publish step to pass
`password: ${{ secrets.PYPI_API_TOKEN }}` to the upload action. Trusted Publishing is
recommended because there is no long-lived secret to manage.
