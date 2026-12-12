import json
import os
import re
import stat
import subprocess
import tempfile
import uuid
from pathlib import Path

from git_handler import WORKSPACE, git, prepare_branch, push_branch

TIMEOUT = 30 * 60
TEST_TIMEOUT = 120

AGENT_IMAGE = "ai-factory-codex:0.174.0"
AGENT_NETWORK = "ai-factory-net"
OLLAMA_URL = "http://ai-factory-ollama:11434/v1"
MODEL = "qwen3:4b-instruct-2507-q4_K_M"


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


def validate_path(path):
    parts = Path(path).parts

    if not parts or parts[0] not in ("bilwebapp", ".github"):
        raise RuntimeError(f"Forbidden path: {path}")

    if Path(path).is_absolute() or ".." in parts:
        raise RuntimeError(f"Unsafe path: {path}")

    if any(part.lower() == ".git" for part in parts):
        raise RuntimeError(f"Forbidden Git directory: {path}")


def read_regular_file(path):
    info = path.lstat()

    if not stat.S_ISREG(info.st_mode):
        raise RuntimeError(f"Unsafe file: {path}")

    if info.st_nlink != 1:
        raise RuntimeError(f"Hard link rejected: {path}")

    return path.read_bytes()


def safe_host_path(relative_path):
    validate_path(relative_path)

    current = WORKSPACE

    for part in Path(relative_path).parts:
        current = current / part

        if current.is_symlink():
            raise RuntimeError(f"Symbolic link rejected: {current}")

    return current


def tracked_snapshot():
    completed = subprocess.run(
        [
            "git", "ls-files", "-z", "--",
            "bilwebapp", ".github"
        ],
        cwd=WORKSPACE,
        capture_output=True,
        check=True,
        timeout=120
    )

    snapshot = {}

    for raw_path in completed.stdout.split(b"\0"):
        if not raw_path:
            continue

        relative_path = os.fsdecode(raw_path)
        source = safe_host_path(relative_path)

        snapshot[relative_path] = read_regular_file(source)

    return snapshot


def write_snapshot(snapshot, directory):
    for relative_path, content in snapshot.items():
        validate_path(relative_path)

        destination = directory / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)


def raise_walk_error(error):
    raise error


def workspace_snapshot(directory, original):
    snapshot = {}

    for root, directories, files in os.walk(
        directory,
        followlinks=False,
        onerror=raise_walk_error
    ):
        for name in directories:
            path = Path(root) / name

            if path.is_symlink():
                raise RuntimeError(f"Unsafe directory: {path}")

            validate_path(str(path.relative_to(directory)))

        for name in files:
            path = Path(root) / name
            relative_path = str(path.relative_to(directory))

            validate_path(relative_path)

            snapshot[relative_path] = read_regular_file(path)

    new_paths = sorted(set(snapshot) - set(original))

    if new_paths:
        completed = subprocess.run(
            ["git", "check-ignore", "--no-index", "-z", "--stdin"],
            cwd=WORKSPACE,
            input=b"".join(
                os.fsencode(path) + b"\0"
                for path in new_paths
            ),
            capture_output=True,
            timeout=120
        )

        if completed.returncode not in (0, 1):
            raise RuntimeError("Git ignore check failed")

        for raw_path in completed.stdout.split(b"\0"):
            if raw_path:
                snapshot.pop(os.fsdecode(raw_path), None)

    protected_names = {
        ".gitignore",
        ".gitattributes",
        ".gitmodules",
        ".gitconfig"
    }

    for path in set(original) | set(snapshot):
        if Path(path).name.lower() in protected_names:
            if original.get(path) != snapshot.get(path):
                raise RuntimeError(
                    f"Git configuration change rejected: {path}"
                )

    return snapshot


def apply_changes(original, updated):
    changed_paths = sorted(
        path
        for path in set(original) | set(updated)
        if original.get(path) != updated.get(path)
    )

    for relative_path in changed_paths:
        destination = safe_host_path(relative_path)

        if relative_path in original:
            if read_regular_file(destination) != original[relative_path]:
                raise RuntimeError(
                    f"Host file changed unexpectedly: {relative_path}"
                )

        elif destination.exists():
            raise RuntimeError(
                f"Refusing to overwrite local file: {relative_path}"
            )

    for relative_path in changed_paths:
        destination = safe_host_path(relative_path)

        if relative_path not in updated:
            destination.unlink()

        else:
            destination.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            destination.write_bytes(updated[relative_path])


def docker_run(network, mounts, command, timeout):
    container_name = f"factory-{uuid.uuid4().hex}"

    arguments = [
        "docker", "run",
        "--name", container_name,
        "--network", network,
        "--user", "1000:1000",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--workdir", "/workspace",
        "-e", "PYTHONDONTWRITEBYTECODE=1"
    ]

    for source, target in mounts:
        arguments.extend([
            "--mount",
            f"type=bind,source={source},target={target}"
        ])

    arguments.extend([AGENT_IMAGE, *command])

    try:
        completed = subprocess.run(
            arguments,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        return completed

    finally:
        cleanup = subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True,
            text=True,
            timeout=60
        )

        if (
            cleanup.returncode != 0
            and "No such container" not in cleanup.stderr
        ):
            raise RuntimeError(
                f"Container cleanup failed: {cleanup.stderr}"
            )


