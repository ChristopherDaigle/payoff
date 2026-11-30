# Security

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please report security issues privately through GitHub's private
vulnerability reporting on this repository (Security tab, "Report a
vulnerability"). Do not open a public issue. Expect an acknowledgement within
a week.

## Scope and design

- The package has no runtime dependencies and makes no network calls, file
  writes, or subprocess calls. It does arithmetic on the numbers it is given.
- Inputs are validated when a `Params` or `Range` is created: non-numbers,
  non-finite values, negatives, and rates outside 0 to 1 are rejected.
- Randomness (`simulate`) uses Python's `random` module with a fixed seed for
  repeatable results. It is not used for anything security-related.
- Development dependencies are pinned in `uv.lock`. CI runs on GitHub-hosted
  runners with actions pinned to full commit SHAs and read-only permissions.
- The workbook in `tests/data` contains formulas only, no macros.
