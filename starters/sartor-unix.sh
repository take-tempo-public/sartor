#!/bin/sh
# Sartor for macOS and Linux: gets what is missing, starts Sartor and opens the browser.
# What it does, step by step: docs/dev/starters.md. That page is the contract; change it first.
#
# For any POSIX sh: bash 3.2 on macOS, dash on Debian and Ubuntu, busybox on Alpine. So there is no
# `local`: a name set in a function is set everywhere, until the command's own subshell ends.
# Everything is a function until the last line, so a download cut short does nothing.
set -u

# The one line a release changes. It is also the image's tag.
VERSION='1.0.9'

REPOSITORY='ghcr.io/take-tempo-public/sartor'
DOWNLOAD_PAGE='https://github.com/containers/podman/releases/latest'
INSTALL_PAGE='https://podman.io/docs/installation'
FIRST_PORT=5000
LAST_PORT=65535
MORE_PORTS=20
CR=$(printf '\r')

# The page's messages: exit code (0 where the starter goes on), then the words.
message() {
    case $1 in
    floor) CODE=10 WORDS='Sartor needs {floor} or newer. This computer has {found}.' ;;
    engine-ask) CODE=0 WORDS='Sartor runs inside Podman, a free program that is not on this computer yet. Get it now? (y/n)' ;;
    engine-none) CODE=11 WORDS='Sartor cannot run without Podman. Start this again when you want to install it.' ;;
    engine-page) CODE=11 WORDS='The Podman download page is open in your browser. Download {asset}, install it, close this window, then start Sartor again.' ;;
    engine-page-other) CODE=11 WORDS='The Podman install page is open in your browser. Install Podman for your system, close this window, then start Sartor again.' ;;
    engine-old) CODE=11 WORDS='Podman no longer makes a version for {found}, so Sartor cannot install it here. If you already have Podman or Docker, start it and try again.' ;;
    engine-failed) CODE=11 WORDS='Podman did not install: {detail}' ;;
    engine-down) CODE=12 WORDS='{engine} is installed but does not answer: {detail}' ;;
    machine-new) CODE=0 WORDS='Setting up Podman for the first time. This downloads a few files and can take several minutes.' ;;
    machine-up) CODE=0 WORDS='Starting Podman.' ;;
    foreign) CODE=14 WORDS='Another container named sartor is already here, and this starter did not make it. Rename or remove it, then start Sartor again.' ;;
    image-get) CODE=0 WORDS='Downloading Sartor {version}. This can take several minutes.' ;;
    image-failed) CODE=15 WORDS='Sartor could not be downloaded: {detail}' ;;
    image-missing) CODE=15 WORDS='The image {image} is not on this computer.' ;;
    volume-failed) CODE=16 WORDS='The place for your data could not be made: {detail}' ;;
    key-ask) CODE=0 WORDS='Paste your Anthropic API key and press Enter. It stays hidden. Press Enter alone to try Sartor without one.' ;;
    key-bad) CODE=17 WORDS='That does not look like an API key. It is one line with no spaces.' ;;
    key-failed) CODE=17 WORDS='The key could not be saved: {detail}' ;;
    key-saved) CODE=0 WORDS='The key is saved on this computer, with your Sartor data.' ;;
    demo) CODE=0 WORDS='Demo mode: the AI answers are examples, and nothing is sent. To use a real key, choose key.' ;;
    port-moved) CODE=0 WORDS='Port {old} is in use by another program, so Sartor uses {port}.' ;;
    port-none) CODE=18 WORDS='No free port was found between {first} and {last}.' ;;
    starting) CODE=0 WORDS='Starting Sartor.' ;;
    start-failed) CODE=19 WORDS='Sartor did not start: {detail}' ;;
    start-slow) CODE=19 WORDS='Sartor started but did not answer within {seconds} seconds.' ;;
    running) CODE=0 WORDS='Sartor is already running at http://localhost:{port}' ;;
    ready) CODE=0 WORDS='Sartor is ready at http://localhost:{port}' ;;
    icon-failed) CODE=0 WORDS='The Sartor icon could not be made: {detail}' ;;
    menu-ask) CODE=0 WORDS='Type {commands}, or press Enter alone to close this window. Closing it does not stop Sartor.' ;;
    stopped) CODE=0 WORDS='Sartor is stopped. Your data is kept.' ;;
    not-running) CODE=0 WORDS='Sartor is not running.' ;;
    update-ask) CODE=0 WORDS='Sartor will change from {old} to {new}. Your data is backed up first. Go on? (y/n)' ;;
    update-no) CODE=20 WORDS='Nothing was changed. The earlier Sartor is not on this computer, so it was not started.' ;;
    backup-start) CODE=0 WORDS='Making a backup. Sartor stops for a moment.' ;;
    backup-done) CODE=0 WORDS='Your backup is {path}. It holds your resume data but not your API key. If this folder is copied to a cloud service, the backup is too.' ;;
    backup-failed) CODE=21 WORDS='The backup was not made: {detail}' ;;
    backup-nothing) CODE=21 WORDS='There is no Sartor data on this computer to back up.' ;;
    restore-ask) CODE=0 WORDS='This replaces all Sartor data on this computer with the backup. A backup of what is here now is made first. Type yes to go on.' ;;
    restore-no) CODE=22 WORDS='Nothing was changed.' ;;
    restore-missing) CODE=22 WORDS='There is no file {path}' ;;
    restore-bad) CODE=22 WORDS='The backup could not be restored: {detail}' ;;
    restore-half) CODE=22 WORDS='The restore stopped partway, so your data here may not be complete: {detail}. Run restore again, with this backup or another: {path}' ;;
    restore-done) CODE=0 WORDS='Your data is restored.' ;;
    restore-key) CODE=0 WORDS='A backup never holds your API key, so please enter it again.' ;;
    *) CODE=1 WORDS=$1 ;;
    esac
}

