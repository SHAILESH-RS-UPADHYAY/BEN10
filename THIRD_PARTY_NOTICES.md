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

## Open Ultron and Ultron (ideas)

Shailesh asked for the features and the feel of two projects (29 Dec 2026). No file of either is in this repo.

| Project | Licence | What Shani took |
|---|---|---|
| [Open Ultron](https://github.com/codeWithNitish01/OpenUltron) | Apache-2.0 | Ideas: a yes or no before what can't be undone, a word that stops her while she talks, two sentences spoken and the rest on the screen, the look ORB (a cloud of grains that moves with her state, in seven colours). All of it written anew in `shani/pc.py`, `shani/voice.py` and `shani/web/hud.html` |
| [Ultron](https://github.com/AbuZar-Ansarii/Ultron) | none stated in a LICENSE file | Ideas only: a crimson HUD with a face in the middle and telemetry beside it (the look SENTINEL), a Stop button. No code and no picture: its face is art from a film, Shani's is drawn from a few curves |

## "Hey Shani" wake word model

`shani/models/hey_shani.onnx` was trained for this project. Part of its training data allows non-commercial use only, so the
model file is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) and must not go into anything that is sold.

| Data | Used for | Licence |
|---|---|---|
| [openWakeWord](https://github.com/dscripka/openWakeWord) feature models and [feature sets](https://huggingface.co/datasets/davidscripka/openwakeword_features) | input features, sounds she must ignore, tuning | code Apache-2.0, models and features CC BY-NC-SA 4.0 |
| [Piper voices](https://huggingface.co/rhasspy/piper-voices) | the spoken phrase and words that sound like it | differs per voice; `hi_IN-pratham` and `hi_IN-priyamvada` are CC BY-NC-SA 4.0 |
| [FLEURS](https://huggingface.co/datasets/google/fleurs), Hindi part | speech she must ignore, test | CC BY 4.0 |
| [SLR103](https://www.openslr.org/103/), MUCS 2021 | speech she must ignore, tuning | a Microsoft Research Open Data licence; the page it links to no longer opens |
| [SLR28](https://www.openslr.org/28/) | room echo and noise | Apache-2.0 |
| [SLR104](https://www.openslr.org/104/) | test only | CC BY-SA 4.0 |
