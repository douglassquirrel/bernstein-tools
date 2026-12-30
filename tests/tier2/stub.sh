#!/bin/dash
# The stand-in for every external program the Tier 2 tests need (git, backlog, lobster-mail, python3, open,
# conduct, pip, claude, ps, server-up, server-card, curl, figures). One file for them all: each test's World links to it by each program's name, and it acts by
# the name it was called as. It is a file of its own, never written by a test, because macOS takes about a
# sixth of a second over the first run of a script it has not seen, and a few thousandths over a link to one
# it has. Its folder of canned answers and its log are the first folder of PATH, which is the World's bin.
# tests/tier2/conftest.py says what each name prints and how a test makes one fail.
set -f
# put FILE...: the file as it is, to the byte, and take FILE: into $took, without starting /bin/cat, which costs more than all the
# rest. For text with no NUL in it, as every canned answer is.
put() { while IFS= read -r line; do printf '%s\n' "$line"; done < "$1"; printf '%s' "$line"; }
take() { IFS= read -r took < "$1" || :; }
here=${PATH%%:*}
name=${0##*/}
last=; prev=; brief=; as=; to=; json=; method=GET; url=
for a in "$@"; do
    [ "$prev" = --brief ] && brief=$a
    [ "$prev" = --request ] && method=$a
    case "$a" in https://*) url=$a ;; esac
    [ "$prev" = --as ] && as=$a
    [ "$prev" = --to ] && to=$a
    [ "$a" = --json ] && json=1
    last=$a; prev=$a
done
# The record is written beside the log and appended in one piece: in many small ones, a call logged at the same moment by
# another of podium's threads could land in the middle of it and spoil it.
record=$here/calls.$$
{
    printf 'prog\0%s\0cwd\0' "$name"; pwd -P; printf '\0'
    for a in "$@"; do printf 'arg\0%s\0' "$a"; done
    if [ "$last" = - ] && [ "$name" = curl ]; then
        /bin/cat > "$here/curl-in"; printf 'stdin\0'; put "$here/curl-in"; printf '\0'
    elif [ "$last" = - ]; then printf 'stdin\0'; /bin/cat; printf '\0'; fi
    if [ "$name" = claude ] && [ "${1-}" = -p ]; then prompt=$(/bin/cat); printf 'stdin\0%s\0' "$prompt"; fi
    if [ "$name" = conduct ] && [ -n "$brief" ] && [ "$last" != --brief ]; then
        printf 'brief\0'; /bin/cat "$brief"; printf '\0'
    fi
    case "$name" in server-up|server-card) printf 'settings\0%s\0' "${SERVER_TOOLS_SETTINGS-}" ;;
    claude|session-check) if [ -n "${CLAUDE_CONFIG_DIR-}" ]; then printf 'config\0%s\0' "$CLAUDE_CONFIG_DIR"; fi ;; esac
    printf 'end\0.\0'
} > "$record"
/bin/cat "$record" >> "$here/calls.log"
/bin/rm "$record"
if [ -f "$here/fail" ]; then
    take "$here/fail"
    for rule in $took; do
        prog=${rule%%:*}; rest=${rule#"$prog"}; rest=${rest#:}
        verb=${rest%%:*}; code=${rest#"$verb"}; code=${code#:}
        if [ "$prog" = "$name" ] && { [ -z "$verb" ] || [ "$verb" = "${1-}" ]; }; then
            echo "$name: stub failure" >&2
            exit "${code:-1}"
        fi
    done
fi
on=
case "$name" in claude|session-check) [ -n "${CLAUDE_CONFIG_DIR-}" ] && on=on-${CLAUDE_CONFIG_DIR##*/}- ;; esac
none='{"root": "", "mailboxes": [], "skipped": []}'
show() { if [ -f "$here/$1" ]; then put "$here/$1"; echo; else printf '%s\n' "$2"; fi; }
case "$name" in
lobster-mail)
    if [ "${1-}" = duty ] && [ "${2-}" = status ] && [ "${3-}" = --all ]; then show duty.json "$none"; fi
    if [ "${1-}" = check ]; then
        if [ -f "$here/check-$as.json" ]; then put "$here/check-$as.json"; echo; else show check.json "[]"; fi
    fi
    if [ "${1-}" = list ]; then
        box=new
        for a in "$@"; do case "$a" in --open) box=open ;; --done) box=done ;; esac; done
        if [ -f "$here/list-$box-$as.json" ]; then put "$here/list-$box-$as.json"; echo
        else show "list-$box.json" "[]"
        fi
    fi
    if [ "${1-}" = send ] && [ -n "$json" ]; then
        printf '{"id": "2026-10-18-0940-bernstein-to-%s", "to": "%s"}\n' "$to" "$to"
    fi
    if [ "${1-}" = handover ]; then show handover.txt "Duty for it released by mac at 2026-10-18T09:40:00Z; its folder is now duty-log"; fi
    if [ "${1-}" = read ] && [ -f "$here/read-$last.txt" ]; then put "$here/read-$last.txt"; fi ;;
