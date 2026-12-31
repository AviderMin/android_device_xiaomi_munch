#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the shipped Bluetooth APK signer with the platform seinfo policy."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target_files', type=Path)
    parser.add_argument('--bin', type=Path, default=Path('out/host/linux-x86/bin'))
    args = parser.parse_args()
    tools = args.bin.resolve()
    deapexer = [tools / 'deapexer', '--debugfs_path', tools / 'debugfs_static',
                '--fsckerofs_path', tools / 'fsck.erofs']

    with ZipFile(args.target_files) as archive, tempfile.TemporaryDirectory() as tmp:
        policy = ET.fromstring(archive.read('SYSTEM/etc/selinux/plat_mac_permissions.xml'))
        signers = [s for s in policy.iter('signer')
                   if s.find("./seinfo[@value='bluetooth']") is not None]
        if len(signers) != 1:
            raise SystemExit('Expected exactly one Bluetooth seinfo signer')
        expected = hashlib.sha256(bytes.fromhex(signers[0].attrib['signature'])).hexdigest()

        apex = Path(tmp) / 'bt.apex'
        capex = 'SYSTEM/apex/com.android.bt.capex'
        if capex in archive.namelist():
            src = archive.extract(capex, tmp)
            subprocess.run([*deapexer, 'decompress', '--input', src, '--output', apex],
                           check=True)
        else:
            apex.write_bytes(archive.read('SYSTEM/apex/com.android.bt.apex'))
        out = Path(tmp) / 'unpacked'
        subprocess.run([*deapexer, 'extract', apex, out], check=True)
        apk, = out.rglob('Bluetooth.apk')
        report = subprocess.check_output(
            [tools / 'apksigner', 'verify', '--print-certs', apk], text=True)
        digests = re.findall(r'certificate SHA-256 digest: ([a-fA-F0-9]{64})', report)
        if {digest.lower() for digest in digests} != {expected}:
            raise SystemExit('Bluetooth.apk signer does not match bluetooth seinfo')
        print('Verified Bluetooth.apk and bluetooth seinfo', expected)


if __name__ == '__main__':
    main()
