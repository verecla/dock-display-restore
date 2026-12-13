#!/usr/bin/env python3
"""List saved GNOME configurations or export one to a private local file."""
import argparse
import copy
import os
from pathlib import Path
import xml.etree.ElementTree as ET


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=Path.home()/'.config/monitors.xml')
    p.add_argument('--index', type=int, help='One-based configuration number')
    p.add_argument('--output', type=Path, default=Path.home()/'.config/dock-display-restore-profile.xml')
    a = p.parse_args()
    root = ET.parse(a.source).getroot()
    configs = root.findall('configuration')
    if a.index is None:
        for n, config in enumerate(configs, 1):
            print(f'Configuration {n}:')
            for logical in config.findall('logicalmonitor'):
                for m in logical.findall('monitor'):
                    print(' ', m.findtext('monitorspec/product'), m.findtext('monitorspec/connector'), m.findtext('mode/width'), 'x', m.findtext('mode/height'), '@', m.findtext('mode/rate'), 'position', logical.findtext('x'), logical.findtext('y'), 'primary', logical.findtext('primary', 'no'))
        return
    if not 1 <= a.index <= len(configs):
        p.error('Invalid configuration number')
    selected = ET.Element(root.tag, root.attrib)
    selected.append(copy.deepcopy(configs[a.index-1]))
    # Exclusive creation prevents overwriting the source or existing authorization.
    with os.fdopen(os.open(a.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as f:
        ET.ElementTree(selected).write(f, encoding='utf-8', xml_declaration=True)
    print('Profile exported; verify before enabling restoration.')

if __name__ == '__main__':
    main()
