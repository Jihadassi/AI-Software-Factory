
import os
import signal
import subprocess
import tempfile
from pathlib import Path

from git_handler import WORKSPACE, git, prepare_branch, push_branch

TIMEOUT = 30 * 60
TEST_TIMEOUT = 120
PYTHON = WORKSPACE / "bilwebapp/.venv/bin/python"

def is_test_file(path):
    parts = Path(path).parts
    name = Path(path).name

    return (
        "tests" in parts
        or "test" in parts
        or name.startswith("test_")
        or name.endswith("_test.py")
    )

def is_code_file(path):
    return (
        not is_test_file(path)
        and not path.startswith(".github/")
        and Path(path).suffix in (
            ".py", ".js", ".html", ".css", ".sql"
        )
    )

def check_changes(start_commit):
    changed = set(
        git("diff", "--name-only", start_commit).splitlines()
    )

    untracked = set(
        git("ls-files", "--others", "--exclude-standard").splitlines()
    )

    changed.update(untracked)

    code_changes = sorted(
        path for path in changed
        if is_code_file(path)
    )

    pr_changes = set(
        git("diff", "--name-only", "origin/main").splitlines()
    )

    pr_changes.update(untracked)

    existing = set(
        git("ls-tree", "-r", "--name-only", "origin/main").splitlines()
    )

    flagged_files = sorted(
        path for path in pr_changes
        if path.startswith(".github/")
        or (path in existing and is_test_file(path))
    )

    return code_changes, flagged_files

def run_tests():
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in (
            "RUNNER_TOKEN",
            "GITHUB_TOKEN",
            "GH_TOKEN"
        )
    }

    completed = subprocess.run(
        [
            str(PYTHON),
            "-m", "unittest", "discover",
            "-s", "bilwebapp/tests",
            "-v"
        ],
        cwd=WORKSPACE,
        capture_output=True,
        text=True,
        timeout=TEST_TIMEOUT,
        env=environment
    )

    output = (
        completed.stdout + "\n" + completed.stderr
    ).strip()

    passed = (
        completed.returncode == 0
        and "Ran 0 tests" not in output
    )

    return passed, output

def run_task(issue_number, specification):
    result = {
        "issue_number": issue_number,
        "branch": f"issue-{issue_number}",
        "status": "STUCK",
        "message": "",
        "test_results": "",
        "flagged": False,
        "flagged_files": []
    }

    branch_prepared = False

    try:
        prepare_branch(issue_number)
        branch_prepared = True

        start_commit = git("rev-parse", "HEAD")

        prompt = f"""
The repository owner has already approved this task.
The workflow only dispatches approved tasks.
Any approval-pending text in the specification is historical.
Do not ask for approval again.
Ask questions only when actual requirements are unclear.


        Implement GitHub issue #{issue_number}.

        Specification and conversation:
        {specification}

        Instructions:
        - Implement only the approved task.
        - Ask instead of guessing.
        - Read the latest owner feedback in the conversation.
        - If the task is sent back for review corrections,
          continue the existing implementation on this branch.
        - Preserve existing functionality.
        - Write and run relevant tests.
        - Do not commit, push or create pull requests.
        - Do not switch branches.

        Start your final response with exactly one status:
        DONE, QUESTION or STUCK.

        On the following lines, provide your summary,
        test results, question or explanation.
        """

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "result.txt"

            process = subprocess.Popen(
                [
                    "codex",
                    "--ask-for-approval", "never",
                    "exec",
                    "--sandbox", "workspace-write",
                    "--output-last-message", str(output),
                    prompt
                ],
                cwd=WORKSPACE,
                start_new_session=True,
                env={
                    k: v for k, v in os.environ.items()
                    if k not in (
                        "RUNNER_TOKEN",
                        "GITHUB_TOKEN",
                        "GH_TOKEN"
                    )
                }
            )

            try:
                process.wait(timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                raise RuntimeError("30-minute timeout")

            if process.returncode != 0:
                raise RuntimeError("Codex failed")

            message = output.read_text().strip()

        lines = message.splitlines()
        status = lines[0].strip() if lines else ""

        if status not in ("DONE", "QUESTION", "STUCK"):
            raise RuntimeError("Invalid agent response")

        result["message"] = message

        if status == "DONE":
            code_changes, flagged_files = check_changes(
                start_commit
            )

            result["flagged"] = bool(flagged_files)
            result["flagged_files"] = flagged_files

            if not code_changes:
                raise RuntimeError(
                    "Runner check failed: "
                    "No new code changes detected in this run."
                )

            result["message"] += (
                "\n\n## Code changes in this run\n\n"
                + "\n".join(
                    f"- {path}" for path in code_changes
                )
            )

            passed, test_output = run_tests()

            result["test_results"] = test_output

            result["message"] += (
                "\n\n## Independent runner test results\n\n"
                f"```\n{test_output}\n```"
            )

            if not passed:
                raise RuntimeError(
                    "Runner check failed: Tests did not pass."
                )

            if flagged_files:
                result["message"] += (
                    "\n\n## WARNING: Flagged\n\n"
                    "The agent changed existing tests or .github/.\n"
                    "Manual review is required.\n\n"
                    + "\n".join(
                        f"- {path}" for path in flagged_files
                    )
                )

            push_branch(issue_number)

        elif status == "QUESTION":
            push_branch(issue_number)

        result["status"] = status

    except Exception as error:
        result["status"] = "STUCK"
        result["message"] += f"\n{error}"

    finally:
        if branch_prepared:
            try:
                if git("status", "--porcelain"):
                    raise RuntimeError(
                        "Uncommitted changes preserved. "
                        "Manual review required."
                    )

                git("switch", "main")

            except Exception as error:
                result["status"] = "STUCK"
                result["message"] += f"\n{error}"

    return result