# Third-party notices

## OpenJarvis

Some files in `shani/` are adapted from [OpenJarvis](https://github.com/open-jarvis/OpenJarvis)
(Copyright the OpenJarvis authors), licensed under the Apache License, Version 2.0.
You may obtain a copy of the license at http://www.apache.org/licenses/LICENSE-2.0.

Each adapted file says at the top which OpenJarvis file it came from and what was changed for Shani.

| Shani file | Adapted from | Phase |
|---|---|---|
| `shani/redact.py` | `security/credential_stripper.py`, secret patterns in `security/taint.py` | 0 |

Files planned for later phases (taint tracking, injection scanner, hash-chained audit log, approval store,
loop guard, scheduler, memory extractor, Gmail sync, hybrid search) will be added to this table as they land.

Unless the license requires otherwise, OpenJarvis is distributed on an "AS IS" basis, without warranties or
conditions of any kind.