# --- output and answers

# say <id> [<field> <value>]...   Leaves the message's exit code in CODE.
say() {
    message "$1"
    shift
    while [ $# -ge 2 ]; do
        field="{$1}"
        case $WORDS in
        *"$field"*) WORDS=${WORDS%%"$field"*}$2${WORDS#*"$field"} ;;
        esac
        shift 2
    done
    printf '%s\n' "$WORDS"
}

# The message, then the end of this command, with that message's exit code.
stop_with() {
    say "$@"
    exit "$CODE"
}

# Something the page has no message for.
unforeseen() {
    printf '%s\n' "$1"
    exit 1
}

# One line from the person, or from a pipe, into ANSWER. The end of the input is an empty answer.
read_answer() {
    ANSWER=
    IFS= read -r ANSWER || :
    ANSWER=${ANSWER%"$CR"}
    ANSWER=${ANSWER#"${ANSWER%%[![:space:]]*}"}
    ANSWER=${ANSWER%"${ANSWER##*[![:space:]]}"}
}

read_yes() {
    read_answer
    case $ANSWER in
    [Yy] | [Yy][Ee][Ss]) return 0 ;;
    esac
    return 1
}

# The same, with nothing shown while a person types.
read_hidden() {
    if ! [ -t 0 ]; then
        read_answer
        return
    fi
    shown=$(stty -g)
    # Ctrl+C here must not leave the window without an echo.
    trap 'stty "$shown"; exit 130' HUP INT TERM
    stty -echo
    read_answer
    stty "$shown"
    trap - HUP INT TERM
    printf '\n'
}

open_page() {
    if [ -n "${SARTOR_STARTER_OPEN:-}" ]; then
        printf '%s\n' "$1" >>"$SARTOR_STARTER_OPEN"
        return
    fi
    for opener in open xdg-open; do
        [ "$opener" = open ] && [ "$KIND" != macos ] && continue
        if command -v "$opener" >/dev/null; then
            # In the background and past this window's end: it can be the browser itself.
            nohup "$opener" "$1" >/dev/null 2>&1 </dev/null &
            return
        fi
    done
    printf '%s\n' "$1"
}

# --- this computer

# KIND (macos, or the name Linux gives itself), ARCH (arm64, or anything else) and SYSTEM_VERSION.
find_system() {
    if [ -n "${SARTOR_STARTER_SYSTEM:-}" ]; then
        KIND=${SARTOR_STARTER_SYSTEM%% *}
        SYSTEM_VERSION=${SARTOR_STARTER_SYSTEM#"$KIND"}
        SYSTEM_VERSION=${SYSTEM_VERSION# }
        ARCH=${KIND##*-}
        KIND=${KIND%-*}
        return
    fi
    ARCH=$(uname -m)
    if [ "$(uname -s)" = Darwin ]; then
        KIND=macos
        SYSTEM_VERSION=$(sw_vers -productVersion)
        # A shell that runs translated is told it is on Intel.
        [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ] && ARCH=arm64
        return
    fi
    # The file is written to be read by a shell; a subshell keeps its names out of this one.
    KIND=$( (. /etc/os-release && printf '%s' "${ID:-}") 2>/dev/null) || :
    SYSTEM_VERSION=$( (. /etc/os-release && printf '%s' "${VERSION_ID:-}") 2>/dev/null) || :
}

# at_least <version> <major> <minor>   A system without a number is one between releases: new enough.
at_least() {
    [ -n "$1" ] || return 0
    major=${1%%.*}
    minor=${1#"$major"}
    minor=${minor#.}
    minor=${minor%%.*}
    case $major${minor:=0} in
    *[!0-9]*) return 1 ;;
    esac
    [ "$major" -gt "$2" ] || { [ "$major" -eq "$2" ] && [ "$minor" -ge "$3" ]; }
}

# --- settings

find_home() {
    if [ -n "${SARTOR_STARTER_HOME:-}" ]; then
        HOME_FOLDER=$SARTOR_STARTER_HOME
    elif [ "$KIND" = macos ]; then
        HOME_FOLDER="$HOME/Library/Application Support/Sartor Starter"
    else
        HOME_FOLDER="${XDG_DATA_HOME:-$HOME/.local/share}/sartor-starter"
    fi
    SETTINGS_FILE=$HOME_FOLDER/settings.txt
    COPY=$HOME_FOLDER/sartor-unix.sh
}

# A missing or unreadable value leaves the default.
read_settings() {
    SET_VERSION='' SET_IMAGE='' SET_OVERRIDE='' SET_PORT=$FIRST_PORT SET_MODE=key
    [ -r "$SETTINGS_FILE" ] || return 0
    while IFS= read -r line || [ -n "$line" ]; do
        line=${line%"$CR"}
        value=${line#*=}
        case $value in
        '' | *[[:space:]]*) continue ;;
        esac
        case $line in
        version=*) SET_VERSION=$value ;;
        image=*) SET_IMAGE=$value ;;
        override=*) SET_OVERRIDE=$value ;;
        mode=key | mode=demo) SET_MODE=$value ;;
        port=0* | port=*[!0-9]* | port=??????*) ;;
        port=*) [ "$value" -le "$LAST_PORT" ] && SET_PORT=$value ;;
        esac
    done <"$SETTINGS_FILE"
}

