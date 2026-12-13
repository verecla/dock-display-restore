"""Remove only this utility's files and stop its exact installed watcher."""
import os
import signal
import sys
import time
from pathlib import Path


def watchers(base):
    target = os.fsencode(str(base / 'dock-watch.py'))
    for proc in Path('/proc').iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            if proc.stat().st_uid != os.getuid():
                continue
            args = (proc / 'cmdline').read_bytes().split(b'\0')
            if args[:2] == [b'/usr/bin/python3', target] or args[:3] == [b'/usr/bin/python3', b'-B', target]:
                yield int(proc.name)
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue


def stop(base):
    for pid in list(watchers(base)):
        try:
            fd = os.pidfd_open(pid)
        except ProcessLookupError:
            continue
        try:
            if pid in watchers(base):
                signal.pidfd_send_signal(fd, signal.SIGTERM)
        except ProcessLookupError:
            pass
        finally:
            os.close(fd)
    deadline = time.monotonic() + 30
    while list(watchers(base)):
        if time.monotonic() >= deadline:
            raise RuntimeError('Watcher still running; files retained. Log out and retry.')
        time.sleep(.2)


def cleanup(base):
    if base.is_symlink():
        raise RuntimeError('Refusing symlink installation directory')
    if not base.exists():
        return
    cache = base / '__pycache__'
    if cache.is_symlink():
        raise RuntimeError('Refusing symlink cache directory')
    if cache.is_dir():
        for pattern in ('dock-display-restore.cpython-*.pyc', 'dock-watch.cpython-*.pyc'):
            for item in cache.glob(pattern):
                if item.is_file() and not item.is_symlink():
                    item.unlink()
        if not any(cache.iterdir()):
            cache.rmdir()
    for name in ('dock-watch.py', 'dock-display-restore.py', 'profile.xml'):
        (base / name).unlink(missing_ok=True)
    try:
        base.rmdir()
    except OSError as exc:
        raise RuntimeError(f'Installation directory retained: {exc}; inspect remaining files') from exc


def main():
    if os.geteuid() == 0 or sys.argv[1:] not in (['--disable'], ['--remove']):
        return 1
    home = Path.home()
    base = home / '.local/share/dock-display-restore'
    auto = home / '.config/autostart/dock-display-restore.desktop'
    try:
        auto.unlink(missing_ok=True)
        stop(base)
        print('Autostart disabled; watcher stopped.')
        if sys.argv[1] == '--remove':
            cleanup(base)
            print('Installed files removed; original profile preserved.')
    except (OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
