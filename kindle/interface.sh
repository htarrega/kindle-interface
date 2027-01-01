#!/bin/sh
# Kindle interface: mounts the patched home app BEFORE it starts.
# The original app is never modified. Usage: interface.sh try|remove|mount
# mode: "once" = next boot only; "always" = every boot; no file = original app.
R=${R:-}
T=$R/app/KPPMainApp/js/KPPMainApp.js.hbc
U=$R/mnt/us/kindle-interface
V=$R/var/local/kindle-interface
P=$V/KPPMainApp.js.hbc
MODE=$V/mode
COUNT=$R/tmp/kindle-interface.starts
JOB=$R/etc/upstart/kindle-interface.conf
LOG=$V/interface.log
FB=$R/mnt/us/extensions/custom-screensaver/bin/fbink_hf
ORIG=789c66aaeb37550042ca59e055a6d3ef2e849a49a31b017afcaaf9d93d8d8c48
PATCHED=e714181ad8a39f37fd95dcde50cc43f39631d8935cd22dccd6b926dd3eee5141

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }
say() { log "$1"; [ -x "$FB" ] && "$FB" -q -c -m -M -S 4 "$1" >/dev/null 2>&1; }
sha() { sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
mounted() { grep -q " $T " "${MOUNTS:-/proc/mounts}"; }
copy_log() { [ -d "$U" ] && cp "$LOG" "$U/interface.log" 2>/dev/null; sync; }
finish() { say "$1"; copy_log; sleep "${WAIT:-5}"; DISPLAY=:0 xrefresh >/dev/null 2>&1; exit "${2:-1}"; }
restart() { say "$1"; copy_log; sleep "${WAIT:-5}"; reboot; exit 0; }

# Called by upstart before every app start. It must always succeed.
do_mount() {
    n=$(cat "$COUNT" 2>/dev/null); n=$((${n:-0} + 1)); echo "$n" > "$COUNT"
    m=$(cat "$MODE" 2>/dev/null)
    if [ -e "$R/mnt/us/NO_KINDLE_INTERFACE" ] || [ "$n" -gt 4 ]; then
        [ -n "$m" ] && { rm -f "$MODE"; log "disabled (starts: $n)"; }
        mounted && { umount "$T" || umount -l "$T"; }
        return 0
    fi
    mounted && return 0
    [ "$m" = once ] || [ "$m" = always ] || return 0
    # Spent before mounting: if anything hangs, the next reboot is the original app.
    [ "$m" = once ] && { rm -f "$MODE"; sync; }
    if [ "$(sha "$T")" != "$ORIG" ] || [ "$(sha "$P")" != "$PATCHED" ]; then
        rm -f "$MODE"; log "files do not match; not mounting"; return 0
    fi
    mount --bind "$P" "$T" && log "mounted ($m)" || log "mount failed"
    return 0
}

install_job() {
    cmp -s "$U/kindle-interface.conf" "$JOB" && return 0
    grep -q androidboot.veritymode "${CMDLINE:-/proc/cmdline}" && return 1
    trap 'rm -f "$JOB.new"; sync; mntroot ro >/dev/null 2>&1' EXIT
    trap 'exit 1' HUP INT TERM
    mntroot rw >> "$LOG" 2>&1
    cp "$U/kindle-interface.conf" "$JOB.new" && cmp -s "$U/kindle-interface.conf" "$JOB.new" &&
        chmod 0664 "$JOB.new" && mv -f "$JOB.new" "$JOB"; rc=$?
    rm -f "$JOB.new"; sync; mntroot ro >> "$LOG" 2>&1
    trap - EXIT HUP INT TERM
    return $rc
}

try_it() {
    mkdir -p "$V" || exit 1
    if mounted && [ "$(sha "$T")" = "$PATCHED" ]; then
        echo always > "$MODE" && finish "Kindle interface KEPT" 0
        finish "Could not keep it"
    fi
    say "Preparing Kindle interface"
    # With an older patch mounted, $T is not the original; do_mount checks it on the next boot.
    mounted || [ "$(sha "$T")" = "$ORIG" ] || finish "Other version. No changes"
    if [ "$(sha "$P")" != "$PATCHED" ]; then
        cp "$U/KPPMainApp.js.hbc" "$P.new" && [ "$(sha "$P.new")" = "$PATCHED" ] &&
            chmod 644 "$P.new" && mv -f "$P.new" "$P" ||
            { rm -f "$P.new"; finish "Bad copy. No changes"; }
    fi
    cp "$U/interface.sh" "$V/interface.sh.new" && cmp -s "$U/interface.sh" "$V/interface.sh.new" &&
        mv -f "$V/interface.sh.new" "$V/interface.sh" || finish "Could not install"
    install_job || finish "Could not install boot job"
    echo once > "$MODE" || finish "Could not enable"
    restart "Restarting with the new interface"
}

remove() {
    rm -f "$MODE"
    [ -e "$MODE" ] && finish "Could not remove"
    mounted || finish "Already removed" 0
    restart "Restarting with the original app"
}

case "$1" in
    mount) do_mount; exit 0 ;;
    try) try_it ;;
    remove) remove ;;
    *) echo "usage: $0 try|remove|mount"; exit 2 ;;
esac
