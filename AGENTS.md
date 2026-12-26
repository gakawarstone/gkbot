# Agents

This file contains information about using various tools and commands in this project.

## Important Rules

- Use Conventional Commits
- Follow all coding conventions strictly
- Tests should verify observable contracts rather than private implementation, except for explicit non-functional requirements and mocks at external boundaries.
- In new or modified code, keep Telegram-specific aiogram imports and
  presentation logic in UI or handlers, not services. Check this boundary in
  review; fix existing violations only when they are within an appropriate scope.

## Build/Lint/Test Commands

To run linting:

```bash
make lint
```

To run linting on a specific file:

```bash
make lint FILE=bot/core/bot.py
```

To run tests:

```bash
make test
```

To run tests on a specific file:

```bash
make test FILE=tests/test_file.py
```

Do not write tests for reversible, low-impact changes or tests that only repeat
the implementation. When tests are needed, verify meaningful behavior, including
regressions where appropriate.

To format code:

```bash
make format
```

To format a specific file:

```bash
make format FILE=bot/core/bot.py
```

## Code Style Guidelines

- Use ruff for formatting
- Follow PEP 8 naming conventions
- Use type hints for all functions
- Handle errors with specific exceptions
- Import only what's needed, at the top
- Use descriptive variable names
- Keep functions small and focused
