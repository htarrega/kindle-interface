# Kindle interface

Turns the Kindle into just your library: no Home, no store, no bottom bar. Amazon's reader is left alone.

**Only for the Kindle Paperwhite 5 on firmware 5.19.2 with root access.** On any other version the scripts stop without changing anything.

## Status

| Feature | Status |
|---|---|
| Starts in the library, without Home, store or bottom bar | Confirmed on the Kindle |
| The reader still works | Confirmed on the Kindle |
| Read / Unread buttons always visible, the active one filled | Confirmed on the Kindle |
| Covers without the three dots or the downloaded mark (long press opens the menu) | Confirmed on the Kindle |
| A cover image for one collection (optional) | Confirmed on the Kindle |
| One-boot trial | Confirmed on the Kindle |
| "All" button that clears the filters | Simulated, not confirmed on the Kindle |
| Keep, remove, emergency switch and updating over a kept version | Confirmed in the simulator only |
| Delete on-device documents without confirmation | Included, not confirmed on the Kindle |

> **Warning:** with this patch, "Permanently delete" may delete without asking.

The on-device checks used the same patches and boot logic under earlier script names. The scripts as named here have only been run in the simulator.

The first commit is the original interface, unchanged. Each later commit adds to it.

## How it works

An upstart job mounts (`mount --bind`) a patched copy of the home app just before it starts. The original file is never modified.

Do not swap the app with `initctl restart kppmainapp`: the app manager can lose the request to show it, which leaves a blank screen. That is why every change goes through a reboot.

## Build

This repository contains no Amazon code. You need `/app/KPPMainApp/js/KPPMainApp.js.hbc` from your own Kindle.

```sh
python3.13 -m venv venv && venv/bin/pip install -r requirements.txt
./build.sh KPPMainApp.original.hbc KPPMainApp.js.hbc venv/bin/python
bash tests/simulator.sh KPPMainApp.original.hbc KPPMainApp.js.hbc
```

`build.sh` checks that the input is the 5.19.2 app and that the result is identical to the tested one.

### A cover for a collection

Amazon draws collections as grey boxes. To give one an image, copy a 333x500 JPEG to the Kindle and build with its path and the collection's id (`p_uuid` in `/var/local/cc.db`):

```sh
COVER_UUID=<collection id> COVER_IMAGE=/mnt/us/system/thumbnails/thumbnail_my_folder.jpg ./build.sh ...
```

The result has its own hash: put the one `build.sh` prints in `PATCHED`, in `kindle/interface.sh`. If the collection is missing from the library, check that its `p_isArchived` is 0.

## Install

1. Back up the Kindle.
2. Over USB, copy `KPPMainApp.js.hbc`, `kindle/interface.sh` and `kindle/kindle-interface.conf` to `kindle-interface/`.
3. Copy `kindle/interface-try.sh` and `kindle/interface-remove.sh` to `documents/`. You need a launcher that runs library `.sh` files as root.
4. Tap "Interface - Try or keep". The Kindle restarts with the patch **for that boot only**.
5. If all is well, tap it again to keep it.

## Going back

- If you have not kept it: restart.
- "Interface - Remove" disables the patch and restarts.
- In an emergency, create a file named `NO_KINDLE_INTERFACE` in the USB root and restart.
- If the app starts more than 4 times without a Kindle restart, the patch disables itself.

`/etc/upstart/kindle-interface.conf` stays installed. It does nothing while the patch is disabled.

## Credits

- [KPP_Patch](https://github.com/KindleModding/KPP_Patch) by Sighery and notmarek (MIT): library for patching the app.
- [kindle-kt4-patches](https://github.com/Iceman253/kindle-kt4-patches) by Iceman253 (MIT): `hbcgrow.py` and the basis of patches 1 and 2.
- [Home Clean](https://github.com/Kurut1su/kindle-home-clean) by Kurut1su (MIT): the idea of mounting the patch at boot and the repeated-start guard.

Their licenses are in `licenses/`. Unofficial project, not affiliated with Amazon.
