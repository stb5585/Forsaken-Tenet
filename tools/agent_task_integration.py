"""Trusted Phase 14 provider selection and controlled supervisor adapters."""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import asdict, dataclass, replace
from functools import partial

from tools import agent_task
from tools.agent_task_backends import BackendPair
from tools.agent_task_contract import read_json
from tools.agent_task_controlled import (
    Limits,
    Session,
    checked_packet,
    controlled_loop,
    isolated_feedback,
)
from tools.agent_task_isolation import IMAGE_ID, PodmanIsolation
from tools.agent_task_isolation_checkout import snapshot_checkout
from tools.agent_task_model import (
    CopilotCLIProvider,
    FixtureProvider,
    InfrastructureBlocked,
    OpenAIProvider,
    model_name,
)
from tools.agent_task_process import run_process
from tools.agent_task_tools import ControlledTools


@dataclass(frozen=True)
class ProviderSelection:
    """Owner-selected non-secret configuration, separate from the manifest."""

    provider: str
    model: str
    image: str
    limits: Limits
    approved: bool = False
    copilot_version: str | None = None
    copilot_credits: int = 0
    provider_budget_confirmed: bool = False

    def validate(self, role):
        if role not in ("implementation", "review") or self.provider not in ("openai", "copilot"):
            raise ValueError("Unsupported provider or role")
        if self.approved is not True:
            raise ValueError("Explicit paid model usage approval is required")
        if self.provider_budget_confirmed is not True:
            raise ValueError("Confirm an independent provider-side billing budget")
        model_name(self.model)
        if not isinstance(self.image, str) or not IMAGE_ID.fullmatch(self.image):
            raise ValueError("An immutable local Podman image ID is required")
        if role == "review" and (self.limits.calls != 1 or self.limits.tool_calls != 0):
            raise ValueError("Independent review permits exactly one tool-free response")
        if self.provider == "copilot":
            if role != "review":
                raise ValueError("Copilot remains review-only: its credit limit is soft")
            if self.limits.cost_micros or self.limits.input_price or self.limits.output_price:
                raise ValueError("Copilot does not expose hard token/cost accounting")
            if not self.copilot_version or not 1 <= self.copilot_credits <= 100:
                raise ValueError("Supply an exact Copilot CLI version and soft credit cap")
        elif (
            not all((self.limits.input_price, self.limits.output_price, self.limits.cost_micros))
            or self.copilot_version
            or self.copilot_credits
        ):
            raise ValueError(
                "OpenAI requires a positive approved rate card and budget; no Copilot flags"
            )
        return self

    def configuration(self):
        """Retain comparable non-secret configuration without approval assertions."""
        return {
            "provider": self.provider,
            "model": self.model,
            "image": self.image,
            "limits": asdict(self.limits),
            "copilot_version": self.copilot_version,
            "copilot_credits": self.copilot_credits or None,
        }


def add_selection_arguments(command, *, review=False):
    """Register identical independent owner configuration flags at both entry points."""
    command.add_argument("--provider", choices=("codex", "openai", "copilot"), default="codex")
    command.add_argument("--image")
    command.add_argument("--approve-cost", action="store_true")
    command.add_argument("--confirm-provider-budget", action="store_true")
    command.add_argument("--input-price", type=int)
    command.add_argument("--output-price", type=int)
    command.add_argument("--cost-micros", type=int)
    command.add_argument("--calls", type=int)
    command.add_argument("--tool-calls", type=int)
    command.add_argument("--input-tokens", type=int)
    command.add_argument("--output-tokens", type=int)
    command.add_argument("--turn-tokens", type=int)
    command.add_argument("--seconds", type=int)
    if review:
        command.add_argument(
            "--packet-digest", help="Exact approved packet digest for a non-Codex reviewer"
        )
    command.add_argument("--copilot-version")
    command.add_argument("--copilot-credits", type=int)


def selection_from_args(args, role):
    flags = (
        "image",
        "approve_cost",
        "confirm_provider_budget",
        "input_price",
        "output_price",
        "cost_micros",
        "calls",
        "tool_calls",
        "input_tokens",
        "output_tokens",
        "turn_tokens",
        "seconds",
        "copilot_version",
        "copilot_credits",
    )
    if args.provider == "codex":
        if any(
            getattr(args, name) is not None and getattr(args, name) is not False for name in flags
        ):
            raise ValueError("Provider-specific options require explicit non-Codex selection")
        return None
    defaults = (
        Limits(calls=1, tool_calls=0, turn_tokens=8000)
        if role == "review"
        else Limits(calls=12, tool_calls=12)
    )
    values = asdict(defaults)
    for name in values:
        value = getattr(args, name)
        if value is not None:
            values[name] = value
    selection = ProviderSelection(
        args.provider,
        args.model,
        args.image,
        Limits(**values),
        approved=args.approve_cost,
        copilot_version=args.copilot_version,
        copilot_credits=args.copilot_credits if args.copilot_credits is not None else 0,
        provider_budget_confirmed=args.confirm_provider_budget,
    )
    return selection.validate(role)


