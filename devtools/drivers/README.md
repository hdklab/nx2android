# Drivers

Vulkan driver libraries a port can carry. A port packs one with `--vulkan-driver <lib.so>`: the APK then holds it under a `lib*.so` name beside libadrenotools, `env.txt` names it (`DM_VK_DRIVER`), and the app loads it through adrenotools instead of the device's own driver, falling back to the device's driver when it does not load. A port made without `--vulkan-driver` has no libadrenotools: `python -m porter driver` refuses it until a port packs one.

## What sits where

| Folder | Holds | Committed |
|---|---|---|
| `devtools/drivers/<name>/` | a driver kept in the repository, with its release's `meta.json` and its row below | yes |
| `devtools/drivers/devices.tsv` | the Android phones each driver is for (see [The phones](#the-phones)) | yes |
| `tools/` | the NDK, the .NET SDK, platform-tools, `prod.keys`, the APK signing key (`python -m porter tools --download`) | no (git-ignored) |
| `.gamedump/<App>/` | a game's dump and the port made from it | no (git-ignored) |
| `devtools/device.json` | the device the `devtools/` scripts use | no (git-ignored) |

The drivers folder is `devtools/drivers` in a checkout and `drivers/` beside the player's bundle (`packaging/build_bundle.py` copies it there, so the app's Port tab lists them); `tools/drivers` beside a bundle, and `python -m porter config drivers <folder>`, add more.

## The drivers

| Folder | GPU | Library | Version | Made by |
|---|---|---|---|---|
| `turnip-a8xx/` | Adreno 810 / 812 / 825 / 829 / 830 / 840 (Snapdragon 8 Elite) | `libvulkan_freedreno.so`, aarch64, Vulkan 1.4.368 | Banners-Turnip `v27.0.0-20261206` (A8xx, Mesa `main` `5d89e5e` plus that release's patches) | [The412Banner/Banners-Turnip](https://github.com/The412Banner/Banners-Turnip/releases/tag/v27.0.0-20261206) |

`turnip-a8xx/` is here because the Adreno 830 on Android 16 draws some battle scenes of Fire Emblem Engage black with the device's own driver `512.800.73`, and draws them with this one (the game's page, [`nxnative/dm/games/0100A6301214E000/README.md`](../../nxnative/dm/games/0100A6301214E000/README.md), records the test). A port that loads it writes `Turnip Adreno (TM) 830, Vulkan 1.4, driver 0x6863063` to its log.

### Files

| File | Size | SHA-256 |
|---|---|---|
| `turnip-a8xx/libvulkan_freedreno.so` | 8.2 MB | `52983f2dce0986fc2a7d153d82f5c62430a495492178ca1d0a78a4d293ee35d6` |
| `turnip-a8xx/meta.json` | 450 B | the release's own, unedited |

Taken from `Turnip-v27.0.0-20261206-A8xx.zip` (SHA-256 `3b35f187cea9858dd97134d075af4b512d4d352d07b376ddb8304592f916e5f1`).

## The phones

`devices.tsv` names the Android phones each driver is for: one phone per row, tab-separated, `#` and blank lines skipped.

| Column | Example | |
|---|---|---|
| Phone | `iQOO 13` | what the Port tab's driver list shows |
| GPU | `Adreno 830` | the phone's GPU, for a reader picking a driver |
| Driver | `turnip-a8xx` | the folder above; a driver with no row still lists, by its name |
| Note | `tested 2026-12-07` | free text, may be empty |

`python -m porter drivers` prints every driver with its phones, GPU and note, and the Port tab's **Vulkan driver** list shows them as `Turnip v27.0.0-20261206-A8xx — iQOO 13, …`, so a port is picked by phone rather than by a path. **Browse…** takes any other `.so`, and **the device's own** packs none. Nothing is chosen automatically: a phone listed under two drivers shows under each.

Adding a phone to a driver is one row in that file; a driver for other hardware is a new folder here with its library, its `meta.json` and its rows in `devices.tsv`.

## Using one

```
python -m porter drivers
python -m porter port "<game folder>" --vulkan-driver turnip-a8xx
python -m porter port "<game folder>" --vulkan-driver devtools/drivers/turnip-a8xx/libvulkan_freedreno.so
```

Another driver for a port already on the device, without the game's files:

```
python -m porter driver turnip-a8xx --package org.nx2a.t0100a6301214e000
python -m porter driver --system --package org.nx2a.t0100a6301214e000
```

## Provenance and license

Banners-Turnip builds these from Mesa's `main` plus community patches; Mesa and Freedreno are MIT, and some of those patches come from GPL-3.0 projects (the release's `SOURCE` lists them). The library is kept here for the owner's own ports: it is not covered by this repository's MIT license.
