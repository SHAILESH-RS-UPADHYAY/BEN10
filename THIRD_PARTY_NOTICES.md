# Third-party notices

## OpenJarvis

Some files in `shani/` are adapted from [OpenJarvis](https://github.com/open-jarvis/OpenJarvis)
(Copyright the OpenJarvis authors), licensed under the Apache License, Version 2.0.
You may obtain a copy of the license at http://www.apache.org/licenses/LICENSE-2.0.

Each adapted file says at the top which OpenJarvis file it came from and what was changed for Shani.

| Shani file | Adapted from | Phase |
|---|---|---|
| `shani/redact.py` | `security/credential_stripper.py`, secret patterns in `security/taint.py` | 0 |
| `shani/guard/injection.py` | `security/injection_scanner.py` (patterns) | 1 |
| `shani/guard/audit.py` | `security/audit.py` (hash-chain idea, rewritten) | 1 |
| `shani/guard/state.py` | `agents/loop_guard.py` (idea), `security/taint.py` (session taint idea) | 1 |
| `shani/guard/approvals.py` | `tools/approval_store.py` (queue idea, rewritten) | 1 |

Files planned for later phases (scheduler, memory extractor, Gmail sync, hybrid search) will be added to this table as they land.

Unless the license requires otherwise, OpenJarvis is distributed on an "AS IS" basis, without warranties or
conditions of any kind.
