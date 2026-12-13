# Contributing

Run `python3 -B -m unittest -v` and `bash -n install.sh uninstall.sh` before proposing changes. Include regression tests for behavior changes. Use synthetic monitor identities. Never add persistent Mutter writes, weaken exact identity checks, or bypass explicit authorization without a documented design review. Report hardware results separately from mocked tests. Include distribution, GNOME/Mutter version, dock model, monitor count, expected/actual behavior and redacted logs. Do not include private XML or serial numbers. Keep changes small and explain rollback implications.
