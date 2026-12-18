"""Check the complete history reachable from HEAD for private information."""

import argparse
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path


HOME_PATH = re.compile(
    rb"(?<![\w./-])(?:file://)?(/(?:Users|home)/[^\s`\"'<>()[\]{}:;]+)"
)
AGENT_TEMP_PATH = re.compile(rb"(?<![\w./-])/(?:private/)?tmp/claude-[0-9]+/")
ILLUSTRATIVE_PATH = b"/Users/name/documents/file.tex"
OWNER_NAME = b"nathan lane"
NOREPLY_DOMAIN = b"users.noreply.github.com"
LOCAL_AGENT_FILE = b"CLAUDE.md"
LOCAL_REPORTS = {
    b"docs/LOCAL_FORK_TEMPLATE_AUDIT_2026-05-27.md",
    b"notes/ADOPTER-DEFECT-REPORT-2026-08-11.md",
    b"notes/baseline-grid-decision-brief.md",
}


def git(*args):
    return subprocess.run(
        ["git", "--no-replace-objects", *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def load_private_values(path):
    if path is None:
        return ()
    groups = json.loads(path.read_text())
    if not isinstance(groups, dict) or any(
        not isinstance(group, list) for group in groups.values()
    ):
        raise ValueError("Expected private value lists")
    values = [value for group in groups.values() for value in group]
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError("Expected nonempty private values")
    return tuple(value.encode().lower() for value in values)


def check_content(data, oid, findings, private_values):
    if any(match.group(1) != ILLUSTRATIVE_PATH for match in HOME_PATH.finditer(data)):
        findings["absolute home path"].add(oid)
    if AGENT_TEMP_PATH.search(data):
        findings["local agent path"].add(oid)
    if private_values:
        lowered = data.lower()
        if any(value in lowered for value in private_values):
            findings["private value"].add(oid)


def check_history(private_values):
    findings = defaultdict(set)
    trees = set()
    blobs = set()

    # Lowercase name/email format codes read the original commit identities.
    # Mailmap display aliases must not conceal historical personal addresses.
    history = git(
        "log",
        "--no-use-mailmap",
        "-z",
        "--format=%H%x00%T%x00%an%x00%ae%x00%cn%x00%ce%x00%B",
        "HEAD",
    ).split(b"\0")[:-1]
    if len(history) % 7:
        raise ValueError("Invalid history data")

    for offset in range(0, len(history), 7):
        (
            commit,
            tree,
            author,
            email,
            committer,
            commit_email,
            message,
        ) = history[offset : offset + 7]
        trees.add(tree)
        check_content(message, commit, findings, private_values)
        if private_values:
            check_content(
                b"\n".join((author, email, committer, commit_email)),
                commit,
                findings,
                private_values,
            )
        for name, address in ((author, email), (committer, commit_email)):
            if (
                name.strip().lower() == OWNER_NAME
                and address.lower().rpartition(b"@")[2] != NOREPLY_DOMAIN
            ):
                findings["owner email"].add(commit)

    for tree in sorted(trees):
        entries = git("ls-tree", "-r", "-z", tree.decode("ascii")).split(b"\0")
        for entry in entries[:-1]:
            metadata, path = entry.split(b"\t", 1)
            _, object_type, oid = metadata.split()
            if object_type == b"blob":
                blobs.add(oid)

            name = path.rpartition(b"/")[2]
            if (
                name == b".env" or name.startswith(b".env.")
            ) and not name.endswith(b".example"):
                findings["environment file"].add(tree)
            if path.endswith(b".log") or path.startswith(b"tests/compilation/logs/"):
                findings["generated log"].add(tree)
            if path in LOCAL_REPORTS or path.startswith(
                (b"docs/handoff/", b"tmp/ai-plans/")
            ):
                findings["local working material"].add(tree)
            if (
                name == LOCAL_AGENT_FILE
                or path == b".claude/settings.local.json"
                or path.startswith((b".claude/worktrees/", b".codex/"))
            ):
                findings["local agent state"].add(tree)
            if private_values:
                check_content(path, tree, findings, private_values)

    # Reading every unique blob catches private content even when a commit
    # introduced it and a later commit deleted it or it appeared in a merge.
    for oid in sorted(blobs):
        data = git("cat-file", "blob", oid.decode("ascii"))
        check_content(data, oid, findings, private_values)

    return findings, len(trees), len(blobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-values", type=Path, help="private JSON value lists")
    args = parser.parse_args()
    try:
        if git("rev-parse", "--is-shallow-repository").strip() != b"false":
            print("Privacy check requires complete Git history.")
            return 2
        findings, trees, blobs = check_history(load_private_values(args.private_values))
    except (OSError, subprocess.CalledProcessError, ValueError):
        print("Privacy check could not inspect Git history.")
        return 2

    # Never print private paths or email values in public CI logs.
    for category, objects in sorted(findings.items()):
        print(f"Privacy check failed: {category} in {len(objects)} object(s).")
        print(f"Example object: {min(objects).decode('ascii')}")
    print(f"Privacy check inspected {trees} trees and {blobs} file contents.")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
