#!/usr/bin/env python3
"""GNOME dock layout inspection and explicit temporary restoration."""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

def identities(rows):
    ids = [tuple(r['identity']) for r in rows]
    if not ids or len(set(ids)) != len(ids) or any(not all(i) for i in ids):
        raise ValueError('Missing or ambiguous monitor identities')
    return set(ids)


def profile(path):
    root = ET.parse(path).getroot()
    configs = root.findall('configuration')
    if root.tag != 'monitors' or len(configs) != 1:
        raise ValueError('Select exactly one configuration using select-profile.py')
    config = configs[0]
    if config.find('disabled') is not None or config.findtext('layoutmode', 'logical') != 'logical':
        raise ValueError('Disabled displays and non-logical layouts are unsupported')
    rows = []
    for logical in config.findall('logicalmonitor'):
        if len(logical.findall('monitor')) != 1 or logical.findtext('transform/flipped', 'no') != 'no':
            raise ValueError('Mirrored or flipped layouts are unsupported')
        monitor = logical.find('monitor')
        spec = monitor.find('monitorspec')
        identity = tuple(spec.findtext(k) for k in ('vendor','product','serial'))
        rows.append(dict(identity=identity, connector=spec.findtext('connector'), x=int(logical.findtext('x')), y=int(logical.findtext('y')), scale=float(logical.findtext('scale','1')), rotation=logical.findtext('transform/rotation','normal'), primary=logical.findtext('primary')=='yes', width=int(monitor.findtext('mode/width')), height=int(monitor.findtext('mode/height')), rate=float(monitor.findtext('mode/rate'))))
    identities(rows)
    if sum(r['primary'] for r in rows) != 1:
        raise ValueError('Exactly one primary required')
    return rows

def inspect(rows, monitors):
    live = {}
    for spec, modes, props in monitors:
        identity = tuple(spec[1:])
        if identity in live:
            raise ValueError(f'Ambiguous monitor identity: {identity}')
        live[identity]=(spec[0], modes)
    if set(live)!=identities(rows):
        raise ValueError('Connected monitor identities do not exactly match the selected profile')
    for row in rows:
        connector, modes = live[row['identity']]
        candidates=[m for m in modes if tuple(m[1:3])==(row['width'],row['height']) and abs(m[3]-row['rate'])<0.01 and any(abs(s-row['scale'])<0.001 for s in m[5]) and m[6].get('refresh-rate-mode')!='variable']
        if len(candidates)!=1:
            raise ValueError(f"{row['identity'][1]}: expected one compatible fixed mode, found {len(candidates)}")
        yield row, connector, candidates[0][0]

def verification_payload(serial, plan, properties):
    rotations = {'normal': 0, 'left': 1, 'upside_down': 2, 'right': 3}
    if not plan or sum(bool(r['primary']) for r,c,m in plan) != 1:
        raise ValueError('Expected active displays and exactly one primary')
    if len({c for r,c,m in plan}) != len(plan):
        raise ValueError('Duplicate connector')
    if properties.get('layout-mode') != 1:
        raise ValueError('Expected logical layout mode 1')
    logical = [(r['x'], r['y'], r['scale'], rotations[r['rotation']], r['primary'], [(c,m,{})]) for r,c,m in plan]
    return (serial, 0, logical)

def verify(bus, state, plan, Gio, GLib, method=0):
    serial, _, logical = verification_payload(state[0], plan, state[3])
    if method not in (0, 1):
        raise ValueError("Only verification and temporary apply supported")
    if method not in (0, 1):
        raise ValueError('Only verification and temporary application allowed')
    params = GLib.Variant('(uua(iiduba(ssa{sv}))a{sv})', (serial, method, logical, {'layout-mode': GLib.Variant('u', 1)}))
    bus.call_sync('org.gnome.Mutter.DisplayConfig','/org/gnome/Mutter/DisplayConfig','org.gnome.Mutter.DisplayConfig','ApplyMonitorsConfig',params,GLib.VariantType.new('()'),Gio.DBusCallFlags.NONE,10000,None)

def current_state(bus, Gio):
    return bus.call_sync('org.gnome.Mutter.DisplayConfig','/org/gnome/Mutter/DisplayConfig','org.gnome.Mutter.DisplayConfig','GetCurrentState',None,None,Gio.DBusCallFlags.NONE,10000,None).unpack()

