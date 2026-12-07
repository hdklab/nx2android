<!-- game facts: made by docs/gen_tables.py from android.tsv; edit android.tsv, not this block -->
# Fire Emblem Engage

![Fire Emblem Engage](../../../../docs/images/fire-emblem-engage.jpg)

| | |
|---|---|
| Status | **playable** |
| Title ID | `0100A6301214E000` |
| Tested with nx2android | `v0.4.0` |
| Tested build and device | v327680 AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) |
| App package | `org.nx2a.t0100a6301214e000` |

Read the profile's porting log in the comment header of [`android.tsv`](android.tsv). Back to the [games list](../../../../README.md#games).
<!-- end of the game facts -->

## Game version

- Update 2.0.0.
- The profile was checked with `v327680` (the `tested` row of android.tsv).

## Frame rate

- 60 fps (30 on Switch).

## Tested devices

| Device | GPU | Vulkan driver | Game version | nx2android | Result |
|---|---|---|---|---|---|
| AYN Thor (Snapdragon 8 Gen 2, Adreno 740, Android 13) | Adreno 740 | Turnip | 2.0.0 (v327680) | `v0.4.0` | playable |
| iQOO 13 (Snapdragon 8 Elite, Adreno 830, Android 16) | Adreno 830 | the device's 512.800.73 | 2.0.0 (build E7E1382D5EB931B0) | `v0.4.0` | some battle scenes draw black |
| iQOO 13 (Snapdragon 8 Elite, Adreno 830, Android 16) | Adreno 830 | Turnip v27.0.0-20261206 (A8xx, Vulkan 1.4.368) | 2.0.0 (build E7E1382D5EB931B0) | `v0.4.0` | playable: those battle scenes draw |

Tested on the AYN Thor (Adreno 740) with a Turnip Vulkan driver; Qualcomm's own driver mis-draws Engage Attacks (#122). On the iQOO 13 the same ROM with the device's driver draws some battle scenes black, and with Turnip they draw; the port shows Turnip Adreno (TM) 830, Vulkan 1.4.368, driver 26.99.99 in its log.

## Options

- Tested with the Turnip Vulkan driver: port with it (`--vulkan-driver`).

## Quirks and known issues

- The iQOO 13 rows are a derived profile: the XCI holds the base game, the update and two DLC in one file, so porter packed `v0` and the `main` build is E7E1382D5EB931B0, not the tested 8c08b971. The profile's `set_vSyncCount` patch is not registered for that build, and FPSLocker-Warehouse has no config for it, so `--fps60` adds nothing and the game runs at 30 fps. Supply the base game and the update as separate files to port the build the profile registers.
- Battle scenes on the iQOO 13's own driver (Android 16, 512.800.73) draw black; Turnip v27.0.0-20261206 (A8xx) draws them, and that build is kept in [`devtools/drivers/turnip-a8xx`](../../../../devtools/drivers/README.md). Switching back to the device's driver needs a port.
