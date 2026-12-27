"""`luna-app-codepicture install-skill`: install the agent skill (ADR 0006, ADR 0008, ADR 0010)."""

from __future__ import annotations

import contextlib
import hashlib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

AGENTS = ("claude", "copilot", "gemini", "antigravity", "all")
SCOPES = ("user", "project")
SKILL_NAME = "luna-app-codepicture"
OLD_SKILL_NAME = "code-picture"
# SHA-256 of every `/code-picture` SKILL.md a release shipped, so only unedited copies go.
_OLD_SKILLS = frozenset(
    {
        "75149738376f65aeabb858b80063b9d1fd943fba8f184bb08d2385a3d0a7cd6b",  # v0.4.0, v0.5.0
        "8a24751b4e633f01ad42b1a8c49285be87ca883989d8f408a836cab451667f34",  # v0.6.0
        "d1f4b3da29982877b61c5fa6ae5c5f7a3f89b77fbb9def9538cb6937ebba4d2b",  # v0.7.0 to v0.11.0
        "4e783f77d03b245b19721c80c445cb9ef9932570cc49107401b1fa97e3c7d0b2",  # v0.11.1 to v0.12.0
        "1403ec410364a4c0cb8abe84868be2f8994a8b90b60b5c0da04bd30cc8fe766e",  # v0.12.1 to v0.13.3
    }
)

_USER_DIRS: dict[str, tuple[str, ...]] = {
    "claude": (".claude", "skills"),
    "copilot": (".copilot", "skills"),
    "gemini": (".gemini", "skills"),
    "antigravity": (".gemini", "config", "skills"),
}
_PROJECT_DIRS: dict[str, tuple[str, ...]] = {
    "claude": (".claude", "skills"),
    "copilot": (".github", "skills"),
    "gemini": (".gemini", "skills"),
    "antigravity": (".agents", "skills"),
}


class SkillError(Exception):
    """The skill could not be installed. The CLI exits with status 2."""


@dataclass(frozen=True)
class Installed:
    path: Path
    state: str  # "written", "unchanged" or "replaced"; for the old skill "removed" or "kept"


def skill_text() -> str:
    """The packaged `SKILL.md`."""
    source = resources.files("codepicture") / "assets" / "skill" / SKILL_NAME / "SKILL.md"
    return source.read_text("utf-8")


def targets(agent: str, scope: str, *, home: Path, project_root: Path | None) -> list[Path]:
    """Where `install-skill` writes for one `--agent` and `--scope`."""
    if agent not in AGENTS:
        raise SkillError(f"unknown agent {agent!r}; choose from {', '.join(AGENTS)}")
    agents: tuple[str, ...]
    if scope == "user":
        base, dirs = home, _USER_DIRS
        agents = tuple(_USER_DIRS) if agent == "all" else (agent,)
    elif scope == "project":
        if project_root is None:
            raise SkillError("--scope project needs a git repository")
        # Two copies for `all`: `.claude/skills` covers Claude Code and Copilot, while
        # `.agents/skills` covers Antigravity and Gemini CLI without adding redundant
        # `.github/skills` or `.gemini/skills` copies (ADR 0006, ADR 0008).
        base, dirs = project_root, _PROJECT_DIRS
        agents = ("claude", "antigravity") if agent == "all" else (agent,)
    else:
        raise SkillError(f"unknown scope {scope!r}; choose from {', '.join(SCOPES)}")
    return [base.joinpath(*dirs[name], SKILL_NAME, "SKILL.md") for name in agents]


def install(paths: list[Path], *, force: bool) -> list[Installed]:
    """Write the skill to every path. Refuses all writes if any target has local edits."""
    text = skill_text()
    states: list[str] = []
    blocked: list[Path] = []
    for path in paths:
        if not path.exists():
            states.append("written")
            continue
        try:
            current = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise SkillError(f"cannot read {path}: {exc}") from exc
        if current == text:
            states.append("unchanged")
        else:
            states.append("replaced")
            blocked.append(path)
    if blocked and not force:
        names = ", ".join(str(path) for path in blocked)
        raise SkillError(f"{names} differs from this version's skill; rerun with --force")
    for path, state in zip(paths, states, strict=True):
        if state != "unchanged":
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
            except OSError as exc:
                raise SkillError(f"cannot write {path}: {exc}") from exc
    return [Installed(path, state) for path, state in zip(paths, states, strict=True)]


def remove_old(paths: list[Path]) -> list[Installed]:
    """Remove the `/code-picture` skill next to each new one, if it is exactly as we shipped it.

    Edited copies and links are kept and reported: they are the user's own. The folder goes
    only when nothing else is in it.
    """
    results = []
    for path in paths:
        folder = path.parent.with_name(OLD_SKILL_NAME)
        old = folder / path.name
        if not old.is_file():
            continue
        try:
            # A git checkout on Windows can have turned the line ends of a project copy.
            digest = hashlib.sha256(old.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if digest not in _OLD_SKILLS or old.is_symlink() or folder.is_symlink():
                results.append(Installed(old, "kept"))
                continue
            old.unlink()
        except OSError as exc:
            raise SkillError(f"cannot remove {old}: {exc}") from exc
        with contextlib.suppress(OSError):
            folder.rmdir()
        results.append(Installed(old, "removed"))
    return results
