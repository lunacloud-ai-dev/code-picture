# ADR 0010: The commands are called `luna-app-codepicture`

- **Status:** Accepted
- **Date:** 2026-12-27
- **Deciders:** Emre
- **Amends:** the command names in [ADR 0003](0003-local-worktree-and-claude-code-command.md),
  [ADR 0006](0006-code-picture-for-claude-and-copilot.md) and
  [ADR 0008](0008-code-picture-for-gemini-and-antigravity.md)

## Context

The agent command was `/code-picture` and the terminal command `codepicture`. Emre asked for both
to be called `luna-app-codepicture`. People already have both installed, and GitHub Action
workflows in other repositories call `codepicture`. Earlier ADRs keep the names they were written
with.

## Decision 1: what changes and what does not

| Changes to `luna-app-codepicture` | Stays |
|---|---|
| Agent command and its skill folder | Product name CodePicture, repository, site address |
| Terminal command, its help and its message prefix | Python package and module `codepicture`, extras, release files |
| Launcher written by `install.py` | `[tool.codepicture]`, `.codepicture.toml`, `CODEPICTURE_*` variables |
| | `.github/workflows/codepicture.yml` and its contents |

`--version` still prints `codepicture X.Y.Z`: it names the package, and every `install.py` up to
v0.13.3 compares that line before it accepts a new release.

## Decision 2: `codepicture` stays as a second name in the terminal

The wheel has two entry points and the installer writes two launchers, with no warning for the old
one. The Action workflow keeps calling `codepicture`, so the same file works with every release it
can pin, and existing copies need no change. Removing the old name later is a breaking change.

## Decision 3: `install-skill` removes the old agent command

An alias here would list two commands that do the same. After it writes the new skill,
`install-skill` deletes `code-picture/SKILL.md` next to it, but only if its SHA-256 is that of a
version we shipped. Edited copies and links are kept and reported, also with `--force`. The folder
goes only when it is empty.

## Consequences

- Until people run `install-skill` again, their old `/code-picture` keeps working through the old
  terminal name.
- An `install.py` from before the rename does not know the new launcher. Running the new one adds
  it, even when the version is already installed. `install-skill` says so when the command is not
  on the PATH.
- Agent permissions given for `codepicture` (such as Copilot's `--allow-tool`) do not cover the
  new name and must be given again.
