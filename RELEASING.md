# Releasing

Releases go to [PyPI](https://pypi.org/project/payoff/) through the Release
workflow, using PyPI trusted publishing. No password or API token is stored
in the repository or on a laptop.

## One-time setup

1. On PyPI, sign in, turn on two-factor authentication, and open
   **Your account > Publishing**. Add a pending publisher:
   - PyPI project name: `payoff`
   - Owner: `ChristopherDaigle`
   - Repository name: `payoff`
   - Workflow name: `release.yml`
   - Environment name: `pypi`
2. On GitHub, open the repository's **Settings > Environments**, create an
   environment named `pypi`, and add yourself as a required reviewer so every
   release waits for your approval.

A pending publisher does not reserve the name. The name is claimed when the
first release uploads, so do step 1 and the first release in one sitting.

## Each release

1. Update `version` in `pyproject.toml`, `version` and `date-released` in
   `CITATION.cff`, and `CHANGELOG.md`. Run `uv lock`.
2. Check: `uv run ruff check && uv run ruff format --check && uv run mypy &&
   uv run pytest`.
3. Commit, then tag and push:

   ```bash
   git tag v0.1.0
   git push origin main v0.1.0
   ```

4. Approve the run in the Actions tab. The workflow checks that the tag
   matches the version, runs the tests, builds, and uploads.
