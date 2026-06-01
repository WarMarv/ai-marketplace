#!/usr/bin/env python3
import json
import sys
import re

try:
    input_data = json.load(sys.stdin)
except json.JSONDecodeError as e:
    print(f"Error: Invalid JSON input: {e}", file=sys.stderr)
    sys.exit(1)

tool_name = input_data.get("tool_name", "")
tool_input = input_data.get("tool_input", {})
command = tool_input.get("command", "")

# Only validate gh issue create commands.
# Skip git commit commands that mention gh issue create in the message body.
if tool_name != "Bash" or "git commit" in command:
    sys.exit(0)

# Strip single-quoted strings first to avoid false positives (e.g. echo '...gh issue create...')
command_unquoted = re.sub(r"'[^']*'", "", command)
if "gh issue create" not in command_unquoted:
    sys.exit(0)

# Normalize escaped quotes so \"feature\" becomes "feature"
command_normalized = command_unquoted.replace('\\"', '"')

# Extract all label values: --label "..." or --label '...' or --label word
labels = []
for m in re.finditer(r'(?:--label|-l)\s+(?:"([^"]+)"|\'([^\']+)\'|(\S+))', command_normalized):
    value = m.group(1) or m.group(2) or m.group(3)
    labels.extend([l.strip() for l in value.split(",")])

TYPE_LABELS = {"feature", "bug"}

has_type = any(l in TYPE_LABELS for l in labels)

if has_type:
    sys.exit(0)

reason = (
    "Blocked: GitHub Issue ohne Typ-Label\n\n"
    "Jedes Issue benoetigt ein Typ-Label: feature | bug\n\n"
    "Hinweis: Effort wird als GitHub Project Field gesetzt (High / Medium / Low),\n"
    "nicht mehr als Label.\n\n"
    "Beispiel:\n"
    '  gh issue create --title "..." --body "..." --label "feature"\n\n'
    f"Erkannte Labels: {labels if labels else '(keine)'}"
)

output = {
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason
    }
}
print(json.dumps(output))
sys.exit(0)
