# Skill Evaluation Rubric (Useful, Safe & Issue-Free)

Apply these four gates when ranking or recommending any local, Marketplace, or community Agent Skill.

## Gate 1: Task Relevance

- **Strong match**: Skill `name` and positive `description` directly cover the user's domain, file types, or CLI tools.
- **Weak / tangential match**: Generic advice skill that only overlaps on broad terms ("code", "review", "help"). Prefer narrower, deterministic skills with bundled `scripts/`.

## Gate 2: Negative-Trigger Disqualification

- Always inspect the skill's `"Don't use for..."` / `"Do not use for..."` clause.
- If the user's task matches an excluded use case, disqualify that candidate and follow its recommended alternative skill instead.

## Gate 3: Spec & Token-Budget Hygiene

| Check | Requirement | Why It Matters |
| :--- | :--- | :--- |
| Frontmatter `name` | Kebab-case `<= 64` chars, matches folder name | Reliable agent discovery |
| Frontmatter `description` | `<= 1,024` chars with explicit negative trigger | Prevents truncation & misfires |
| `SKILL.md` size | `< 500` lines and `< 24 KB` | Avoids Antigravity read/preload truncation |
| Symlink hygiene | No broken, nested, or root-escaping symlinks | Prevents silent load failures |

## Gate 4: Security & Malware Red Flags (Immediate Disqualification)

Reject any candidate skill that exhibits:
- Hidden dotfiles or dot-directories inside the skill folder.
- Symlinks resolving outside the skill directory.
- Unexpected binary executables or archives (`.zip`, `.whl`, ELF, Mach-O, PE).
- Invisible zero-width or bidirectional-override Unicode characters.
- Piped remote-shell installers, obfuscated base64-to-shell execution, sensitive credential directory reads, environment dumps, or dynamic `eval`/`exec` calls.
- Unvetted third-party skills that have not passed `skill-vetter` (NVIDIA SkillSpector + semantic review).