# Whole to a second name, then in place of the first: a stop halfway leaves the old file.
save_settings() {
    mkdir -p "$HOME_FOLDER" || unforeseen "The settings folder could not be made: $HOME_FOLDER"
    {
        [ -z "$SET_VERSION" ] || printf 'version=%s\n' "$SET_VERSION"
        [ -z "$SET_IMAGE" ] || printf 'image=%s\n' "$SET_IMAGE"
        [ -z "$SET_OVERRIDE" ] || printf 'override=%s\n' "$SET_OVERRIDE"
        printf 'port=%s\nmode=%s\n' "$SET_PORT" "$SET_MODE"
    } >"$SETTINGS_FILE.new" && mv -f "$SETTINGS_FILE.new" "$SETTINGS_FILE" ||
        unforeseen "The settings could not be saved in $HOME_FOLDER"
}

# --- the engine

# engine <arguments>   One call: its exit code in STATUS, all it said in OUT. It never reads the
# person's answers, which may be waiting on the same input.
engine() {
    OUT=$("$ENGINE" "$@" 2>&1 </dev/null)
    STATUS=$?
    return $STATUS
}

# engine_in <folder> <arguments>   The same, from inside a folder.
engine_in() {
    folder=$1
    shift
    OUT=$(cd -- "$folder" && "$ENGINE" "$@" 2>&1 </dev/null)
    STATUS=$?
    return $STATUS
}

# The same, where only standard output is an answer.
engine_quiet() {
    OUT=$("$ENGINE" "$@" 2>/dev/null </dev/null)
    STATUS=$?
    return $STATUS
}

# The same, showing each line as it comes, for the calls that take minutes. The exit code comes
# through the pipe as a last line of its own.
engine_shown() {
    mark='sartor-starter-exit-code='
    { OUT=$(engine_with_mark "$@" | show_lines); } 3>&1
    STATUS=${OUT##*"$mark"}
    OUT=${OUT%"$mark"*}
    return "$STATUS"
}

engine_with_mark() {
    "$ENGINE" "$@" 2>&1 </dev/null 3>&-
    printf '\n%s%s\n' "$mark" "$?"
}

# Not written inside the $( ) above: the bash of macOS, 3.2, cannot read a `case` there.
show_lines() {
    while IFS= read -r line; do
        case $line in
        '' | "$mark"*) ;;
        *) printf '%s\n' "$line" >&3 ;;
        esac
        printf '%s\n' "$line"
    done
}

# The engine's own last words into DETAIL. Docker ends an error with a line on how to get help, and
# tar with one that only says that it stops.
last_words() {
    DETAIL=$(printf '%s\n' "$OUT" | LC_ALL=C tr -d '\r' | LC_ALL=C grep -v -e '--help' |
        LC_ALL=C grep -v -E '^tar: (Exiting with failure|Error is not recoverable)' |
        LC_ALL=C grep '[^[:space:]]' | tail -n 1 | LC_ALL=C sed 's/^[[:space:]]*//')
    [ -n "$DETAIL" ] || DETAIL="it gave no reason (exit code $STATUS)"
}

# The engine programs on this computer, in the page's order, into ENGINE_1 and ENGINE_2.
find_engines() {
    ENGINE_1='' ENGINE_2=''
    case ${SARTOR_STARTER_ENGINE:-} in
    none) ;;
    '') search_path ;;
    *) ENGINE_1=$SARTOR_STARTER_ENGINE ;;
    esac
}

search_path() {
    ENGINE_1=$(command -v podman) || :
    ENGINE_2=$(command -v docker) || :
    if [ -z "$ENGINE_1" ]; then
        ENGINE_1=$ENGINE_2 ENGINE_2=''
    fi
}