def check_applied(state, plan):
    _, _, logical = verification_payload(state[0], plan, state[3])
    expected = {c: (x,y,scale,rot,primary,m) for x,y,scale,rot,primary,outputs in logical for c,m,_ in outputs}
    identities = {c: tuple(r['identity']) for r,c,m in plan}
    modes = {}
    for spec, available, props in state[1]:
        if identities.get(spec[0]) != tuple(spec[1:]) or spec[0] in modes:
            return False
        active = [m[0] for m in available if m[6].get('is-current')]
        if len(active) != 1:
            return False
        modes[spec[0]] = active[0]
    actual = {}
    for x,y,scale,rot,primary,specs,props in state[2]:
        if len(specs) != 1:
            return False
        c = specs[0][0]
        if c in actual or c not in modes or identities.get(c) != tuple(specs[0][1:]):
            return False
        actual[c] = (x,y,scale,rot,primary,modes[c])
    return set(actual) == set(expected) == set(modes) and all(
        a[:2] == expected[c][:2] and abs(a[2]-expected[c][2]) < 0.001 and a[3:] == expected[c][3:]
        for c,a in actual.items())

def get_state(bus, Gio):
    return bus.call_sync('org.gnome.Mutter.DisplayConfig','/org/gnome/Mutter/DisplayConfig','org.gnome.Mutter.DisplayConfig','GetCurrentState',None,None,Gio.DBusCallFlags.NONE,10000,None).unpack()

def snapshot(state):
    if state[3].get('layout-mode') != 1:
        raise ValueError('Unsupported live layout mode')
    modes = {tuple(spec): [m[0] for m in ms if m[6].get('is-current')] for spec,ms,props in state[1]}
    rotations = {0:'normal',1:'left',2:'upside_down',3:'right'}
    plan=[]
    for x,y,scale,rotation,primary,specs,props in state[2]:
        if len(specs)!=1 or rotation not in rotations:
            raise ValueError('Unsupported mirrored or transformed live layout')
        spec=tuple(specs[0])
        if len(modes[spec])!=1:
            raise ValueError('Ambiguous current mode')
        plan.append((dict(identity=spec[1:],x=x,y=y,scale=scale,rotation=rotations[rotation],primary=primary),spec[0],modes[spec][0]))
    if identities([r for r,c,m in plan]) != {tuple(spec[1:]) for spec,ms,props in state[1]} or len(plan) != len(state[1]):
        raise ValueError('Recovery requires all connected displays active')
    verification_payload(state[0],plan,state[3])
    return plan

def signature(plan):
    return sorted((tuple(r['identity']),c,m,r['x'],r['y'],round(r['scale'],6),r['rotation'],r['primary']) for r,c,m in plan)

class LayoutCancelled(Exception):
    """User declined or confirmation expired; rollback verified."""


def confirm_layout(timeout=30):
    import math, select, sys, time, termios
    deadline = time.monotonic() + timeout
    stationary = sys.stdin.isatty() is True and sys.stdout.isatty() is True
    original = None
    prompt = 'Keep this configuration? [y/N]: '
    answer = ''
    last = None
    try:
        if stationary:
            original = termios.tcgetattr(sys.stdin)
            settings = termios.tcgetattr(sys.stdin)
            settings[3] &= ~(termios.ECHO | termios.ECHONL | termios.ICANON)
            settings[6][termios.VMIN] = 1
            settings[6][termios.VTIME] = 0
            termios.tcsetattr(sys.stdin, termios.TCSANOW, settings)
            print('Time remaining:   seconds')
            print(prompt, end='', flush=True)
        else:
            print(prompt, flush=True)
        while True:
            remaining = deadline - time.monotonic()
            seconds = max(0, math.ceil(remaining))
            if seconds != last:
                if stationary:
                    # Save cursor on input line, update timer above, restore cursor.
                    print(f'\x1b[s\x1b[1A\r\x1b[2KTime remaining: {seconds:2d} seconds\x1b[u', end='', flush=True)
                elif remaining > 0:
                    print(f'Time remaining: {seconds:2d} seconds', flush=True)
                last = seconds
            if remaining <= 0:
                if stationary: print(flush=True)
                print('Confirmation timed out.', flush=True)
                return False
            ready, _, _ = select.select([sys.stdin], [], [], min(1, remaining))
            if not ready:
                continue
            if stationary:
                import os
                char = os.read(sys.stdin.fileno(), 1)
                if char in (b'\n', b'\r', b'\x04', b''):
                    print(flush=True)
                    if char in (b'\x04', b''): answer = ''
                elif char in (b'\x7f', b'\x08'):
                    if answer:
                        answer = answer[:-1]
                        print('\b \b', end='', flush=True)
                    continue
                else:
                    if char in (b'y', b'Y', b'n', b'N', b'e', b'E', b's', b'S', b'o', b'O') and len(answer) < 3:
                        answer += char.decode('ascii')
                        print(char.decode('ascii'), end='', flush=True)
                    else:
                        # Reject unsupported input rather than silently accepting it.
                        answer = 'invalid'
                        print(flush=True)
                        print('Confirmation response: invalid', flush=True)
                        return False
                    continue
            else:
                answer = sys.stdin.readline().strip()
            normalized = answer.lower()
            print('Confirmation response: ' + (normalized if normalized in ('y','yes','n','no') else '(empty or invalid)'), flush=True)
            return normalized in ('y', 'yes') and time.monotonic() < deadline
    finally:
        if original is not None:
            termios.tcsetattr(sys.stdin, termios.TCSAFLUSH, original)


