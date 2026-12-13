#!/usr/bin/env python3
"""Session-local, opt-in monitor watcher. No persistent Mutter writes."""
import argparse
import importlib.util
import logging
import time
from pathlib import Path
import fcntl
import os
import hashlib
import signal
import sys
sys.dont_write_bytecode = True

spec = importlib.util.spec_from_file_location('restore', Path(__file__).with_name('dock-display-restore.py'))
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
LOG = logging.getLogger('dock-display-restore')

def topology(state):
    return tuple(sorted(tuple(s) for s, _, _ in state[1]))

class Watcher:
    def __init__(self, rows, read, apply, clock=time.monotonic, settle=5):
        self.rows, self.read, self.apply, self.clock = rows, read, apply, clock
        self.settle = settle
        self.last = None
        self.since = 0
        self.handled = False

    def tick(self):
        state = self.read()
        key = topology(state)
        if key != self.last:
            self.last, self.since, self.handled = key, self.clock(), False
            LOG.info('Topology changed: %d entries, %d unique identities', len(key), len({s[1:] for s in key}))
        if self.handled or self.clock() - self.since < self.settle:
            return
        if len(key) != len(self.rows) or {s[1:] for s in key} != r.identities(self.rows):
            self.handled = True
            LOG.info('Skipping unfamiliar or incomplete topology')
            return
        # Retry incomplete initialization for up to 60 seconds, never retry a write.
        try:
            plan = list(r.inspect(self.rows, state[1]))
            r.snapshot(state)
        except (ValueError, KeyError) as exc:
            if self.clock() - self.since >= 60:
                self.handled = True
                LOG.warning('Initialization timeout: %s', exc)
            return
        self.handled = True
        if r.check_applied(state, plan):
            LOG.info('Layout already matches; no apply needed')
            return
        LOG.info('Restoring authorized profile')
        self.apply(state, plan)
        LOG.info('Restoration complete')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile', type=Path, required=True)
    p.add_argument('--sha256', required=True, help='Explicitly authorized profile digest')
    p.add_argument('--once', action='store_true', help='Inspect and verify only; never apply')
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    if hashlib.sha256(args.profile.read_bytes()).hexdigest() != args.sha256:
        p.error('Profile digest changed; reinstall to authorize')
    rows = r.profile(args.profile)
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    read = lambda: r.get_state(bus, Gio)
    if args.once:
        state = read()
        r.verify(bus,state,list(r.inspect(rows,state[1])),Gio,GLib)
        LOG.info('Verification accepted; no changes made')
        return 0
    lockpath = Path(os.environ['XDG_RUNTIME_DIR']) / 'dock-display-restore.lock'
    with lockpath.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            LOG.info('Watcher already running; exiting')
            return 0
        stopping = False
        def stop(signum, frame):
            nonlocal stopping
            stopping = True
        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        def apply(state, plan):
            if hashlib.sha256(args.profile.read_bytes()).hexdigest() != args.sha256:
                raise RuntimeError('Authorized profile changed')
            r.restore(bus,state,plan,Gio,GLib,unattended=True)
        watcher = Watcher(rows, read, apply)
        while not stopping:
            try:
                watcher.tick()
            except Exception:
                LOG.exception('Watcher stopped after error; inspect journal before restarting')
                return 1
            if not stopping:
                time.sleep(2)
        LOG.info("Watcher stopped")
        return 0

if __name__ == '__main__':
    raise SystemExit(main())
