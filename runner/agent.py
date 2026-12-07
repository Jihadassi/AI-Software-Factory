import os
import signal
import subprocess
import tempfile
from pathlib import Path

from git_handler import WORKSPACE, prepare_branch, push_branch

TIMEOUT = 30 * 60


def run_task(issue_number, specification):
    result = {
        "issue_number": issue_number,
        "branch": f"issue-{issue_number}",
        "status": "STUCK",
        "message": ""
    }

    try:
        prepare_branch(issue_number)

        prompt = f"""
        Implement GitHub issue #{issue_number}.

        Specification and conversation:
        {specification}

        Instructions:
        - Implement only the approved task.
        - Ask instead of guessing.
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
                    if k != "RUNNER_TOKEN"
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

        status = message.splitlines()[0].strip()

        if status not in ("DONE", "QUESTION", "STUCK"):
            raise RuntimeError("Invalid agent response")

        push_branch(issue_number)

        result["status"] = status
        result["message"] = message

    except Exception as error:
        result["message"] = str(error)

    return result