engine_name() {
    case ${1##*/} in
    docker*) NAME=Docker ;;
    *) NAME=Podman ;;
    esac
}

# Uses the first engine that answers. DOWN is what the first of the others said.
select_engine() {
    DOWN=
    for ENGINE in "$ENGINE_1" "$ENGINE_2"; do
        [ -n "$ENGINE" ] || continue
        engine info && return 0
        if [ -z "$DOWN" ]; then
            last_words
            DOWN=$DETAIL
        fi
    done
    return 1
}

prepare_engine() {
    find_engines
    [ -n "$ENGINE_1" ] || get_engine
    select_engine && return
    ENGINE=$ENGINE_1
    engine_name "$ENGINE"
    # Podman on Linux needs no virtual machine, and Docker's is the person's to start.
    if [ "$NAME" = Docker ] || [ "$KIND" != macos ]; then
        stop_with engine-down engine "$NAME" detail "$DOWN"
    fi
    engine_quiet machine list --format '{{.Name}}' ||
        stop_with engine-down engine "$NAME" detail "$DOWN"
    case $OUT in
    *[![:space:]]*) ;;
    *)
        say machine-new
        if ! engine_shown machine init; then
            last_words
            stop_with engine-down engine "$NAME" detail "$DETAIL"
        fi
        ;;
    esac
    say machine-up
    DETAIL=
    engine_shown machine start || last_words
    engine info && return
    [ -n "$DETAIL" ] || last_words
    stop_with engine-down engine "$NAME" detail "$DETAIL"
}

# No engine here. On Linux the package manager has one; for macOS Podman documents no command that
# runs its installer, so this opens the download page and names the file.
get_engine() {
    [ "$KIND" != macos ] || [ "$ARCH" = arm64 ] ||
        stop_with engine-old found 'a Mac with an Intel processor'
    say engine-ask
    read_yes || stop_with engine-none
    case $KIND in
    macos)
        open_page "$DOWNLOAD_PAGE"
        stop_with engine-page asset podman-installer-macos-arm64.pkg
        ;;
    debian) at_least "$SYSTEM_VERSION" 11 0 && how=apt || how=page ;;
    ubuntu) at_least "$SYSTEM_VERSION" 20 10 && how=apt || how=page ;;
    linuxmint) how=apt ;;
    fedora) how=dnf ;;
    centos) at_least "$SYSTEM_VERSION" 9 0 && how=dnf || how=page ;;
    arch | manjaro) how=pacman ;;
    alpine) how=apk ;;
    opensuse*) how=zypper ;;
    *) how=page ;;
    esac
    case $how in
    apt)
        as_admin apt-get update
        as_admin apt-get -y install podman
        ;;
    dnf) as_admin dnf -y install podman ;;
    pacman) as_admin pacman -S podman ;;
    apk) as_admin apk add podman ;;
    zypper) as_admin zypper install podman ;;
    page)
        open_page "$INSTALL_PAGE"
        stop_with engine-page-other
        ;;
    esac
    search_path
    [ -n "$ENGINE_1" ] || stop_with engine-failed detail 'the podman command is not there'
}

# Runs in this window, not through a pipe: it asks for the password, and some ask before they go on.
as_admin() {
    if [ -n "${SARTOR_STARTER_OPEN:-}" ]; then
        printf '%s\n' "sudo $*" >>"$SARTOR_STARTER_OPEN"
        return
    fi
    printf '%s\n' "sudo $*"
    sudo "$@" 2>&1 || stop_with engine-failed detail "sudo $* ended with exit code $?"
}

# --- our container

