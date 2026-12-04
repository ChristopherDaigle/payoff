# Changelog

All notable changes are listed here. The project follows
[Semantic Versioning](https://semver.org/).

## 0.1.1 - 2026-12-04

- The example values in the README, the quickstart, the tests, and the
  workbook now match the articles: review capacity 50%, overturn rate 5%,
  and a build of $250,000 over six months. No change to the functions.

## 0.1.0 - 2026-11-30

First release.

- `model`: expected value per item for review-everything, no-review, and
  routed designs; best cut-off within review capacity, exact at the capacity
  edge; break-even accuracy; value of more capacity; payback on the build
  and net value over its years of use.
- `measure`: ranges, one-at-a-time sensitivity, joint simulation, value of
  information per input; reviewer statistics (Beta update, Wilson interval,
  seeded-error sample size, error rate implied by edits).
- `discretion`: proceed, wait, or stop for a project taken on for its option
  value.
- Tests that reproduce the published workbook's numbers.