conduct)
    if [ "${1-}" = status ]; then
        if [ -f "$here/status.json" ]; then put "$here/status.json"; else printf '%s' "$none"; fi
    elif [ "${1-}" = usage ]; then
        if [ -f "$here/usage.json" ]; then put "$here/usage.json"; else echo '{"readings": 0, "newest": null}'; fi
    elif [ $# -ge 2 ]; then printf 'conduct stub: %s %s\n' "$1" "$2"
    else printf 'conduct stub: %s\n' "${1-}"
    fi ;;
git)
    verb=
    for a in "$@"; do case "$a" in -*) ;; *) verb=$a; break ;; esac; done
    if [ -n "$verb" ] && [ -f ".git/stub-$verb" ]; then put ".git/stub-$verb"
    elif [ -n "$verb" ] && [ -f "$here/git-$verb" ]; then put "$here/git-$verb"; fi
    if [ -n "$verb" ] && [ -f ".git/stub-$verb-exit" ]; then take ".git/stub-$verb-exit"; exit "$took"; fi ;;
curl)
    asked=$here/github/$method/${url#https://api.github.com/}
    if [ "$method" = POST ]; then
        made=$(/bin/cat "$here/curl-in"); made=${made#*'\"name\": \"'}; asked=$asked/${made%%'\"'*}
    fi
    if [ -f "$asked" ]; then put "$asked"; else printf '{"message": "Not Found"}\n404'; fi ;;
claude)
    if [ "${1-}" = auth ] && [ "${2-}" = status ]; then
        if [ -f "$here/${on}auth.json" ]; then put "$here/${on}auth.json"; fi
        if [ -f "$here/${on}auth-exit" ]; then take "$here/${on}auth-exit"; exit "$took"; fi
    fi
    if [ "${1-}" = agents ] && [ "${2-}" = --json ]; then show "${on}live.json" "[]"; fi
    if [ "${1-}" = --bg ]; then
        if [ -f "$here/bg.txt" ]; then put "$here/bg.txt"; fi
        if [ -f "$here/${on}live-after.json" ]; then /bin/cp "$here/${on}live-after.json" "$here/${on}live.json"; fi
    fi
    if [ "${1-}" = logs ] && [ -f "$here/logs.txt" ]; then put "$here/logs.txt"; fi
    if [ "${1-}" = stop ]; then
        for a in "live-stopped-${2-}.json" live-stopped.json; do
            if [ -f "$here/$on$a" ]; then /bin/cp "$here/$on$a" "$here/${on}live.json"; break; fi
        done
        printf 'stopped %s\n' "${2-}"
    fi
    if [ "${1-}" = -p ]; then
        if [ -f "$here/ring.txt" ]; then put "$here/ring.txt"; else
            asked=${prompt#*"
{"}; asked="{${asked%%"}
"*}}"
            printf '{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "SendMessage", "input": %s}]}}\n' "$asked"
            printf '%s\n' '{"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "{\"success\": true, \"message\": \"queued there\"}"}]}}'
        fi
    fi ;;
python3)
    if [ "${1-}" = -m ] && [ "${2-}" = venv ]; then
        /bin/mkdir -p "$3/bin" && /bin/ln -s "$0" "$3/bin/pip"
    fi ;;
ps)
    if [ "${2-}" = "pid=,time=" ]; then
        if [ -f "$here/ps-time.txt" ]; then put "$here/ps-time.txt"; fi
    elif [ -f "$here/ps.txt" ]; then put "$here/ps.txt"; fi ;;
nettop)
    if [ -f "$here/nettop.txt" ]; then put "$here/nettop.txt"; fi
    if [ -f "$here/nettop-exit" ]; then take "$here/nettop-exit"; exit "$took"; fi ;;
server-up|server-card)
    if [ -f "$here/$name.json" ]; then put "$here/$name.json"; fi
    if [ -f "$here/$name-exit" ]; then take "$here/$name-exit"; exit "$took"; fi ;;
figures)
    # the usage source of podium (USAGE_SOURCE): what figures.json holds, as the command of another project would print it
    if [ -f "$here/figures.json" ]; then put "$here/figures.json"; fi ;;
session-check)
    id=; at=
    for a in "$@"; do [ "$at" = --transcript ] && id=$a; at=$a; done
    if [ "${1-}" = context ] && [ -f "$here/${on}context-$id.json" ]; then
        put "$here/${on}context-$id.json"; echo
        take "$here/${on}context-$id-exit"; exit "$took"
    fi
    echo null
    echo "Cannot tell: no transcript named $id was found." >&2
    exit 3 ;;
esac
exit 0
