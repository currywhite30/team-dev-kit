# SPDX-License-Identifier: Apache-2.0
"""DAG, resource-lock, and deferred-wait inspection scheduler."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable
import time

from .models import (
    TERMINAL_VERDICTS,
    Attribution,
    CheckRunState,
    CheckSpec,
    Verdict,
)


@dataclass(frozen=True)
class InspectionSummary:
    """Separates queue completion from verified release coverage."""

    queue_settled: bool
    completion_mode: str
    task_state: str
    total: int
    passed: int
    failed_target: int
    unverified: int
    skipped: int
    verified_coverage: float


class InspectionPool:
    """Reusable worker-slot scheduler with shared resource locks and deferred waits.

    Key design properties distilled from production E2E runs:
    - No wave barriers: freed slots pull the next eligible check immediately.
    - Deferred external waits (`defer` with `next_observation_at`) release the
      execution slot while preserving occupied resources and original handles.
    - Shared input readiness (`provides`/`requires`) is independent of functional
      verdicts; cleanup (`cleanup_for`) runs only after all consumers settle.
    - `FAILED` without `target` attribution projects to `UNVERIFIED` in reports.
    """

    def __init__(
        self,
        specs: list[CheckSpec],
        *,
        max_parallel: int = 8,
        completion_mode: str = "verified",
        clock: Callable[[], float] | None = None,
    ) -> None:
        if max_parallel < 1:
            raise ValueError("max_parallel must be >= 1")
        if completion_mode not in ("verified", "settled"):
            raise ValueError("completion_mode must be 'verified' or 'settled'")
        self.max_parallel = max_parallel
        self.completion_mode = completion_mode
        self._clock = clock or time.monotonic
        self._plan_order = [spec.id for spec in specs]
        self._states: dict[str, CheckRunState] = {
            spec.id: CheckRunState(spec=spec) for spec in specs
        }
        self._shared_materials: dict[str, Any] = {}
        self._provides_map: dict[str, str] = {}
        self._consumers_by_material: dict[str, set[str]] = {}
        for spec in specs:
            for mat in spec.provides:
                if mat in self._provides_map:
                    raise ValueError(f"Material {mat!r} has multiple producers")
                self._provides_map[mat] = spec.id
            for mat in spec.requires:
                self._consumers_by_material.setdefault(mat, set()).add(spec.id)

    @property
    def states(self) -> dict[str, CheckRunState]:
        return self._states

    @property
    def shared_materials(self) -> dict[str, Any]:
        return dict(self._shared_materials)

    def _occupied_resources(self) -> set[str]:
        held: set[str] = set()
        for st in self._states.values():
            if st.verdict == Verdict.RUNNING:
                held.update(st.spec.resources)
            elif st.verdict == Verdict.DEFERRED:
                held.update(st.occupied_resources)
        return held

    def _is_eligible(self, state: CheckRunState, now: float, held_resources: set[str]) -> bool:
        spec = state.spec
        if state.verdict == Verdict.DEFERRED:
            if state.next_observation_at is None or state.next_observation_at > now:
                return False
            # Re-acquiring slot may need resources not already held by this deferred check
            needed = set(spec.resources) - set(state.occupied_resources)
            return not (needed & held_resources)

        if state.verdict != Verdict.PENDING:
            return False

        # Dependencies require terminal PASSED
        for dep_id in spec.depends_on:
            dep = self._states.get(dep_id)
            if dep is None or dep.verdict != Verdict.PASSED:
                return False

        # Shared materials require readiness (independent of producer pass/fail)
        for mat in spec.requires:
            if mat not in self._shared_materials:
                return False

        # Cleanup checks wait until producer and all consumers reach terminal states
        for target_id in spec.cleanup_for:
            target_state = self._states.get(target_id)
            if target_state is None or target_state.verdict not in TERMINAL_VERDICTS:
                return False
            for mat in target_state.spec.provides:
                for consumer_id in self._consumers_by_material.get(mat, set()):
                    if self._states[consumer_id].verdict not in TERMINAL_VERDICTS:
                        return False

        if set(spec.resources) & held_resources:
            return False
        return True

    def _priority_key(self, state: CheckRunState, plan_idx: int) -> tuple[int, float, int]:
        if state.verdict == Verdict.DEFERRED:
            return (0, state.next_observation_at or 0.0, plan_idx)
        if state.spec.provides or state.spec.start_early:
            return (1, -state.spec.expected_wait_seconds, plan_idx)
        if state.spec.expected_wait_seconds > 0:
            return (2, -state.spec.expected_wait_seconds, plan_idx)
        return (3, 0.0, plan_idx)

    def claim_next(self) -> CheckRunState | None:
        """Claim the highest-priority eligible check if a slot is free."""
        active_count = sum(1 for st in self._states.values() if st.verdict == Verdict.RUNNING)
        if active_count >= self.max_parallel:
            return None

        now = self._clock()
        held = self._occupied_resources()
        candidates: list[tuple[tuple[int, float, int], CheckRunState]] = []
        for idx, check_id in enumerate(self._plan_order):
            st = self._states[check_id]
            if self._is_eligible(st, now, held):
                candidates.append((self._priority_key(st, idx), st))
        if not candidates:
            return None

        candidates.sort(key=lambda item: item[0])
        chosen = candidates[0][1]
        chosen.verdict = Verdict.RUNNING
        chosen.next_observation_at = None
        chosen.occupied_resources = ()
        chosen.attempts += 1
        return chosen

    def defer(
        self,
        check_id: str,
        *,
        next_observation_at: float | None,
        handle: dict[str, Any],
        keep_resources: tuple[str, ...] = (),
        summary: str = "",
    ) -> None:
        """Release the execution slot while preserving original handle and locks."""
        st = self._states[check_id]
        if st.verdict != Verdict.RUNNING:
            raise ValueError(f"Cannot defer check {check_id!r} in state {st.verdict.value}")
        st.verdict = Verdict.DEFERRED
        st.next_observation_at = next_observation_at
        st.handle = dict(handle)
        st.occupied_resources = tuple(r for r in keep_resources if r in st.spec.resources)
        if summary:
            st.summary = summary

    def record(
        self,
        check_id: str,
        *,
        verdict: Verdict,
        attribution: Attribution | None = None,
        summary: str = "",
        evidence: list[str] | None = None,
        outputs: dict[str, Any] | None = None,
    ) -> None:
        """Settle a running check with strict attribution & shared material publication."""
        if verdict not in TERMINAL_VERDICTS:
            raise ValueError(f"record requires terminal verdict, got {verdict.value}")
        st = self._states[check_id]
        st.verdict = verdict
        st.attribution = attribution
        st.occupied_resources = ()
        st.next_observation_at = None
        if summary:
            st.summary = summary
        if evidence:
            st.evidence.extend(evidence)
        if outputs:
            st.outputs.update(outputs)
            for mat in st.spec.provides:
                if mat in outputs:
                    self._shared_materials[mat] = outputs[mat]

    def next_wakeup_at(self) -> float | None:
        """Return earliest scheduled observation timestamp among deferred checks."""
        times = [
            st.next_observation_at
            for st in self._states.values()
            if st.verdict == Verdict.DEFERRED and st.next_observation_at is not None
        ]
        return min(times) if times else None

    def execute(
        self,
        executor: Callable[[CheckRunState, InspectionPool], None],
        *,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> InspectionSummary:
        """Drive the finite pool until settled or only undated waits remain."""
        sleeper = sleep_fn or time.sleep
        while True:
            claimed_any = False
            while True:
                claim = self.claim_next()
                if claim is None:
                    break
                claimed_any = True
                try:
                    executor(claim, self)
                except Exception as exc:  # pragma: no cover - defensive guard
                    if self._states[claim.spec.id].verdict == Verdict.RUNNING:
                        self.record(
                            claim.spec.id,
                            verdict=Verdict.UNVERIFIED,
                            attribution=Attribution.EXECUTION,
                            summary=f"Executor error: {exc}",
                        )
                if self._states[claim.spec.id].verdict == Verdict.RUNNING:
                    self.record(
                        claim.spec.id,
                        verdict=Verdict.UNVERIFIED,
                        attribution=Attribution.EXECUTION,
                        summary="Executor returned without recording or deferring claim",
                    )

            wakeup = self.next_wakeup_at()
            if wakeup is not None:
                now = self._clock()
                if wakeup > now:
                    sleeper(wakeup - now)
                continue
            if not claimed_any:
                break
        return self.summarize()

    def summarize(self) -> InspectionSummary:
        total = len(self._states)
        settled = all(st.verdict in TERMINAL_VERDICTS for st in self._states.values())
        passed = sum(1 for st in self._states.values() if st.verdict == Verdict.PASSED)
        failed_target = sum(
            1
            for st in self._states.values()
            if st.verdict == Verdict.FAILED and st.attribution == Attribution.TARGET
        )
        skipped = sum(1 for st in self._states.values() if st.verdict == Verdict.SKIPPED)
        unverified = sum(
            1
            for st in self._states.values()
            if st.verdict == Verdict.UNVERIFIED
            or (st.verdict == Verdict.FAILED and st.attribution != Attribution.TARGET)
        )
        verified_count = passed + failed_target
        coverage = round((verified_count / total) * 100.0, 1) if total else 100.0

        if not settled:
            task_state = "blocked_waiting"
        elif self.completion_mode == "verified" and unverified > 0:
            task_state = "partial_unverified"
        elif failed_target > 0:
            task_state = "failed_target"
        else:
            task_state = "verified"

        return InspectionSummary(
            queue_settled=settled,
            completion_mode=self.completion_mode,
            task_state=task_state,
            total=total,
            passed=passed,
            failed_target=failed_target,
            unverified=unverified,
            skipped=skipped,
            verified_coverage=coverage,
        )

    def render_markdown(self, title: str = "Release Acceptance Report") -> str:
        summary = self.summarize()
        lines = [
            f"# {title}",
            "",
            f"- **Task state:** `{summary.task_state}` (`queue_settled={summary.queue_settled}`, `completion={summary.completion_mode}`)",
            f"- **Verified coverage:** `{summary.verified_coverage}%` ({summary.passed} passed, {summary.failed_target} target defects, {summary.unverified} unverified gaps, {summary.skipped} skipped)",
            "",
            "| Check ID | Group | Verdict | Attribution | Summary | Evidence |",
            "|---|---|---|---|---|---|",
        ]
        for cid in self._plan_order:
            st = self._states[cid]
            attr = st.attribution.value if st.attribution else "—"
            ev = ", ".join(st.evidence) if st.evidence else "—"
            lines.append(
                f"| `{cid}` | {st.spec.group} | `{st.display_verdict().upper()}` | `{attr}` | {st.summary or '—'} | {ev} |"
            )
        return "\n".join(lines)