def restore(bus,state,plan,Gio,GLib, unattended=False):
    import sys
    previous=snapshot(state)
    if identities([r for r,c,m in previous]) != identities([r for r,c,m in plan]):
        raise ValueError("Restoration requires identical active monitor sets")
    if signature(previous)==signature(plan):
        print('Layout already correct; no changes needed.')
        return
    if not unattended and not sys.stdin.isatty():
        raise ValueError('Interactive terminal required for confirmation')
    verify(bus,state,previous,Gio,GLib)
    verify(bus,state,plan,Gio,GLib)
    fresh=get_state(bus,Gio)
    if fresh[0]!=state[0] or signature(snapshot(fresh))!=signature(previous):
        raise ValueError('Display state changed during verification; retry')
    print('Applying authorized unattended layout.' if unattended else 'Applying temporary layout. If not confirmed within 30 seconds, attempting rollback.',flush=True)
    try:
        verify(bus,fresh,plan,Gio,GLib,1)
        import time
        for _ in range(10):
            after=get_state(bus,Gio)
            if check_applied(after,plan):
                break
            time.sleep(0.5)
        else:
            raise ValueError('Applied layout differs from requested layout')
        print('Temporary layout applied and verified.', flush=True)
        if unattended or confirm_layout():
            print('Unattended restoration verified.' if unattended else 'Temporary layout confirmed. Saved XML was not intentionally modified.')
            return
        raise LayoutCancelled('Layout not confirmed')
    except (Exception, KeyboardInterrupt) as exc:
        try:
            current=get_state(bus,Gio)
            if {tuple(s) for s,ms,p in current[1]} != {tuple(s) for s,ms,p in state[1]}:
                raise ValueError('Connector topology changed; refusing stale rollback')
            verify(bus,current,previous,Gio,GLib)
            verify(bus,current,previous,Gio,GLib,1)
            if signature(snapshot(get_state(bus,Gio)))!=signature(previous):
                raise ValueError('Rollback verification mismatch')
            print('Previous layout restored.')
        except Exception as rollback:
            raise RuntimeError(f'Application failed: {exc}; rollback failed: {rollback}. Log out or reboot if needed.') from rollback
        if isinstance(exc, (LayoutCancelled, KeyboardInterrupt)):
            raise LayoutCancelled('Configuration cancelled; previous layout restored and verified.') from exc
        raise RuntimeError(f'Application failed; previous layout restored: {exc}') from exc

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',type=Path,default=Path.home()/'.config/dock-display-restore-profile.xml')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--apply',action='store_true',help='Verify then temporarily apply (method 1)')
    group.add_argument('--verify',action='store_true',help='Ask Mutter to verify only (method 0)')
    args=p.parse_args()
    attempted=False
    try:
        from gi.repository import Gio, GLib
        bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
        state=current_state(bus,Gio)
        print('dock-display-restore 1.1.0-beta.1 | ' + ('TEMPORARY APPLY' if args.apply else 'VERIFY ONLY'))
        print('Connected monitors:')
        for spec, modes, props in state[1]:
            print(' ', ' | '.join(spec))
        plan=list(inspect(profile(args.profile),state[1]))
        print('\nProposed layout:')
        for r,c,m in plan:
            print(f"  {r['identity'][1]}: {r['connector']} -> {c} | {m} | position={r['x']},{r['y']} | rotation={r['rotation']} | scale={r['scale']} | primary={r['primary']}")
        if args.verify or args.apply:
            verify(bus,state,plan,Gio,GLib)
            print('Mutter verification accepted (method 0).')
        if args.apply:
            if check_applied(state,plan):
                print('Layout already matches; no apply needed.')
                return 0
            attempted=True
            restore(bus,state,plan,Gio,GLib)
            return 0
        print('\nAll identities and requested modes matched. No settings changed.')
        return 0
    except LayoutCancelled as e:
        print(e)
        return 2
    except Exception as e:
        print(f'Operation stopped: {e}')
        print('Apply attempted; inspect display settings before retrying.' if attempted else 'No settings changed by this utility.')
        return 1

if __name__=='__main__':
    raise SystemExit(main())
