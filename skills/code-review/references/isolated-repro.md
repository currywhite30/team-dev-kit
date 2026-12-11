<!-- SPDX-License-Identifier: Apache-2.0 -->

# Code review reference: isolated reproduction (`toolkit/sandbox`)

Use isolated execution **only** when static reading leaves a material behavioral
question (e.g., complex concurrency race, schema migration edge case, regex/parser
ambiguity) that a small reproduction can resolve. Never run routine builds,
linters, or full test suites on the host during code review (`AGENTS.md` Rule 6).

## Isolation invariants (non-negotiable)

1. **Snapshot, never live workspace:** Create an ephemeral copy of tracked +
   unignored untracked files (`git worktree` or `toolkit/sandbox.snapshot_workspace`).
   Never mutate the shared repo or follow symlinks outside the root.
2. **Offline by default:** `network = "disabled"` unless explicitly justified and
   approved.
3. **Zero host environment leakage:** Explicitly pass only required `env` vars;
   never forward host `PATH` secrets, SSH agents, cloud tokens, or home directories.
4. **Hard resource & time budgets:** Separate `prepare_timeout_seconds` and
   `timeout_seconds`; cap CPU, memory, and retained log bytes (drain excess output
   without crashing); clean up the ephemeral container/VM on exit, cancel, or timeout.
5. **Honest degradation:** If the sandbox backend (BoxLite / Docker / KVM) is
   unavailable or host headroom is insufficient, report `Verification gap: sandbox unavailable`
   — never fall back to installing dependencies on the host or blaming the code.

## Minimal request contract (`toolkit/sandbox`)

```json
{
  "source": "/path/to/repo",
  "command": ["python3", "-m", "unittest", "tests/test_contract.py"],
  "network": "disabled",
  "resources": {"cpus": 1, "memory_mib": 1024, "disk_gb": 4},
  "prepare_timeout_seconds": 120,
  "timeout_seconds": 60
}
```
