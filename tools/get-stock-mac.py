#!/usr/bin/env python3
"""Print the factory MAC address of a XikeStor SKS8300-4X4T.

The stock firmware keeps it in the file "factoryData" (offset 0x80) on the
JFFS2_LOG partition (flash 0x200000-0x5fffff, "jffs2" in OpenWrt). The file
is a zlib-compressed JFFS2 node, so it cannot be read with an nvmem cell.

Usage:
  python3 get-stock-mac.py <dump of the JFFS2_LOG partition (4 MiB)>
  e.g. on OpenWrt: cat /dev/mtd4 > /tmp/jffs2_log.bin, copy it to a PC, run this.
Then, on OpenWrt:
  fw_setenv ethaddr <mac>; rm /etc/board-base.json; board_detect; reboot
(also update network.*.macaddr in /etc/config/network, or reset the config)
"""
import struct
import sys
import zlib

data = open(sys.argv[1], 'rb').read()
ino_by_name = {}
i = 0
while (i := data.find(b'\x19\x85\xe0\x01', i)) >= 0:          # dirent nodes
    ino = struct.unpack('>I', data[i + 20:i + 24])[0]
    nsize = data[i + 28]
    ino_by_name[data[i + 40:i + 40 + nsize]] = ino
    i += 4
ino = ino_by_name.get(b'factoryData')
if ino is None:
    sys.exit('factoryData not found')
best = None
i = 0
while (i := data.find(b'\x19\x85\xe0\x02', i)) >= 0:          # inode nodes
    n_ino, ver = struct.unpack('>II', data[i + 12:i + 20])
    off, csize, dsize = struct.unpack('>III', data[i + 44:i + 56])
    comp = data[i + 56]
    if n_ino == ino and off == 0 and (best is None or ver > best[0]):
        raw = data[i + 68:i + 68 + csize]
        best = (ver, zlib.decompress(raw) if comp == 6 else raw)
    i += 4
if best is None:
    sys.exit('factoryData has no data node')
mac = best[1][0x80:0x86]
print(':'.join('%02x' % b for b in mac))
