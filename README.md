# OpenWrt for XikeStor SKS8300-4X4T

Unofficial OpenWrt support for the **XikeStor SKS8300-4X4T**
(RTL9303, 4x SFP+ + 4x 10GBASE-T RTL8261BE, 512 MiB RAM, 32 MiB SPI-NOR).

Status: working on one unit (HW V1.0, stock firmware R0003). Not merged upstream.

## What works

- All 8 ports (SFP+ 1-4 on SerDes 2-5, copper 5-8 on RTL8261BE / SerDes 6-9)
- SFP modules: EEPROM on SoC I2C SDA0-SDA3, **TX_DISABLE on SoC GPIO 20-23**
  (no MOD-DEF0/LOS lines; presence is polled over I2C, like the stock firmware)
- Port LEDs (green = 10G, amber = 10M-5G), reset button (GPIO 1)
- LM75-compatible temperature sensor (SDA0 0x4c), SensyLink CTF2302 fan
  controller (SDA0 0x6a, needs the driver from openwrt PR #26852)
- `reboot`, `sysupgrade`, flashing from U-Boot, reverting to stock

Not tested: 2.5G/5G/10G copper links, 10G SFP+ optics.

## Contents

| Path | What |
| --- | --- |
| `patches/0001-realtek-add-support-for-XikeStor-SKS8300-4X4T.patch` | The device support patch against OpenWrt main `9f5cd5e03c` (dts, image definition, MAC handling in `02_network`) |
| `dts/rtl9303_xikestor_sks8300-4x4t.dts` | The dts from the patch |
| `INSTALL.md` | Installation, backup, MAC address, reverting to stock |
| `tools/get-stock-mac.py` | Extract the unit's factory MAC from a dump of the stock JFFS2_LOG partition |
| `docs/notes.md` | Hardware notes and findings from the stock firmware |

Prebuilt images are attached to the GitHub Releases (OpenWrt main `9f5cd5e03c` + PR #26852 + this patch, with SHA256SUMS). They come up as **192.168.10.12/24** (the address on the label) instead of OpenWrt's usual 192.168.1.1; that default is not part of the patch.

## Building

1. Check out OpenWrt main at `9f5cd5e03c` (newer may work).
2. Apply openwrt PR #26852 (CTF230x hwmon driver, by ren-e).
3. `git am patches/0001-*.patch`
4. `make menuconfig` → Target `realtek` / `rtl930x` / `XikeStor SKS8300-4X4T`, then `make`.

## Important

- After installing, U-Boot must run `rtk network on` before booting
  (`fw_setenv bootcmd 'rtk network on; boota'`). Without it, a cold boot cannot
  `reboot` and the fan stays off. See `INSTALL.md` and `docs/notes.md`.
- Always back up the whole flash before writing anything.

## License

The patch and the OpenWrt images are GPL-2.0, like OpenWrt. `tools/` is MIT.
No vendor firmware or code is included in this repository.
