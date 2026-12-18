"""Shani's guard: every tool call Claude Code makes for Shani passes through here first.

rules.py      sorts a call into green / yellow / red / never
injection.py  looks for prompt-injection text in what Shani read
state.py      per-session taint (did this session read the web, mail or a job post?) and the loop guard
audit.py      append-only audit log with a hash chain, so edits and deletions show up
approvals.py  the queue the phone and HUD answer, and the PIN for red calls
hook.py       the Claude Code hook itself (PreToolUse, PostToolUse)
"""