def run_agent(directory, output_directory, prompt):
    # Fresh configuration for every task: no host login, MCP or credentials.
    # Model metadata follows Ollama's Codex launcher (v0.40.13).
    # Use direct tools, without freeform patch or parallel tool calls.
    catalog = {"models": [{
        "slug": MODEL,
        "display_name": MODEL,
        "context_window": 16384,
        "shell_type": "default",
        "visibility": "list",
        "supported_in_api": True,
        "priority": 0,
        "truncation_policy": {"mode": "bytes", "limit": 10000},
        "input_modalities": ["text"],
        "base_instructions": (
            "You are a coding agent working in /workspace. "
            "Use the supplied shell tools to inspect and modify actual files. "
            "Use small targeted edits and verify them by reading the changed files. "
            "Do not merely describe changes or invent test results. "
            "Follow the approved task and ask only if required information is missing."
        ),
        "support_verbosity": False,
        "supports_parallel_tool_calls": False,
        "supports_reasoning_summary_parameter": False,
        "supported_reasoning_levels": [],
        "default_reasoning_level": None,
        "experimental_supported_tools": [],
        "apply_patch_tool_type": None,
        "include_apps_usage_instructions": False,
        "tool_mode": "direct"
    }]}
    (output_directory / "models.json").write_text(
        json.dumps(catalog), encoding="utf-8"
    )
    config = f"""
model = "{MODEL}"
model_provider = "local_ollama"
model_context_window = 16384
model_catalog_json = "/result/models.json"
model_reasoning_effort = "none"
web_search = "disabled"
approval_policy = "never"
sandbox_mode = "danger-full-access"

[model_providers.local_ollama]
name = "Local Ollama"
base_url = "{OLLAMA_URL}"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
"""
    (output_directory / "config.toml").write_text(config, encoding="utf-8")

    completed = docker_run(
        AGENT_NETWORK,
        [(directory, "/workspace"), (output_directory, "/result")],
        [
            "env", "CODEX_HOME=/result",
            "codex", "exec", "--skip-git-repo-check",
            "--sandbox", "danger-full-access",
            "--json", "--output-last-message", "/result/final.txt",
            prompt
        ],
        TIMEOUT
    )

    commands = []
    errors = []
    completed_items = []
    for line in completed.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        item = event.get("item", {})
        if event.get("type") == "item.completed":
            completed_items.append(str(item.get("type", "unknown")))
        if event.get("type") == "item.completed" and item.get("type") == "command_execution":
            commands.append(
                f"{item.get('command', '')[:300]} (exit {item.get('exit_code')})"
            )
        elif event.get("type") in ("error", "turn.failed"):
            errors.append(str(event.get("message", event.get("error", "")))[:1000])

    evidence = "\n\n## Codex command execution\n" + (
        "\n".join(commands[-20:]) if commands else "No completed shell commands recorded."
    )
    evidence += "\nCompleted item types: " + (", ".join(completed_items[-30:]) or "none")
    if errors:
        evidence += "\n" + "\n".join(errors[-5:])

    if completed.returncode != 0:
        raise RuntimeError("Codex failed:\n" + completed.stderr[-4000:] + evidence)

    final_file = output_directory / "final.txt"
    if not final_file.is_file():
        raise RuntimeError("Codex returned no final message." + evidence)
    message = read_regular_file(final_file).decode("utf-8").strip()
    if not message:
        raise RuntimeError("Codex returned an empty final message." + evidence)
    return message + evidence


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


def run_tests(snapshot):
    with tempfile.TemporaryDirectory(
        prefix="factory-tests-"
    ) as directory:

        test_directory = Path(directory)

        write_snapshot(snapshot, test_directory)

        completed = docker_run(
            "none",
            [(test_directory, "/workspace")],
            [
                "python",
                "-m", "unittest", "discover",
                "-s", "bilwebapp/tests",
                "-v"
            ],
            TEST_TIMEOUT
        )

        output = (
            completed.stdout + "\n" + completed.stderr
        ).strip()

        test_counts = re.findall(
            r"(?m)^Ran (\d+) tests? in ",
            output
        )

        passed = (
            completed.returncode == 0
            and bool(test_counts)
            and int(test_counts[-1]) > 0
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

        original = tracked_snapshot()

        prompt = f"""
Implement GitHub issue #{issue_number}.

Project files (relative to /workspace):
{chr(10).join(sorted(original))}

Specification and conversation:
{specification}

Instructions:
- Implement only the approved task.
- Use shell and file editing tools to make real changes before reporting DONE.
- The current directory is /workspace; project files are under bilwebapp/.
- Treat previous agent reports as history, not evidence that changes exist.
- Ask instead of guessing.
- Read the latest owner feedback in the conversation.
- Continue the existing implementation for review corrections.
- Preserve existing functionality.
- Work on the bilwebapp project.
- Write and run relevant tests.
- Use Python directly, not a local virtual environment.
- Do not install dependencies.
- Do not create Git repositories.
- Do not commit, push or create pull requests.
- Do not switch branches.
- Do not attempt to access external services or credentials.

Start your final response with exactly one status:
DONE, QUESTION or STUCK.

On the following lines, provide your summary,
test results, question or explanation.
"""

        with tempfile.TemporaryDirectory(
            prefix=f"factory-issue-{issue_number}-"
        ) as directory:

            task_directory = Path(directory)
            agent_directory = task_directory / "workspace"
            output_directory = task_directory / "result"

            agent_directory.mkdir()
            output_directory.mkdir()

            write_snapshot(original, agent_directory)

            message = run_agent(
                agent_directory,
                output_directory,
                prompt
            )

            lines = message.splitlines()
            status = lines[0].strip() if lines else ""

            result["message"] = message

            if status not in ("DONE", "QUESTION", "STUCK"):
                raise RuntimeError("Invalid agent response")

            updated = workspace_snapshot(
                agent_directory,
                original
            )

            apply_changes(original, updated)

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

            passed, test_output = run_tests(updated)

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

    except subprocess.TimeoutExpired as error:
        result["status"] = "STUCK"
        result["message"] += (
            f"\nTimeout after {error.timeout} seconds."
        )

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
