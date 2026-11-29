# Hardware notes (SKS8300-4X4T, HW V1.0, stock R0003)

## Stock boot loader and flash

- U-Boot `2011.12.(3.6_CURRENT)`, boardmodel `RTL9303_4XGE_4x8261BE`.
  Press **Esc** to stop autoboot. The network is off until `rtk network on`.
- Default U-Boot env: `ipaddr=192.168.1.1`, `ethaddr=00:E0:4C:00:00:00` (placeholder).
- U-Boot relocates itself just below `0x84000000`; loading anything there hangs it.

| Stock name | Offset | Size | OpenWrt |
| --- | --- | --- | --- |
| LOADER | 0x000000 | 0x140000 | u-boot |
| BDINFO | 0x140000 | 0x010000 | u-boot-env |
| SYSINFO | 0x150000 | 0x010000 | u-boot-env2 |
| JFFS2_CFG | 0x160000 | 0x0a0000 | jffs |
| JFFS2_LOG | 0x200000 | 0x400000 | jffs2 |
| RUNTIME1 | 0x600000 | 0xd00000 | firmware (16 byte header + uImage, ih_magic 0x93000000) |
| RUNTIME2 | 0x1300000 | 0xd00000 | runtime2 (empty) |

Same layout as the SKS8300-12X V2.

## Port mapping

| Front | Type | Switch port | SerDes | Other |
| --- | --- | --- | --- | --- |
| 1-4 | SFP+ | 0 / 8 / 16 / 20 | 2-5 | EEPROM on SDA0-SDA3, TX_DISABLE GPIO 20-23 |
| 5-8 | 10GBASE-T | 24 / 25 / 26 / 27 | 6-9 | RTL8261BE, MDIO bus 0 addr 0-3 |

## Findings from the stock firmware (R0003)

- The stock firmware identifies this model as productId 17.
- For this model it configures SoC GPIO 20-23 as outputs, low (SFP TX enabled).
  Verified on hardware: driving each line high resets the PHY inside the
  matching copper SFP module (ports 1-4 in order).
- Module presence: the stock firmware also just tries to read the EEPROM
  (`smdSDKPortSfpExist` -> `rtk_port_sfp_read`). Its only GPIO reads are for the
  reset button; nothing reads a MOD-DEF0 or LOS signal. Whether such signals are
  wired to one of the unused SoC GPIOs (0, 2-19) has not been tested.
- Temperature sensor at 0x4c (LM75 defaults: Thyst 75 C, Tos 80 C).
- Fan (CTF2302 at 0x6a): this firmware writes
  `0x11=0x5555, 0x48=0x1e05, 0x4c=0x8855, 0x4d=0x0011, 0x4e=0x3210, 0x10=0x0006`.
  The public V1.04.Bxx firmware for SKS8310-8X/8T/12E2T2X uses a different code
  path with `0x4e=0x0000, 0x48=0x1e04, 0x40=0x006e, 0x10=0x0004`
  (the values used by PR #26852). `patches/0003` makes the driver use the
  R0003 sequence on this board; the fan runs at about 2970 rpm in automatic
  mode with it.
- Factory MAC: file `factoryData` (offset 0x80) inside the JFFS2_LOG partition
  (zlib-compressed JFFS2 node). See `tools/get-stock-mac.py`.

## Stock JFFS2_LOG looks empty in OpenWrt

The stock firmware writes this partition with **4 KiB** erase blocks (there is a
clean marker every 4 KiB). OpenWrt's SPI-NOR has 64 KiB erase blocks. When the
kernel finds a clean marker followed by empty flash at the start of a 64 KiB
block, it treats the whole block as free and skips it. The stock files live at
0x3fe000 (inside the last 64 KiB block), so a mount shows an empty directory.
The nodes themselves are valid (CRCs check out).

Consequence: never mount it read-write in OpenWrt; the kernel may write over the
"free" block and destroy the factory MAC. Read it raw (`/dev/mtd4`) instead.

## Why `rtk network on` is needed

- Without it, after a cold boot `reboot` hangs at "Restarting system".
- The fan stays at 0 rpm in automatic mode even with the CTF2302 driver loaded.
  Full speed (`0x11=0xffff`) works. All CTF2302 configuration registers
  (0x06-0x7f) are identical with and without `rtk network on`; only the
  readings 0x03/0x04 differed (about 0.5 C before, about 28 C after).
- Correction: 0x03/0x04 are not the input of the fan curve. With config
  `0x10=0x0006` (stock value for this model) they read about 0.5 C while the
  fan runs normally; with `0x10=0x0004` they read about 28 C. Writes to 0x03 do
  not stick. Why the fan stays off after a cold boot without `rtk network on`
  is therefore not known; setting `bootcmd` avoids it.
