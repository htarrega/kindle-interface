#!/bin/bash
# Simulated Kindle. Each "boot" unmounts, empties /tmp and calls mount.
# Do not run with "busybox sh": it runs its built-in (real) reboot and mount instead of the fake ones.
D=$(cd "$(dirname "$0")" && pwd); K=$D/../kindle; ORIGINAL=${1:?usage: simulator.sh ORIGINAL.hbc PATCHED.hbc}; PATCHED=${2:?missing PATCHED.hbc}; SH=sh; bad=0
setup() { X=$(mktemp -d); export R=$X MOUNTS=$X/mounts CMDLINE=$X/cmdline WAIT=0
 mkdir -p $X/{bin,tmp,etc/upstart,mnt/us/kindle-interface,var/local,app/KPPMainApp/js}
 cp "$ORIGINAL" $X/app/KPPMainApp/js/KPPMainApp.js.hbc; cp "$PATCHED" $X/mnt/us/kindle-interface/KPPMainApp.js.hbc
 cp $K/interface.sh $K/kindle-interface.conf $X/mnt/us/kindle-interface/; : > $MOUNTS; : > $CMDLINE
 mkdir $X/original; cp $X/app/KPPMainApp/js/KPPMainApp.js.hbc $X/original/
 printf '#!/bin/sh\necho "x $3 y" > %s; cp "$2" "$3"\n' $MOUNTS > $X/bin/mount; printf '#!/bin/sh\n: > %s; cp %s/original/* "$1"\n' $MOUNTS $X > $X/bin/umount
 printf '#!/bin/sh\necho r >> %s/reboots\n' $X > $X/bin/reboot; printf '#!/bin/sh\necho $1 > %s/root\n' $X > $X/bin/mntroot; printf '#!/bin/sh\n' > $X/bin/xrefresh
 chmod +x $X/bin/*; PATH=$X/bin:$P0; }
P0=$PATH
boot() { : > $MOUNTS; cp $X/original/* $X/app/KPPMainApp/js/; rm -f $X/tmp/*; app; }
app() { [ -f $X/etc/upstart/kindle-interface.conf ] && $SH $X/var/local/kindle-interface/interface.sh mount; }
us() { $SH $X/mnt/us/kindle-interface/interface.sh $1 >/dev/null; }
is() { [ "$(wc -l < $MOUNTS)" = "$2" ] && echo "ok   $1" || { echo "FAIL $1"; cat $X/var/local/kindle-interface/interface.log; bad=1; }; }
cleanup() { rm -rf "$X"; }
setup; us try; is "try does not mount live" 0; [ "$(cat $X/root)" = ro ] || { echo "FAIL root left rw"; bad=1; }
boot; is "1st boot: patched" 1; app; is "app restarts by itself: still patched" 1; boot; is "2nd boot, not kept: original" 0; cleanup
setup; us try; boot; us try; boot; is "kept 1" 1; boot; is "kept 2" 1; us remove; boot; is "removed: original" 0; cleanup
setup; us try; boot; us try; touch $X/mnt/us/NO_KINDLE_INTERFACE; boot; is "NO_KINDLE_INTERFACE: original" 0; rm $X/mnt/us/NO_KINDLE_INTERFACE; boot; is "NO_KINDLE_INTERFACE disables it for good" 0; cleanup
setup; us try; boot; us try; boot; app; app; app; app; is "5 crashes: original" 0; boot; is "after crashes, still original" 0; cleanup
setup; echo x >> $X/mnt/us/kindle-interface/KPPMainApp.js.hbc; us try; boot; is "corrupt patch: nothing" 0; [ -e $X/reboots ] && { echo "FAIL rebooted"; bad=1; }; cleanup
setup; echo x | tee -a $X/original/* >> $X/app/KPPMainApp/js/KPPMainApp.js.hbc; us try; boot; is "other firmware: nothing" 0; cleanup
setup; us try; boot; us try; echo x | tee -a $X/original/* >> $X/app/KPPMainApp/js/KPPMainApp.js.hbc; boot; is "firmware changes while kept: original" 0; cleanup
setup; echo androidboot.veritymode=x > $CMDLINE; us try; boot; is "verified boot: nothing" 0; cleanup
setup; us try; boot; us try; echo older | tee $X/var/local/kindle-interface/KPPMainApp.js.hbc > $X/app/KPPMainApp/js/KPPMainApp.js.hbc; us try; [ "$(cat $X/var/local/kindle-interface/mode)" = once ] && echo "ok   a new version over a kept one is a one-boot trial" || { echo "FAIL update"; bad=1; }; boot; is "updated: patched" 1; boot; is "updated, not kept: original" 0; cleanup
exit $bad
