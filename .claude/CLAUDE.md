# Guide for agents

Read `README.md` first: what this does, supported version, install and rollback. Speak the user's language, in short steps: what to tap on the Kindle and what to report back.

## Before anything else

1. Confirm model and firmware: **Paperwhite 5 on 5.19.2 only**, with root. On anything else, do not force the hashes in `kindle/interface.sh`: the patch has to be adapted and tested again.
2. Check that a backup of the Kindle exists. If not, make one first.
3. You need `/app/KPPMainApp/js/KPPMainApp.js.hbc` from the user's Kindle. Do not look for it online.
4. You need a launcher that runs `.sh` files in `documents/` as root (`# Name:` and `# Author:` headers).

## Install

1. Create the environment and run `build.sh` and `tests/simulator.sh` as the README says. Both must pass.
2. With the Kindle on USB, copy the files, `sync`, and compare them with `cmp`.
3. Warn the user that deleting documents may not ask for confirmation.
4. Ask them to eject the Kindle and tap "Interface - Try or keep". The patch lasts one boot.
5. Only if they see their library and can open a book, have them tap it again to keep it.

Log: `/var/local/kindle-interface/interface.log`, copied to `kindle-interface/interface.log` on USB on try, keep and remove.

## Rules

- **Never use `initctl restart kppmainapp`.** It leaves a blank screen: the app manager sends the show request to the dying process. Always change through a reboot.
- Do not modify `/app`. The patch is mounted on top.
- A live process does not prove there is a picture: ask the user what they see.
- Do not run the simulator with `busybox sh`: it would use the real `reboot` and `mount`.
- Never commit Amazon's app (original or patched), databases, logs, covers or book names.
- Keep `licenses/` and the credits.

## Map

- `build.sh`: chains the patches and requires the exact result.
- `patches/1_library_only.py`: starts in the library; no bottom bar, store button or collection popup.
- `patches/2_store_gap.py`: the search bar takes the store button's space.
- `patches/3_design.py`: clean covers; Read / Unread always in the header.
- `patches/4_all_button.py`: "All" button in the header.
- `patches/5_folder_cover.py`: optional cover for one collection.
- `patches/hbcedit.py`: editing helpers shared by 3, 4 and 5.
- `patches/6_delete_without_asking.py`: must run last; skips the delete confirmation and appends the final SHA-1 footer.
- `patches/hbcgrow.py`: inserts Hermes v84 instructions and relocates the function.
- `kindle/interface.sh`: engine; `ORIG` and `PATCHED` are the accepted hashes.

If you change a patch, the result gets a new hash: update `PATCHED` only to test it in one-boot mode, and call the feature done when the user confirms it on their Kindle.
