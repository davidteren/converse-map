# Intent review: Codex setup in the README

- **Run:** 20261023-235814-a955b2e3
- **Branch:** cursor/readme-codex-mcp-ac29
- **Head:** f9b37d2
- **Context:** review
- **Scope:** `README.md` against `b7956eb`
- **Intent:** Add OpenAI Codex next to Claude Code and Grok. Keep the OpenRouter key out of config files, and keep the client from writing a file into the repo.

Lens team:

- predictability: always on
- simplicity: always on
- convention: `AGENTS.md` applies, and the Claude Code and Grok paragraphs are the sibling pattern
- experience: skipped. The diff is README prose, not a UI surface
- architecture: skipped. The diff does not change Python structure

## Findings

No findings. All selected lenses returned clean (3 lenses, 1 file reviewed).

## Tensions

None.

## Observations

None from the lenses.

## Coverage

| Lens | Status |
|---|---|
| predictability | clean |
| simplicity | clean |
| convention | clean |
| experience | skipped |
| architecture | skipped |

Confidence suppressions: none. Untracked files: none. The convention lens ran on the session model because the mid-tier model was unavailable.

## Verdict

Ready.
