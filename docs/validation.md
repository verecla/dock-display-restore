# Validation scope

Original private release: Nobara GNOME Wayland, Mutter 50.6, Lenovo Legion Pro 5, ThinkPad Universal Thunderbolt 4 Smart Dock (40B1), Samsung 3440x1440 at 165 Hz, two portrait Dell 1920x1080 at 60 Hz and internal 2560x1600 at 240 Hz. Connector assignments changed across boots. On one stable-release boot, the watcher observed two entries, then five (one duplicate), then four unique entries. It waited six seconds after the final topology and completed temporary apply/readback. User confirmed physical output and layout. Original release passed 45 automated tests and live lifecycle tests. RC1 passed reconnect, undocked startup and normal resume. Manual rollback was tested in earlier versions.

Public preview: synthetic tests only; no graphical session available in the packaging environment. No claim of live compatibility for generalized profiles or other distributions. CI configuration supplied but hosted CI has not run yet.
