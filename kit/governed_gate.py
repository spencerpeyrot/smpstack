#!/usr/bin/env python3
"""Combine exact-commit oracle evidence and separate owner review for a trusted publisher."""
import argparse
import json
from pathlib import Path
import sys

import engine

CONTEXT = "smpstack/independent-acceptance"


def decision(contract, contract_digest, revision, report, review, owners):
    """Inputs must come from the external verifier and trusted review source."""
    engine.validate_contract(contract)
    engine.require(engine.hexhash(contract_digest) and engine.digest(contract) == contract_digest
                   and engine.revision(revision), "trusted contract or revision pin mismatch")
    require_checks = {item["oracle_id"] for item in contract["acceptance"] if item["required"]}
    evidence = report["evidence"]
    engine.require(report["contract_digest"] == contract_digest
                   and report["candidate"] == evidence["candidate"] == revision
                   and evidence["oracle_digest"] == contract["oracle_digest"], "oracle evidence pin mismatch")
    checks = {}
    for check in evidence["checks"]:
        check_id = check["id"]
        engine.require(engine.identifier(check_id) and check_id not in checks, "invalid or duplicate check")
        checks[check_id] = check["status"]
    state = "pending"
    if report["status"] == "FAIL" and evidence["status"] == "FAIL":
        state = "failure"
    if (report["status"] in ("PASS", "NEEDS_APPROVAL") and evidence["status"] == "PASS"
            and all(checks.get(check) == "PASS" for check in require_checks)
            and all(status in ("PASS", "FAIL") for status in checks.values())
            and review is not None):
        engine.exact(review, "revision reviewer verdict")
        engine.require(review["revision"] == revision and review["reviewer"] in owners
                       and engine.nonempty(review["reviewer"]), "stale or unauthorized review")
        engine.require(review["verdict"] in ("APPROVED", "CHANGES_REQUESTED"), "invalid review verdict")
        state = "success" if review["verdict"] == "APPROVED" else "failure"
    return {"candidate": revision, "contract_digest": contract_digest, "context": CONTEXT,
            "state": state}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for filename in ("contract", "report", "review"):
        parser.add_argument("--" + filename, type=Path, required=filename != "review")
    parser.add_argument("--contract-digest", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--owner", action="append", required=True)
    args = parser.parse_args()
    try:
        result = decision(engine.load(args.contract), args.contract_digest, args.revision,
                          engine.load(args.report), engine.load(args.review) if args.review else None,
                          frozenset(args.owner))
        print(json.dumps(result, indent=2))
        return 0 if result["state"] == "success" else 1
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(json.dumps({"state": "pending", "reason": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
