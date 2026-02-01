# Contributing to Skill Registry

Thank you for your interest in contributing! Please follow these guidelines to ensure smooth collaboration.

## Getting Started

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/your-username/skill-registry.git
   cd skill-registry
   ```

3. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

1. Create a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Making Changes

- Write clear, descriptive commit messages
- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) style guidelines
- Add unit tests for new features
- Ensure all tests pass:
  ```bash
  pytest
  ```

## Commit Message Format

We follow a structured commit message format to keep our history clean and organized.

### Format
```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type
Must be one of the following:
- **feat**: A new feature
- **fix**: A bug fix
- **docs**: Documentation only changes
- **style**: Changes that do not affect code logic (formatting, missing semicolons, etc.)
- **refactor**: Code change that neither fixes a bug nor adds a feature
- **perf**: Code change that improves performance
- **test**: Adding missing tests or correcting existing tests
- **chore**: Changes to build process, dependencies, or tooling

### Scope
The scope specifies what part of the project is affected (optional):
- `api` - API changes
- `database` - Database changes
- `models` - Data models
- `services` - Business logic services
- `tests` - Test files
- `docs` - Documentation

### Subject
- Use imperative, present tense: "add" not "added" or "adds"
- Don't capitalize first letter
- No period (.) at the end
- Limit to 50 characters

### Body (optional)
- Wrap at 72 characters
- Explain what and why, not how
- Separate from subject with a blank line

### Footer (optional)
- Reference issue numbers: `Closes #123` or `Fixes #456`
- Breaking changes: `BREAKING CHANGE: description`

### Examples

**Good commit messages:**
```
feat(api): add endpoint to fetch skills by category

Add new GET /skills/category/:id endpoint to retrieve
skills filtered by category. This allows clients to
efficiently fetch skills for a specific category without
retrieving all skills.

Closes #45
```

```
fix(database): resolve connection timeout issue

Increase connection pool size and add retry logic
to handle temporary connection failures.

Fixes #102
```

```
docs: update setup instructions for Windows users
```

```
test(services): add tests for skill validation
```

## Submitting Changes

1. Push your branch:
   ```bash
   git push origin feature/your-feature-name
   ```

2. Create a Pull Request with:
   - Clear title and description
   - Reference to related issues (e.g., "Closes #123")
   - Proof that tests pass

## Reporting Issues

- Use the **Bug Report** template for bugs
- Use the **Feature Request** template for new features
- Provide clear, detailed information to help us understand the issue

## Code Style

- Follow PEP 8 conventions
- Write descriptive variable and function names
- Add docstrings to functions and classes

## Testing

- Write tests in the `tests/` directory
- Run: `pytest -v`
- Ensure new features have corresponding tests

## Pull Request Process

1. Ensure your code passes all tests
2. Update documentation if needed
3. Wait for review and address feedback
4. Once approved, your PR will be merged

## Questions?

Open an issue using the appropriate template or start a discussion.

Thank you for contributing!
