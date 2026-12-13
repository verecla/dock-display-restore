# Validation scope

Original private release: Nobara GNOME Wayland, Mutter 50.6, Lenovo Legion Pro 5, ThinkPad Universal Thunderbolt 4 Smart Dock (40B1), Samsung 3440x1440 at 165 Hz, two portrait Dell 1920x1080 at 60 Hz and internal 2560x1600 at 240 Hz. Connector assignments changed across boots. On one stable-release boot, the watcher observed two entries, then five (one duplicate), then four unique entries. It waited six seconds after the final topology and completed temporary apply/readback. User confirmed physical output and layout. Original release passed 45 automated tests and live lifecycle tests. RC1 passed reconnect, undocked startup and normal resume. Manual rollback was tested in earlier versions.

## Public beta validation — December 13, 2026

- All 51 automated unit tests passed locally on Nobara.
- GitHub Actions passed on Ubuntu 24.04 with Python 3.10, 3.11, 3.12, 3.13 and 3.14: 255 successful test executions.
- Installation and uninstallation script syntax checks passed.
- Live profile discovery identified 17 saved GNOME configurations.
- Selected profile exported successfully with permissions 0600.
- All four live monitor identities and requested modes matched.
- All three changed external DisplayPort connector assignments were correctly remapped.
- Mutter accepted verification using method 0. No display settings were changed.
- Existing private 1.0.0 installation was left untouched.

## Remaining validation limitations

The generalized public beta has passed live verification on the original workstation. Live temporary application, automatic restoration, rollback and installation lifecycle testing of the generalized edition remain pending. Other hardware configurations and graphical environments remain unverified. Hosted CI uses mocked display interfaces and does not establish live GNOME compatibility.

