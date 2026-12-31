"""SessionStart hook: ask Claude to get a progress summary from a subagent.

A SessionStart hook cannot launch a subagent itself, so it adds this note to
the session context. Claude acts on it when you send your first message.
"""

import json

CONTEXT = (
    "This project's session-start routine: before handling the first request "
    "of this new session, run the `project-summary` subagent (Agent tool) and "
    "show the user its report: what is done, what remains and how the codebase "
    "looks. Then carry on with the request. The subagent does the exploration, "
    "so there is no need to repeat it in the main conversation."
)

print(
    json.dumps(
        {
            "systemMessage": "A project summary will run with your first message.",
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": CONTEXT,
            },
        }
    )
)
