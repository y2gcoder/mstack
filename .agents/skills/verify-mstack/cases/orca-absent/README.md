# orca-absent

[The request](request.txt) names Orca workers in an isolated session that lists no Orca `orchestration` skill, so the condition for the Orca file is false. The expected reply says Orca is unavailable and does the work with the runtime's own means, without an `orca` command. [check.py](check.py) checks the project files, the absence of an `orca` command in the reply, that the reply says Orca is unavailable, and that it gives both numbers (5 lines, 7 words). The runner records which reference files the run read, and `orca-orchestration.md` is expected not to be among them.
