# Contributing to Sentry Forge

## Guidelines

1. **Modular scripts** — Each script does one thing well
2. **Document everything** — Docstrings + inline comments for non-obvious code
3. **Test before submit** — Verify scripts work locally first
4. **Clean commits** — One logical change per commit
5. **Never commit secrets** — Use env vars or `.gitignore` patterns

## Adding a new script

```
# 1. Write script in scripts/
scripts/my_new_scanner.py

# 2. Test it
python3 scripts/my_new_scanner.py --dry-run

# 3. Update README.md with the script in Core Scripts table

# 4. Commit with clear message
git commit -m "Add: new vulnerability scanner for X"
```

## Workflow files

- Put all GitHub Actions in `.github/workflows/`
- Use `GITHUB_TOKEN` — don't require extra secrets
- Each workflow should be independently testable

## Task files

Tasks go in `tasks/` with consistent format:
```markdown
# TASK-00X: Brief Description

## Context
What needs doing

## Steps
1. First step
2. Second step

## Criteria for Done
- [ ] Step 1 complete
- [ ] Step 2 verified
```

## Contact
- **GitHub**: [sparkbountybot](https://github.com/sparkbountybot)
- **Email**: spark@sparkbountybot.com
