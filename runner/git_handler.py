import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORKSPACE = REPO.parent / "factory-workspace"


def git(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=WORKSPACE,
        text=True,
        stderr=subprocess.STDOUT,
        timeout=120
    ).strip()


def prepare_branch(issue_number):
    branch = f"issue-{issue_number}"

    if not WORKSPACE.exists():
        subprocess.run(
            ["git", "clone", git_remote(), str(WORKSPACE)],
            check=True,
            timeout=120
        )

    if git("status", "--porcelain"):
        raise RuntimeError("Workspace contains uncommitted changes")

    git("fetch", "origin")

    if git("branch", "--list", branch):
        git("switch", branch)
    elif git("branch", "-r", "--list", f"origin/{branch}"):
        git("switch", "-c", branch, f"origin/{branch}")
    else:
        git("switch", "-c", branch, "origin/main")

    return branch


def git_remote():
    return subprocess.check_output(
        ["git", "remote", "get-url", "origin"],
        cwd=REPO,
        text=True
    ).strip()


def push_branch(issue_number):
    branch = f"issue-{issue_number}"

    if git("status", "--porcelain"):
        git("add", "-A")
        git("commit", "-m", f"Implement issue #{issue_number}")

    git("push", "-u", "origin", branch)