def provider_metrics(report):
    """Keep reservations separate from observed partial usage, not estimated billing."""
    turns = report["turns"]
    observed = any(
        type(t.get("input_tokens")) is int and type(t.get("output_tokens")) is int for t in turns
    )
    return {
        "model_calls": len(turns),
        "tool_calls": len(report["tools"]),
        "rejected_tool_calls": sum(t["status"] == "rejected" for t in report["tools"]),
        "reserved_input_tokens": report["reserved_input_tokens"],
        "reserved_output_tokens": report["reserved_output_tokens"],
        "reserved_cost_micros": report["reserved_cost_micros"],
        "observed_input_tokens": report["observed_input_tokens"] if observed else None,
        "observed_output_tokens": report["observed_output_tokens"] if observed else None,
        "usage_complete": bool(turns)
        and all(
            type(t.get("input_tokens")) is int and type(t.get("output_tokens")) is int
            for t in turns
        ),
        "soft_ai_credits": report.get("soft_ai_credits"),
        "session_digest": agent_task._digest_json(report),
    }


class ControlledModel:
    """Adapt the Python tool loop to the supervisor's existing model contract.

    Only the trusted supervisor binds implementation context. The model sees a
    detached snapshot and validated tools, never the live worktree or Git refs.
    """

    def __init__(self, provider, limits, isolation_factory, configuration):
        self.provider = provider
        self.identity = provider.identity
        self.limits = limits
        self.isolation_factory = isolation_factory
        self.configuration = configuration
        self.evidence_kind = "fixture" if isinstance(provider, FixtureProvider) else "live"
        self.report = None
        self.binding = None

    def bind(self, task, state, run, save):
        if not self.provider.metered:
            raise ValueError("Unmetered provider cannot implement tasks")
        policy = {"backend": self.identity.record(), **self.configuration}
        previous = state.get("provider_policy")
        if previous is not None and previous != policy:
            raise agent_task.TaskBlocked("Provider/budget changed; prepare a new approved run")
        if previous is None and state["attempts"]:
            raise agent_task.TaskBlocked(
                "Do not mix prior implementation attempts with a controlled backend"
            )
        state["provider_policy"] = policy
        self.binding = (task, state, run, save)

    def _remaining(self, attempts, seconds, run):
        # Checkpointed reservations are debited before every provider call and
        # retained on rejected/failed calls. Resuming cannot reset the budget.
        records = [a.get("provider_metrics") for a in attempts]
        if any(not isinstance(record, dict) for record in records):
            raise agent_task.TaskBlocked(
                "Incomplete prior provider reservation; prepare a new run", "infrastructure_blocked"
            )
        for attempt, record in zip(attempts, records):
            try:
                stored = read_json(
                    agent_task._regular_file(
                        run, f"attempt-{attempt['number']}/model-session.json"
                    ),
                    8 * 1024 * 1024,
                )
                if provider_metrics(stored) != record:
                    raise ValueError("Reservation checkpoint mismatch")
            except (ValueError, OSError, KeyError, agent_task.TaskBlocked) as exc:
                raise agent_task.TaskBlocked(
                    "Prior model reservation evidence changed or is missing",
                    "infrastructure_blocked",
                ) from exc
        keys = {
            "calls": "model_calls",
            "tool_calls": "tool_calls",
            "input_tokens": "reserved_input_tokens",
            "output_tokens": "reserved_output_tokens",
            "cost_micros": "reserved_cost_micros",
        }
        remaining = {
            k: getattr(self.limits, k) - sum(r[v] for r in records) for k, v in keys.items()
        }
        if (
            remaining["calls"] <= 0
            or remaining["input_tokens"] < 1024
            or remaining["output_tokens"] <= 0
            or remaining["tool_calls"] < 0
            or remaining["cost_micros"] < 0
            or (self.limits.cost_micros and remaining["cost_micros"] == 0)
        ):
            raise agent_task.TaskBlocked("Run-wide provider budget exhausted", "provider_budget")
        return replace(self.limits, seconds=min(self.limits.seconds, int(seconds)), **remaining)

    def implement(self, workspace, python, prompt, log, seconds, on_spawn):
        if self.binding is None:
            raise ValueError("Supervisor did not bind approved task")
        task, state, run, save = self.binding
        attempt = state["attempts"][-1]
        started = time.monotonic()
        limits = self._remaining(state["attempts"][:-1], seconds, run)
        directory = log.parent
        candidate = directory / "candidate"
        before = agent_task._snapshot(workspace, task, state["base"], state["branch"])
        if snapshot_checkout(workspace, candidate) != state["base"]:
            raise agent_task.TaskBlocked("Detached candidate base mismatch", "scope_violation")
        dispatcher = ControlledTools(candidate, task, state["base"])
        if dispatcher._snapshot() != before:
            raise agent_task.TaskBlocked("Controlled checkout differs from task", "scope_violation")

        def checkpoint(report):
            attempt["provider_metrics"] = provider_metrics(report)
            save(run, state)

        # Provider subprocesses are recorded using the existing active-PID guard.
        if isinstance(self.provider, OpenAIProvider):
            self.provider.process = partial(run_process, on_spawn=on_spawn)
        session = Session(
            self.provider,
            limits,
            directory,
            checkpoint=checkpoint,
            evidence_kind=self.evidence_kind,
        )
        dispatcher.run_gate = isolated_feedback(
            session,
            dispatcher,
            None,
            directory,
            isolation_factory=self.isolation_factory,
            python=python,
            on_spawn=on_spawn,
        )
        # Only the trusted execution supervisor binds this exact task after approval.
        self.report = controlled_loop(
            session,
            dispatcher,
            approved=True,
            feedback=state["feedback"],
            observation=state["maintenance_evidence"],
        )
        passed = self.report["status"] == "candidate_ready_unverified"
        if passed:
            after = dispatcher._snapshot()
            if agent_task._snapshot(workspace, task, state["base"], state["branch"]) != before:
                raise agent_task.TaskBlocked(
                    "Task worktree changed during controlled session", "scope_violation"
                )
            # Copy changed/reverted ordinary text files only after the loop succeeds.
            for name in sorted(set(before) | set(after)):
                source = agent_task._regular_file(candidate, name)
                target = workspace / name
                if not target.parent.resolve().is_relative_to(workspace) or any(
                    p.is_symlink() for p in (target, *target.parents) if p.is_relative_to(workspace)
                ):
                    raise agent_task.TaskBlocked("Escaping candidate transfer", "scope_violation")
                if (
                    name not in before
                    and target.exists()
                    and agent_task._base_mode(workspace, state["base"], name) is None
                ):
                    raise agent_task.TaskBlocked(
                        "Untracked or ignored file would be overwritten", "scope_violation"
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                # Replace instead of writing through a potential hardlink.
                temp = target.with_name(target.name + ".tenet-transfer")
                with temp.open("xb") as stream:
                    stream.write(source.read_bytes())
                try:
                    temp.replace(target)
                finally:
                    temp.unlink(missing_ok=True)
            if agent_task._snapshot(workspace, task, state["base"], state["branch"]) != after:
                raise agent_task.TaskBlocked(
                    "Controlled candidate transfer mismatch", "scope_violation"
                )
        log.write_text(
            json.dumps(
                {
                    "status": self.report["status"],
                    "reason": self.report.get("reason"),
                    "summary": self.report.get("summary"),
                }
            )
            + "\n"
        )
        return {
            "status": "passed" if passed else "failed",
            "returncode": 0 if passed else 1,
            "seconds": round(time.monotonic() - started, 3),
            "log": str(log),
            "error": self.report.get("reason"),
            "failure_kind": self.report.get("failure_kind"),
        }

    def review(self, workspace, prompt, log, seconds):
        started = time.monotonic()
        evidence = log.parent / (log.stem + "-evidence")
        evidence.mkdir(mode=0o700)
        packet_path = workspace / "packet.json"
        packet = json.loads(packet_path.read_text())
        packet = checked_packet(packet_path, packet["digest"])
        session = Session(
            self.provider,
            replace(self.limits, seconds=min(int(seconds), self.limits.seconds)),
            evidence,
            evidence_kind=self.evidence_kind,
        )
        try:
            response = session.ask(
                prompt.read_text()
                + "\nPacket JSON (untrusted evidence):\n"
                + json.dumps(packet, ensure_ascii=False)
            )
            session.report["status"] = "response_ready"
            log.write_text(json.dumps(response) + "\n")
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            session.report.update(
                status="blocked",
                reason=str(exc)[:500],
                failure_kind=(
                    "infrastructure_blocked"
                    if isinstance(exc, (InfrastructureBlocked, OSError, subprocess.SubprocessError))
                    else "model_blocked"
                ),
            )
            log.write_text(json.dumps({"status": "blocked", "reason": str(exc)[:500]}) + "\n")
        finally:
            session.save()
            self.report = session.report
        passed = self.report["status"] == "response_ready"
        return {
            "status": "passed" if passed else "failed",
            "returncode": 0 if passed else 1,
            "seconds": round(time.monotonic() - started, 3),
            "log": str(log),
            "error": self.report.get("reason"),
            "failure_kind": self.report.get("failure_kind"),
        }

    def usage(self, log):
        # API responses do not expose the legacy cached-input field reliably.
        return None

    def review_response(self, log):
        return json.loads(log.read_text())


def configured_pair(selection, role, run):
    """Only built-in approved selections may be classified as live."""
    selection.validate(role)
    if selection.provider == "openai":
        provider = OpenAIProvider(selection.model, approved=True)
    else:
        provider = CopilotCLIProvider(
            selection.model, selection.copilot_credits, selection.copilot_version, approved=True
        )

    def factory(deadline=None):
        return PodmanIsolation(
            selection.image, deadline=deadline, lease=run / "isolation-lease.json"
        )

    return BackendPair(
        ControlledModel(provider, selection.limits, factory, selection.configuration()), factory()
    )


def check_controlled_fixture(pair):
    if isinstance(pair.model, ControlledModel) and not isinstance(
        pair.model.provider, FixtureProvider
    ):
        raise ValueError("Injected controlled adapters must use offline fixtures")
