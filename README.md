# Dock Display Restore

A hardware-aware monitor layout restoration utility for GNOME Wayland. It matches monitor vendor/product/serial tuples instead of saved connector names, waits for stable enumeration, and uses Mutter's session D-Bus interface to verify and temporarily restore a selected layout. No root privileges or firmware changes.

**Public preview: 1.1.0-beta.1.** Derived from the workstation-tested 1.0.0 release. Generalized profile selection and variable monitor counts are unit-tested. Profile discovery, export, identity matching, connector remapping and Mutter verification have passed live testing on the original four-display workstation. Automatic restoration with this generalized release and other hardware configurations remain unverified. Do not replace a working installation merely to try this preview.

## Requirements

Linux, GNOME Wayland, Python 3.10+ with PyGObject (Gio/GLib), Bash, systemd-cat, Linux pidfd support (kernel 5.3+), a writable user configuration directory and Mutter's DisplayConfig interface. Tested original environment: Nobara, Mutter 50.6, Lenovo 40B1 Thunderbolt dock, four active displays. Other environments are unverified. KDE, X11, mirrored/flipped layouts, disabled connected displays, ambiguous identities and non-logical layout mode are unsupported.

On Fedora/Nobara, PyGObject is typically provided by `python3-gobject`; on Debian/Ubuntu by `python3-gi`. Use your distribution's system Python. Run all utility commands as your normal user in the graphical session.

## Quick start

1. Configure the desired arrangement in GNOME Settings > Displays. Save work before testing. Keep a private backup of `~/.config/monitors.xml`.
2. From the extracted repository, run `python3 -B -m unittest -v` (mocked tests, no live display changes).
3. List saved configurations:

   ```sh
   /usr/bin/python3 -B select-profile.py
   ```

4. Select the configuration number matching your desired layout (replace 1 with the actual number):

   ```sh
   /usr/bin/python3 -B select-profile.py --index 1
   /usr/bin/python3 -B dock-display-restore.py --verify
   ```

   The selector exports one configuration to `~/.config/dock-display-restore-profile.xml`, mode 0600, without overwriting an existing file. It never modifies the original XML. Review the proposed layout and stop if it is incorrect. Use `--source` to select a saved backup instead. For a new selection, move the old exported file aside first.
5. Optional manual trial: `/usr/bin/python3 -B dock-display-restore.py --apply`. Confirm with y/yes within 30 seconds or the utility attempts rollback. Do not run manual apply concurrently with a watcher.
6. Only after successful manual validation, opt in to automatic temporary restoration:

   ```sh
   bash install.sh --enable
   ```

   Log out and back in. Installation copies and verifies the selected profile and pins its SHA-256 digest. Existing installations must be removed using their original uninstall script before installing this preview. Never use sudo.

## Operation and removal

The watcher polls every two seconds, waits five seconds for stable topology, retries incomplete initialization for up to 60 seconds and attempts restoration once per observed topology. Unknown, incomplete or duplicate monitor sets are skipped. It uses a runtime lock, stops on unexpected errors, and avoids applying an already correct layout. Only Mutter methods 0 (verify) and 1 (temporary) are used. Method 2 is prohibited.

```sh
journalctl --user -t dock-display-restore -b --no-pager
pgrep -af dock-watch.py
bash uninstall.sh --disable
bash uninstall.sh --remove
```

Disable removes autostart and stops the installed watcher; remove also deletes known installed files and cache. Unknown files are preserved. Neither command undoes a layout already applied or removes the original GNOME XML or exported source profile. To re-enable, remove and reinstall. If shutdown fails, log out and retry. Keep the repository for its lifecycle scripts.

## Limitations and safety

This is a workaround, not a Mutter patch. Exact connected identity matching and all-active rollback are required. Monitor identities may be unreliable or duplicated on some hardware. Only unique fixed modes and supported scaling are accepted. A same-topology layout change or very brief disconnect can be missed. Rollback is best effort and requires unchanged topology; Mutter readback cannot prove physical image output. If recovery fails, log out or reboot. Future Mutter API changes may break compatibility. No guarantee is made for untested hardware.

Dash to Dock is separate: if it follows a stale connector, its `preferred-monitor-by-connector` setting can be set to `primary` on versions supporting that setting, with preferred-monitor=-2 and multi-monitor=false. The utility never changes extension settings.

## Privacy and contributions

Do not commit real monitor XML, serial numbers, usernames or raw journals. Tests use synthetic identities. Manual inspection and error logs may contain monitor identifiers; redact before sharing. See [CONTRIBUTING.md](CONTRIBUTING.md) and [validation notes](docs/validation.md).

MIT license. Developed with AI-assisted coding and hands-on workstation testing.
