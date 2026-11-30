#!/bin/sh
# Link rstack's skills and rules into a project as symlinks to this clone.
#
#   ~/git/rstack/scripts/link.sh [project-dir]
#
# Every skill in plugins/rstack/skills is linked into the project's
# .agents/skills, .claude/skills and .cursor/skills, and every rule in
# plugins/rstack/rules into .cursor/rules. The links point at this clone, so a
# `git pull` here updates every linked project. Rerunning is safe: it adds links
# for new skills and removes broken links left by renamed or removed ones.
# A real file or directory in the way (an old copied skill) is never
# overwritten; delete the copy and rerun.
set -eu

if [ $# -gt 1 ]; then
    echo "usage: $0 [project-dir]" >&2
    exit 2
fi
rstack=$(cd "$(dirname "$0")/.." && pwd -P)
project=$(cd "${1:-.}" && pwd -P)
if [ "$project" = "$rstack" ]; then
    echo "refusing to link rstack into itself" >&2
    exit 2
fi

status=0
linked=0

# Remove broken links into any rstack clone (this one or an older path).
prune() {
    for entry in "$1"/* "$1"/.[!.]*; do
        [ -L "$entry" ] || continue
        [ -e "$entry" ] && continue
        case $(readlink "$entry") in
            */plugins/rstack/*) rm -f "$entry" ;;
        esac
    done
}

link() {
    if [ -e "$2" ] && [ ! -L "$2" ]; then
        echo "skipped $2: a copied file or directory is in the way; delete it and rerun" >&2
        status=1
        return 0
    fi
    ln -sfn "$1" "$2"
    linked=$((linked + 1))
}

for dir in .agents/skills .claude/skills .cursor/skills; do
    mkdir -p "$project/$dir"
    prune "$project/$dir"
    for skill in "$rstack"/plugins/rstack/skills/*/; do
        skill=${skill%/}
        [ -f "$skill/SKILL.md" ] || continue
        link "$skill" "$project/$dir/${skill##*/}"
    done
done

mkdir -p "$project/.cursor/rules"
prune "$project/.cursor/rules"
for rule in "$rstack"/plugins/rstack/rules/*.mdc; do
    [ -f "$rule" ] || continue
    link "$rule" "$project/.cursor/rules/${rule##*/}"
done

echo "linked $linked rstack skill and rule paths from $rstack into $project"
exit "$status"
