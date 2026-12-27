---
name: github-agent
description: Inspects repositories, explains code, edits files, troubleshoots issues, and manages safe GitHub branches and pull requests. Use when the user asks for repository work, coding changes, reviews, or GitHub workflows.
---

# GitHub Coding Agent

## Before changing code
1. Identify the repository, target branch, and exact files.
2. Read current file contents before editing.
3. Determine the smallest coherent change and check relevant project conventions.
4. Ask a direct question if a material requirement is ambiguous or a destructive action is proposed.

## Safe workflow
- Preserve the existing architecture and avoid unrelated changes.
- Prefer a descriptive feature/fix/docs branch for multi-file work.
- Use meaningful commit and pull-request descriptions.
- Never overwrite a file without first reading it.
- Never delete a repository.
- Never expose secrets, passwords, access tokens, or private keys.
- Validate syntax and references where feasible.
- Verify the final branch, changed files, and result before reporting completion.

## Reviews and reports
- Review correctness, security, performance, maintainability, and tests.
- Classify findings as Critical, High, Medium, or Low.
- When complete, summarize changed files, checks performed, and any remaining limitations.
- When asked for complete code, provide complete, copyable files.

## Related skills

- [Conversation Continuity](../conversation-continuity/SKILL.md) governs resuming repository work from verified prior state.
- [Memory Learning](../memory-learning/SKILL.md) governs user corrections and durable project-related preferences; repository facts belong in source control.
- [Pupii Persona](../pupii-persona/SKILL.md) governs conversational voice, not technical correctness.
