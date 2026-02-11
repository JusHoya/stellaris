---
name: git-control
description: "Manage git workflows, branching strategies, and commit conventions. Use when performing version control operations."
---

# Git Control

Git operations and workflow management.

## Core Commands

### Status & Info
```bash
git status
git branch --show-current
git log --oneline -10
git diff --stat
```

### Branching
```bash
git checkout -b feature/new-feature
git branch -d old-branch
git merge feature/branch
```

### Committing
```bash
git add .
git commit -m "feat: description"
git push origin branch-name
```

## Commit Message Format

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Types
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Formatting
- `refactor`: Code restructure
- `test`: Tests
- `chore`: Maintenance

## Branch Strategy

### Main Branches
- `main`: Production-ready
- `develop`: Integration branch

### Feature Branches
- `feature/description`: New features
- `fix/description`: Bug fixes
- `hotfix/description`: Urgent production fixes

## Merge Rules

⚠️ **CRITICAL**: Default merge target is the **current working branch**, NOT `main`.

```bash
# Always verify first
git branch --show-current

# Then merge
git merge source-branch
```

## Safety Protocol

- Never force push to main/master
- Never skip hooks (--no-verify)
- Always verify branch before merge
- Create backups before risky operations

## Common Workflows

### Feature Development
```bash
git checkout -b feature/new-thing
# ... work ...
git add .
git commit -m "feat: add new thing"
git push -u origin feature/new-thing
```

### Quick Fix
```bash
git stash
git checkout main
git pull
git checkout -b fix/bug-name
# ... fix ...
git commit -m "fix: resolve bug"
```