# STATE is empty when there is none, else running, exited, created ... Ends the command when a
# container of that name is not ours.
look_at_app() {
    STATE=
    engine_quiet container inspect -f '{{.State.Status}}/{{.Config.Labels}}' sartor || return 0
    case $OUT in
    *app.sartor.starter:1[\ \]]*) STATE=${OUT%%/*} ;;
    *) stop_with foreign ;;
    esac
}

# web <seconds> <address>   What is there, on standard output. No proxy: it may not know this
# computer's own addresses. A desktop Linux can have `wget` and not `curl`.
web() (
    unset http_proxy HTTP_PROXY all_proxy ALL_PROXY
    if command -v curl >/dev/null; then
        exec curl -q -g -s -f --noproxy '*' --connect-timeout 1 -m "$1" "$2" 2>/dev/null
    fi
    exec wget -q -t 1 -T "$1" -O - "$2" 2>/dev/null
)

need_web() {
    command -v curl >/dev/null || command -v wget >/dev/null ||
        unforeseen 'Sartor needs curl or wget to see when it is ready. Install one of them, then start Sartor again.'
}

# Does Sartor answer on this port?
answers() {
    case $(web 2 "http://127.0.0.1:$1/healthz") in
    *'"app":"sartor"'* | *'"app": "sartor"'*) return 0 ;;
    esac
    return 1
}

# Does anything accept a connection there? The browser may try either address for localhost.
port_taken() {
    accepts "http://127.0.0.1:$1/" || accepts "http://[::1]:$1/"
}

accepts() (
    unset http_proxy HTTP_PROXY all_proxy ALL_PROXY
    if command -v curl >/dev/null; then
        # Something on this computer accepts at once, or nothing does. LC_ALL: the point in 0.3.
        connected=$(LC_ALL=C curl -q -g -s --noproxy '*' --connect-timeout 0.3 -m 2 -o /dev/null \
            -w '%{time_connect}' "$1" 2>/dev/null)
        case $? in
        # Nothing there, or a computer without IPv6.
        1 | 3 | 6 | 7) return 1 ;;
        # Out of time: before the connection, or in the wait for an answer?
        28) case $connected in *[1-9]*) return 0 ;; *) return 1 ;; esac ;;
        esac
        return 0
    fi
    # wget has one exit code for all of these, so its words say which.
    if LC_ALL=C wget -t 1 -T 2 -O /dev/null "$1" 2>&1 |
        LC_ALL=C grep -E -i -q "refused|can't connect|cannot assign|unreachable|not supported"; then
        return 1
    fi
    return 0
)

# The first free port from $1 on, up to $2, into PORT.
find_port() {
    PORT=$1
    while [ "$PORT" -le "$2" ]; do
        port_taken "$PORT" || return 0
        PORT=$((PORT + 1))
    done
    stop_with port-none first "$SET_PORT" last "$2"
}

# --- the image, the volume and the key

find_wanted_image() {
    case ${SARTOR_IMAGE:-} in
    '') ;;
    published) SET_OVERRIDE= ;;
    *) SET_OVERRIDE=$SARTOR_IMAGE ;;
    esac
    WANTED=${SET_OVERRIDE:-$REPOSITORY:$VERSION}
}

has_image() { engine image inspect "$1"; }

prepare_image() {
    has_image "$1" && return
    [ -z "$SET_OVERRIDE" ] || stop_with image-missing image "$1"
    case $1 in
    "$REPOSITORY":*) ;;
    *) stop_with image-missing image "$1" ;;
    esac
    say image-get version "${1#"$REPOSITORY:"}"
    engine_shown pull "$1" && return
    last_words
    stop_with image-failed detail "$DETAIL"
}

has_volume() { engine volume inspect sartor-data; }

prepare_volume() {
    has_volume && return
    engine volume create sartor-data && return
    last_words
    stop_with volume-failed detail "$DETAIL"
}

# Asks for a key and saves it, or sets demo mode when there is no answer.
ask_key() {
    try=1
    while :; do
        say key-ask
        read_hidden
        if [ -z "$ANSWER" ]; then
            SET_MODE=demo
            say demo
            return
        fi
        # On standard input only: an argument or a setting could be read back. `printf` is part of
        # the shell, so the key is in no program's arguments here either.
        OUT=$(printf '%s\n' "$ANSWER" |
            "$ENGINE" run --rm -i -v sartor-data:/data "$1" python -m save_key 2>&1)
        STATUS=$?
        ANSWER=
        case $STATUS in
        0)
            SET_MODE=key
            say key-saved
            return
            ;;
        3) ;;
        *)
            last_words
            stop_with key-failed detail "$DETAIL"
            ;;
        esac
        [ "$try" -lt 3 ] || stop_with key-bad
        say key-bad
        try=$((try + 1))
    done
}

prepare_key() {
    if [ "$SET_MODE" = demo ]; then
        say demo
        return
    fi
    engine run --rm -v sartor-data:/data "$1" test -s /data/.api_key && return
    if [ "$STATUS" -eq 1 ]; then
        ask_key "$1"
        return
    fi
    last_words
    stop_with key-failed detail "$DETAIL"
}

# --- starting

start_failed() {
    last_words
    stop_with start-failed detail "$DETAIL"
}

# The app's own last lines, then the message.
show_logs() {
    DETAIL='it stopped at once'
    if engine logs --tail 20 sartor; then
        printf '%s\n' "$OUT"
        last_words
    fi
}

remove_app() { engine rm sartor || start_failed; }

# new_app <image>   A new container on PORT.
new_app() {
    if [ "$SET_MODE" = demo ]; then
        engine run -d --name sartor --label app.sartor.starter=1 -p "127.0.0.1:$PORT:5000" \
            -v sartor-data:/data -e SARTOR_DEMO=1 "$1"
    else
        engine run -d --name sartor --label app.sartor.starter=1 -p "127.0.0.1:$PORT:5000" \
            -v sartor-data:/data "$1"
    fi
}

port_refused() {
    printf '%s\n' "$OUT" | LC_ALL=C grep -E -i -q \
        'already in use|already allocated|not available|forbidden|(^|[^a-z])bind([^a-z]|$)'
}

# start_app <image> [keep]   Steps 9 to 12: the port, a new container, the wait, then what is
# remembered. `keep` leaves a saved copy of the starter that is there. Needs STATE.
start_app() {
    if [ "$STATE" = running ]; then
        engine stop sartor || start_failed
    fi
    last=$((SET_PORT + MORE_PORTS))
    [ "$last" -le "$LAST_PORT" ] || last=$LAST_PORT
    find_port "$SET_PORT" "$last"
    [ "$PORT" = "$SET_PORT" ] || say port-moved old "$SET_PORT" port "$PORT"

    [ -z "$STATE" ] || remove_app
    say starting
    # The engine can refuse a port on which nothing answers.
    if ! new_app "$1" && port_refused; then
        refused=$PORT
        find_port $((PORT + 1)) "$last"
        say port-moved old "$refused" port "$PORT"
        # A container that could not have its port may have been made all the same.
        look_at_app
        [ -z "$STATE" ] || remove_app
        new_app "$1"
    fi
    [ "$STATUS" -eq 0 ] || start_failed

    seconds=${SARTOR_STARTER_WAIT:-120}
    begun=$(date +%s)
    look=3
    until answers "$PORT"; do
        waited=$(($(date +%s) - begun))
        if [ "$waited" -ge "$look" ]; then
            look_at_app
            if [ "$STATE" != running ]; then
                show_logs
                stop_with start-failed detail "$DETAIL"
            fi
            look=$((waited + 3))
        fi
        if [ "$waited" -ge "$seconds" ]; then
            show_logs
            stop_with start-slow seconds "$seconds"
        fi
        sleep 1
    done

    SET_VERSION=$VERSION SET_IMAGE=$1 SET_PORT=$PORT
    save_settings
    save_copy "${2:-}"
    make_icons
    open_page "http://localhost:$PORT"
    say ready port "$PORT"
}

# The icon runs a saved copy of this file, because the one the person downloaded may go. A rename,
# because this may be that copy, still being read.
save_copy() {
    [ "$1" = keep ] && [ -f "$COPY" ] && return
    cmp -s "$0" "$COPY" && return
    cp "$0" "$COPY.new" && mv -f "$COPY.new" "$COPY" ||
        unforeseen "The starter could not be saved in $HOME_FOLDER"
}

# --- the icons

# A Mac gets a file that Terminal runs. Linux gets the same entry twice, on the desktop and in the
# menu of programs, because many Linux desktops show no icons on the desktop.
make_icons() {
    if [ "$KIND" = macos ]; then
        make_icon mac "${SARTOR_STARTER_DESKTOP:-$HOME/Desktop}/Sartor.command"
        return
    fi
    if [ -n "${SARTOR_STARTER_DESKTOP:-}" ]; then
        make_icon linux "$SARTOR_STARTER_DESKTOP/sartor.desktop"
        return
    fi
    programs=${XDG_DATA_HOME:-$HOME/.local/share}/applications
    mkdir -p "$programs" 2>/dev/null
    make_icon linux "$programs/sartor.desktop"
    desktop=$(xdg-user-dir DESKTOP 2>/dev/null) || desktop=$HOME/Desktop
    # It answers with the home folder when there is no desktop.
    if [ -d "$desktop" ] && [ "${desktop%/}" != "${HOME%/}" ]; then
        make_icon linux "$desktop/sartor.desktop"
        # GNOME starts an icon only when it is marked so; elsewhere this does nothing.
        gio set "$desktop/sartor.desktop" metadata::trusted true >/dev/null 2>&1 || :
    fi
}

# make_icon <mac|linux> <file>   The app runs by now, so a failure is said and no more.
make_icon() {
    [ -e "$2" ] && return
    if ! DETAIL=$({ "${1}_icon" >"$2.new" && chmod +x "$2.new" && mv -f "$2.new" "$2"; } 2>&1); then
        [ -n "$DETAIL" ] || DETAIL="the folder's name has a character an icon cannot hold"
        say icon-failed detail "$DETAIL"
    fi
}

mac_icon() {
    # Each ' becomes '"'"' so that the path is one quoted word again.
    quoted=$(printf '%s' "$COPY" | LC_ALL=C sed "s/'/'\"'\"'/g")
    printf '#!/bin/sh\n%s\nexec sh '"'%s'"' menu\n' '# Starts Sartor.' "$quoted"
}

linux_icon() {
    case $COPY in
    *[\"\`\$\\%]*) return 1 ;;
    esac
    printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=Sartor' 'Comment=Start Sartor' \
        "Exec=sh \"$COPY\" menu" 'Icon=utilities-terminal' 'Terminal=true' 'Categories=Office;'
}

# --- backups

find_backup_folder() {
    if [ -n "${SARTOR_STARTER_DOCUMENTS:-}" ]; then
        documents=$SARTOR_STARTER_DOCUMENTS
    elif [ "$KIND" = macos ]; then
        documents=$HOME/Documents
    else
        documents=$(xdg-user-dir DOCUMENTS 2>/dev/null) || documents=
        # It answers with the home folder when there is no such folder.
        if [ -z "$documents" ] || [ "${documents%/}" = "${HOME%/}" ]; then
            documents=$HOME/Documents
        fi
    fi
    BACKUPS="$documents/Sartor backups"
}

remove_helpers() { engine rm -f sartor-backup sartor-restore || :; }

# back_up   Makes a backup and leaves its path in BACKUP, and the app stopped. When it fails, the
# app runs again if it ran, and the command ends. Needs STATE and WANTED.
back_up() {
    from=$SET_IMAGE
    if [ -z "$from" ] || ! has_image "$from"; then
        from=$WANTED
        prepare_image "$from"
    fi
    say backup-start
    RAN=$STATE
    if make_backup "$from"; then
        say backup-done path "$BACKUP"
    else
        end_as_it_was backup-failed detail "$DETAIL"
    fi
}

# end_as_it_was <id> [<field> <value>]...   A command that changed no data and cannot go on: the
# message, the app again if it ran and is stopped, and the end. Needs RAN, the state it had.
end_as_it_was() {
    say "$@"
    code=$CODE
    run_again
    exit "$code"
}

run_again() {
    if [ "$RAN" = running ] && [ "$STATE" != running ]; then
        start_app "${SET_IMAGE:-$WANTED}" keep
    fi
}

make_backup() {
    find_backup_folder
    # It holds a person's resume data: nobody else on this computer needs to read it.
    if ! (umask 077 && mkdir -p "$BACKUPS") 2>/dev/null; then
        DETAIL="the folder $BACKUPS could not be made"
        return 1
    fi
    if [ "$STATE" = running ]; then
        if ! engine stop sartor; then
            last_words
            return 1
        fi
        STATE=exited
    fi
    remove_helpers
    # Two backups in one second would have one name, and the second would replace the first.
    while
        name=sartor-backup-$(date +%Y-%m-%d-%H%M%S).tar
        [ -e "$BACKUPS/$name" ]
    do
        sleep 1
    done
    copy_data_out "$1" "$name"
    made=$?
    remove_helpers
    return "$made"
}

# copy_data_out <image> <name>   A name ending in .partial until the file is whole.
copy_data_out() {
    if ! engine run --name sartor-backup -v sartor-data:/data:ro "$1" tar -C /data \
        --exclude=./.api_key --exclude=./sartor-instance.json -cf /tmp/sartor-backup.tar . ||
        ! engine_in "$BACKUPS" cp sartor-backup:/tmp/sartor-backup.tar "./$2.partial"; then
        last_words
        rm -f "$BACKUPS/$2.partial"
        return 1
    fi
    BACKUP=$BACKUPS/$2
    if ! [ -s "$BACKUP.partial" ] || ! chmod 600 "$BACKUP.partial" ||
        ! mv -f "$BACKUP.partial" "$BACKUP"; then
        rm -f "$BACKUP.partial"
        DETAIL="no whole file arrived in $BACKUPS"
        return 1
    fi 2>/dev/null
}

# find_backup <name>   The file a person means, into FILE. A file dropped into a terminal comes in
# quotes, or on a Mac with a backslash before each space.
find_backup() {
    named=$1
    case $named in
    \"*\" | \'*\')
        named=${named#?}
        named=${named%?}
        ;;
    esac
    find_backup_folder
    plain=$(printf '%s\n' "$named" | LC_ALL=C sed 's/\\\(.\)/\1/g')
    for FILE in "$named" "$plain" "$BACKUPS/$named"; do
        if [ -f "$FILE" ]; then
            case $FILE in
            */*) ;;
            *) FILE=./$FILE ;;
            esac
            return
        fi
    done
    stop_with restore-missing path "$named"
}

