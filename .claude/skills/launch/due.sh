#!/bin/sh
dir="${CLAUDE_PROJECT_DIR:-.}/.claude-artifacts/launch/weeks"
[ -d "$dir" ] || exit 0
recent=$(find "$dir" -name '*.md' -mtime -7 | head -n 1)
[ -n "$recent" ] && exit 0
last=$(ls "$dir" 2>/dev/null | sort | tail -n 1)
msg="The weekly launch review is due (last review: ${last:-never}). At a natural point, offer the user to run the launch skill: it checks what shipped on main, follows up on last week's posts and drafts this week's posts."
printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$msg"
