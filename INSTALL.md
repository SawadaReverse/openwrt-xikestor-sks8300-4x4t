# OpenWrt on XikeStor SKS8300-4X4T — installation

Status: unofficial build (OpenWrt main r38618-9f5cd5e03c + the patch in this
directory + openwrt PR #26852 for the CTF2302 fan controller). Tested on one
unit (HW V1.0, stock firmware R0003, U-Boot 2011.12.(3.6_CURRENT) Jul 27 2026).

## What you need

- Serial console: the front "Console" RJ-45, 115200 8N1 (Cisco-style cable)
- A TFTP server on the same LAN as one of the switch ports
- About 5 minutes per step; nothing has to be soldered

There is no web/CLI path from the stock firmware: the first install needs the
U-Boot console.

## 1. Boot the initramfs (nothing is written)

1. Power on, press **Esc** to stop autoboot (prompt `RTL9300#`).
2. `setenv ipaddr <free IP>` / `setenv serverip <TFTP server>` — do not
   `saveenv` (the default ipaddr is 192.168.1.1 and may collide with your router).
3. `rtk network on`, then `ping <TFTP server>` until it is alive.
4. `tftpboot 0x83000000 openwrt-...-initramfs-kernel.bin` then `bootm 0x83000000`.

Keep every load address below **0x84000000**; U-Boot lives just below it and
hangs if it is overwritten.

The images on the Releases page come up as **192.168.10.12/24** (the address printed on
the label) with no DHCP/DNS server (the realtek target ships without dnsmasq;
`apk add dnsmasq` if you need one). An image built from plain OpenWrt sources
uses 192.168.1.1 instead.

## 2. Back up the flash (do not skip)

From the initramfs: `cat /dev/mtdN > /tmp/mtdN.bin` for every partition in
`/proc/mtd` and copy them off the switch (scp). At minimum keep `u-boot-env`
(BDINFO), `jffs2` (JFFS2_LOG, holds the factory MAC) and `firmware`
(RUNTIME1, the stock firmware).

## 3. Install

Either

- from the initramfs: copy the sysupgrade image and run `sysupgrade -n <image>`, or
- from U-Boot: `tftpboot 0x81000000 <sysupgrade image>`, `sf probe 0`,
  `sf erase 0x600000 0xd00000`, `sf write 0x81000000 0x600000 <size in hex>`.

Then, **once**, make U-Boot initialise the switch before booting (from U-Boot):

    setenv bootcmd 'rtk network on; boota'
    saveenv

or from OpenWrt: `fw_setenv bootcmd 'rtk network on; boota'`.
Without it, after a cold boot `reboot` hangs at "Restarting system" and the fan
controller is not configured.

## 4. MAC address (per unit, optional)

U-Boot only holds the placeholder `00:e0:4c:00:00:00`, so OpenWrt picks a random
locally administered MAC. The real one is in the stock `factoryData` file:

    cat /dev/mtd4 > /tmp/jffs2_log.bin        # on OpenWrt ("jffs2" partition)
    python3 tools/get-stock-mac.py jffs2_log.bin    # on a PC
    fw_setenv ethaddr <mac>                    # on OpenWrt
    rm /etc/board-base.json; board_detect      # regenerate per-port MACs
    # and update network.*.macaddr in /etc/config/network (or reset the config)
    reboot

Port MACs are derived from it: lan1 = the real MAC, lan2..lan8 = +1..+7 with the
locally administered bit set.

## Revert to stock

From U-Boot: load the RUNTIME1 backup to 0x81000000,
`sf erase 0x600000 0xd00000`, `sf write 0x81000000 0x600000 0xd00000`, and
restore `bootcmd=boota` (`setenv` + `saveenv`, or write back the BDINFO backup
to 0x140000). Tested.

## Known limitations

- SFP: no MOD-DEF0/LOS signals are used (presence is polled over I2C, as the
  stock firmware does). TX_DISABLE works (GPIO 20-23).
- Do not mount the stock JFFS2_LOG partition (`jffs2`, mtd4) read-write. It
  holds the factory MAC and uses 4 KiB erase blocks; OpenWrt sees 64 KiB blocks,
  thinks the partition is empty and could overwrite it (see docs/notes.md).
- Not tested: 2.5G/5G/10G copper links, 10G SFP+ modules.