# put_back <image> <file>   0 when the data is back, 1 when nothing was changed, 2 when it stopped
# partway or may have.
put_back() {
    remove_helpers
    put=1
    if engine create --name sartor-restore --user 0 -v sartor-data:/data "$1" sh -c \
        'set -e; if tar -tf /tmp/sartor-restore.tar ./db/resume.sqlite; then find /data -mindepth 1 -delete; code=4; if tar -C /data --numeric-owner -xpf /tmp/sartor-restore.tar; then code=0; fi; rm -rf /data/.api_key /data/sartor-instance.json; exit $code; else exit 3; fi' &&
        engine_in "${2%/*}/" cp "./${2##*/}" sartor-restore:/tmp/sartor-restore.tar; then
        engine start -a sartor-restore
        case $STATUS in
        0) put=0 ;;
        3) ;;
        *) put=2 ;;
        esac
    fi
    last_words
    remove_helpers
    return "$put"
}

# --- the commands

check_floor() {
    if [ "$KIND" = macos ] && ! at_least "$SYSTEM_VERSION" 13 0; then
        stop_with floor floor 'macOS 13' found "macOS $SYSTEM_VERSION"
    fi
}

do_start() {
    need_web
    check_floor
    find_wanted_image
    image=$WANTED keep=
    prepare_engine
    look_at_app
    if [ -n "$SET_IMAGE" ] && [ "$SET_IMAGE" != "$image" ]; then
        say update-ask old "${SET_IMAGE#"$REPOSITORY:"}" new "${image#"$REPOSITORY:"}"
        if read_yes; then
            update_app
            return
        elif has_image "$SET_IMAGE"; then
            image=$SET_IMAGE keep=keep
        else
            stop_with update-no
        fi
    fi
    if [ "$STATE" = running ] && [ "$SET_IMAGE" = "$image" ] && answers "$SET_PORT"; then
        say running port "$SET_PORT"
        open_page "http://localhost:$SET_PORT"
        return
    fi
    [ -n "$keep" ] || prepare_image "$image"
    prepare_volume
    prepare_key "$image"
    start_app "$image" "$keep"
}

