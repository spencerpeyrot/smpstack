#!/usr/bin/env python3
"""Read local runtime capabilities and route from host-observed native tools."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

import engine

AUTH_BLOCKERS = {"CLI_LOGIN_REQUIRED", "CLI_AUTH_REJECTED", "CLI_ACCESS_DENIED"}
NATIVE_TOOLS = {"spawn_agent", "wait_agent"}


class RuntimeBlocked(engine.Invalid):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class CodexEvents:
    """Keep only recognized protocol outcomes from a bounded JSONL stream."""

    def __init__(self):
        self.pending = bytearray()
        self.discard_line = False
        self.blocker = None

    def feed(self, chunk):
        lines = chunk.split(b"\n")
        for line in lines[:-1]:
            self.add(line)
            if not self.discard_line:
                self.inspect(bytes(self.pending))
            self.pending.clear()
            self.discard_line = False
        self.add(lines[-1])

    def add(self, fragment):
        if self.discard_line:
            return
        if len(self.pending) + len(fragment) > 65536:
            self.pending.clear()
            self.discard_line = True
        else:
            self.pending.extend(fragment)

    def inspect(self, line):
        try:
            event = json.loads(line)
        except (UnicodeError, ValueError, RecursionError):
            return
        if not isinstance(event, dict):
            return
        if event.get("type") == "turn.failed":
            event = event.get("error")
        elif event.get("type") != "error":
            return
        if not isinstance(event, dict) or not isinstance(event.get("message"), str):
            return
        message = event["message"].lower()
        if any(x in message for x in ("401 unauthorized", "status 401", "invalid authentication",
                                       "token could not be refreshed", "please sign in again")):
            self.blocker = "CLI_AUTH_REJECTED"
        elif self.blocker is None and any(x in message for x in ("403 forbidden", "status 403")):
            self.blocker = "CLI_ACCESS_DENIED"

    def finish(self, process):
        if not self.discard_line and self.pending:
            self.inspect(bytes(self.pending))
        self.pending.clear()
        if process["status"] != "PASS" and self.blocker:
            process.update(status="INFRA_ERROR", blocker=self.blocker)
        return process


def child_environment():
    git_access = {"GH_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_TOKEN",
                  "GITHUB_ENTERPRISE_TOKEN", "SSH_AUTH_SOCK"}
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_") and key not in git_access}
    env["DEVSTACK_CHILD"] = "1"
    return env


def run_codex(argv, cwd, env, timeout):
    events = CodexEvents()
    process = engine.run_check(argv, cwd, env, timeout, on_chunk=events.feed)
    return events.finish(process)


def cli_status(command, repo):
    executable = shutil.which(command)
    if not executable:
        return {"executable": None, "authentication": "UNAVAILABLE"}
    executable = str(Path(executable).resolve())
    # This reads the CLI's own login status, never credentials or model responses.
    output = bytearray()

    def capture(chunk):
        output.extend(chunk[:max(0, 4096 - len(output))])

    process = engine.run_check([executable, "login", "status"], repo, os.environ, 5,
                               on_chunk=capture)
    status = "UNKNOWN"
    if b"not logged in" in output.lower():
        status = "LOGIN_REQUIRED"
    elif process["status"] == "PASS" and b"logged in" in output.lower():
        status = "SIGNED_IN_UNVERIFIED"
    return {"executable": executable, "authentication": status}


def require_login(cli):
    if cli["authentication"] == "LOGIN_REQUIRED":
        raise RuntimeBlocked("CLI_LOGIN_REQUIRED", "Codex CLI sign-in is required")


def require_process(process, label):
    if process.get("blocker") in AUTH_BLOCKERS:
        raise RuntimeBlocked(process["blocker"], "Codex CLI authentication or access was rejected")
    engine.require(process["status"] == "PASS", f"{label} {process['status']}")


def select(*, tools, delegated, scoped, cli, headless_authorized, headless_turn, write):
    """Native tools and permissions come from the calling host surface."""
    available = NATIVE_TOOLS.issubset(tools) and delegated and scoped
    if not write:
        return "inspect-only"
    if available:
        return "native"
    if (headless_authorized and headless_turn == "passed"
            and cli["authentication"] == "SIGNED_IN_UNVERIFIED"):
        return "headless"
    return "portable"


def report(args):
    repo = args.repo.resolve()
    root = Path(engine.git(repo, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    engine.require(root == repo, "use the repository root")
    write = not args.read_only and os.access(repo, os.W_OK)
    cli = cli_status(args.codex, repo) if args.probe_cli else {
        "executable": shutil.which(args.codex), "authentication": "NOT_PROBED"}
    if args.headless_turn == "auth-blocked":
        cli["authentication"] = "AUTH_REJECTED"
    mode = select(tools=set(args.native_tool), delegated=args.allow_delegation,
                  scoped=args.native_scope_ready, cli=cli,
                  headless_authorized=args.authorize_headless, headless_turn=args.headless_turn,
                  write=write)
    return {"adapter": mode, "filesystem_write_hint": write,
            "native": {"host_observed_tools": sorted(set(args.native_tool)),
                       "delegation_authorized": args.allow_delegation,
                       "scope_enforceable": args.native_scope_ready},
            "cli": cli}


def native_request(args):
    """Describe an active portable lease for the host's real worker API."""
    state = args.state.absolute()
    engine.require(state == state.resolve() and state.is_file(), "use an existing checkpoint without symlinks")
    repo = args.repo.resolve()
    engine.require(repo not in state.parents, "checkpoint must be external to the repository")
    with engine.lock(state):
        doc = engine.load(state)
        current = engine.replay(doc)
        snapshot = engine.tree_snapshot(repo, doc["schema_version"])
        active = current["active"]
        engine.require(active is not None and active["lease"] == args.lease, "active lease required")
        engine.require(snapshot == active["snapshot"], "checkout differs from the active lease")
        graph = engine.validate_graph(doc["contract"], doc["graph"])
        node = graph[active["node"]]
        engine.require(node["primitive_id"] != "verify", "verification belongs to the pinned oracle")
        contract = doc["contract"]
        deadline = current["started"] + contract["budgets"]["wall_seconds"]
        engine.require(engine.timestamp() < deadline, "lease deadline exceeded")
        return {"node": node["id"], "lease": args.lease, "base_revision": contract["base_revision"],
                "contract_digest": engine.digest(contract), "objective": contract["objective"],
                "candidate_revision": engine.head(repo), "instruction": node["inputs"].get("instruction"), "acceptance": contract["acceptance"],
                "write_scope": node["write_scope"], "excluded": contract["scope_out"],
                "deadline_utc_epoch": deadline}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    route = sub.add_parser("route")
    route.add_argument("--repo", type=Path, default=Path.cwd())
    route.add_argument("--codex", default="codex")
    route.add_argument("--read-only", action="store_true", help="host or user permits inspection only")
    route.add_argument("--probe-cli", action="store_true")
    route.add_argument("--native-tool", action="append", default=[])
    route.add_argument("--allow-delegation", action="store_true")
    route.add_argument("--native-scope-ready", action="store_true")
    route.add_argument("--authorize-headless", action="store_true")
    route.add_argument("--headless-turn", choices=["unknown", "passed", "auth-blocked"], default="unknown")
    native = sub.add_parser("native-request")
    native.add_argument("--repo", type=Path, default=Path.cwd())
    native.add_argument("--state", type=Path, required=True)
    native.add_argument("--lease", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(report(args) if args.command == "route" else native_request(args), indent=2))
        return 0
    except (ValueError, OSError, engine.subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
