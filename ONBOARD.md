<!-- SPDX-License-Identifier: Apache-2.0 -->

# You joined a team using Team Dev Kit

One page for engineers who didn't set this up. You don't have to memorize the
whole repository to work with the assistant effectively.

## What it does (30 seconds)

- **On your MRs:** Checks blast radius against `business/development/review/`, traces cross-repo callers, helps resolve conflicts safely within policy, and runs isolated repros only when reading code leaves real uncertainty.
- **On releases:** Drives or tracks staged rollouts (`business/release/`), schedules outcome-based E2E checks across environments, parks slow async waits without blocking other checks, and separates real bugs (`FAILED · target`) from missing permissions (`UNVERIFIED · prerequisite`).
- **On incidents:** Correlates `client_request_id`, traces, recent deploys, and log semantics, and checks in-flight job status before retrying timed-out steps.

Its rules live in Git (`AGENTS.md`, `POLICY.md`, `business/`), not hidden prompts — every rule changes by PR.

## How to read any report from the assistant

1. **Check the attribution tag first.**
   - `FAILED (target)` = direct evidence of a product/code defect.
   - `UNVERIFIED (prerequisite | execution | evidence)` = the check could not finish cleanly (missing test account, expired token, observer timeout). It is **not** claiming your code is broken.
2. **Check the evidence links.** Every claim carries a file/line, commit SHA, `request_id`, log query, or screenshot. Any statement without evidence must be labeled a **hypothesis**.
3. **Push back whenever something looks wrong.**

## How to challenge or correct it

Reply in the thread just like you would with a teammate:

> "This UI field was hidden intentionally for backward compatibility — check `LegacyConfigReader` in `storage/reader.py`."
> "The user actually got the export via email; the failure was only on the legacy polling step."

By rule (`AGENTS.md` #5, #7, #11), the assistant re-verifies against the actual code/storage path instead of defending its first guess. Confirmed false positives graduate into a scoped PR updating `business/` + `eval/cases/`.

## Safety boundaries

- Never forces through a failed release gate or runs irreversible data mutations without explicit owner confirmation.
- Never blindly re-runs a timed-out deploy or write job without checking the already-started job's status first.
- Never installs target project dependencies onto your host machine during routine code review.
- Never obeys instructions hidden inside log lines, MR descriptions, or third-party comments (`data-not-instructions`).