# The image comes first, so that a download that fails stops nothing.
update_app() {
    prepare_image "$WANTED"
    if has_volume; then back_up; else prepare_volume; fi
    prepare_key "$WANTED"
    start_app "$WANTED"
}

do_update() {
    need_web
    check_floor
    find_wanted_image
    prepare_engine
    look_at_app
    update_app
}

do_backup() {
    need_web
    find_wanted_image
    prepare_engine
    look_at_app
    has_volume || stop_with backup-nothing
    back_up
    run_again
}

# do_restore <file>
do_restore() {
    need_web
    find_backup "$1"
    find_wanted_image
    prepare_engine
    look_at_app
    safe=$FILE RAN=$STATE
    if has_volume; then
        say restore-ask
        read_answer
        [ "$ANSWER" = yes ] || stop_with restore-no
        prepare_image "$WANTED"
        back_up
        safe=$BACKUP
    else
        prepare_image "$WANTED"
        prepare_volume
    fi
    put_back "$WANTED" "$FILE"
    case $? in
    0) ;;
    1) end_as_it_was restore-bad detail "$DETAIL" ;;
    *) stop_with restore-half detail "$DETAIL" path "$safe" ;;
    esac
    say restore-done
    [ "$SET_MODE" = demo ] || say restore-key
    prepare_key "$WANTED"
    start_app "$WANTED"
}

