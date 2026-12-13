# Changelog

## 1.1.0-beta.1 — public preview
- Derive authorized identities from one explicitly selected saved configuration.
- Generalize monitor counts while retaining exact topology and rollback constraints.
- Add private profile selector, synthetic fixtures, profile tests and CI.
- Remove workstation-specific paths, identifiers and documentation; reduce topology log detail.
- Verify copied profile during installation and reject dangling installation symlinks.
- Live profile discovery, private export, connector remapping and Mutter verification passed on the original four-display workstation. Automated CI passed on Ubuntu 24.04 with Python 3.10 through 3.14 (51 tests per version). Automatic restoration with the generalized release remains unverified.

## 1.0.0 — private workstation release, 2026-12-12
- Hardware identity matching, verification, temporary apply and manual rollback.
- Automatic session watcher, stabilization, digest authorization and lifecycle cleanup.
- 45 automated tests and live startup, shutdown and reinstallation validation. Earlier RC1 validated docking, undocking and sleep/resume.