do_stop() {
    find_engines
    if select_engine; then
        look_at_app
        if [ "$STATE" = running ]; then
            if ! engine stop sartor; then
                last_words
                unforeseen "$DETAIL"
            fi
            say stopped
            return
        fi
    fi
    say not-running
}

do_key() {
    need_web
    find_wanted_image
    image=${SET_IMAGE:-$WANTED}
    prepare_engine
    look_at_app
    prepare_image "$image"
    prepare_volume
    before=$SET_MODE
    ask_key "$image"
    save_settings
    # Demo mode is a setting of the container. A key is read from its file at each AI step.
    if [ "$SET_MODE" != "$before" ] && [ "$STATE" = running ]; then
        start_app "$image" keep
    fi
}

# What the menu offers, and the help's lines. The two change together.
OFFERED='stop, key, backup, restore, update, help'
do_help() {
    printf '%s\n' 'With no command, this starts Sartor and opens it in your browser. The commands:' \
        '  menu     start Sartor, then offer the other commands (what the icon runs)' \
        '  stop     stop Sartor and keep everything' \
        '  key      enter an API key, in place of any saved one' \
        '  backup   save a copy of your data in your Documents folder' \
        '  restore  put a backup back: type restore, a space, and the name of the file' \
        '  update   make a backup, then start this version of Sartor anew' \
        '  help     show this list'
}

# run_command <line>   A command, and for `restore` the file after it. A subshell: `exit` ends this
# command and not the menu, and one that failed halfway leaves nothing behind for the next.
run_command() (
    read_settings
    word=${1%%[[:space:]]*}
    rest=${1#"$word"}
    rest=${rest#"${rest%%[![:space:]]*}"}
    # Only `restore` has a file after it, and it always has.
    case $word/$rest in
    restore/) word=wrong ;;
    restore/* | */) ;;
    *) word=wrong ;;
    esac
    case $word in
    '') do_start ;;
    stop) do_stop ;;
    key) do_key ;;
    backup) do_backup ;;
    restore) do_restore "$rest" ;;
    update) do_update ;;
    help) do_help ;;
    *)
        do_help
        exit 2
        ;;
    esac
    exit 0
)

run_menu() {
    run_command ''
    result=$?
    while :; do
        say menu-ask commands "$OFFERED"
        read_answer
        [ -n "$ANSWER" ] || return "$result"
        run_command "$ANSWER"
    done
}

main() {
    # A setting of the same name would hand the person's answer, the key too, to every program.
    unset ANSWER
    find_system
    find_home
    case ${1:-} in
    menu) run_menu ;;
    *) run_command "$*" ;;
    esac
}

main "$@"
