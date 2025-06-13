# Contributing to Release Notes Generator

Thank you for your interest in contributing to the Release Notes Generator! This document provides guidelines for contributing to the project.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/your-username/release-notes-generator.git
   cd release-notes-generator
   ```
3. **Set up the development environment**:
   ```bash
   uv sync --group dev
   ```
4. **Copy the sample configuration**:
   ```bash
   cp config.yaml.sample config.yaml
   # Edit config.yaml with your settings
   ```

## Development Workflow

### Setting Up for Development

```bash
# Install dependencies including dev tools
uv sync --group dev

# Activate the virtual environment
uv shell
```

### Code Quality

We use several tools to maintain code quality:

```bash
# Format code
uv run black src/ main.py
uv run isort src/ main.py

# Lint code
uv run flake8 src/ main.py

# Run tests (when available)
uv run pytest
```

### Testing Your Changes

1. **Test basic functionality**:
   ```bash
   uv run python main.py test
   ```

2. **Test with sample data**:
   ```bash
   uv run python main.py generate --release-name "test-release"
   ```

3. **Verify prompts work correctly**:
   - Check that prompts in `prompts.yaml` are properly loaded
   - Verify that generated release notes don't have backticks or placeholder text

## Contributing Guidelines

### Code Style

- Follow PEP 8 style guidelines
- Use Black for code formatting
- Use type hints where appropriate
- Write descriptive docstrings for classes and methods

### Commit Messages

Use clear, descriptive commit messages:
- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- Limit the first line to 72 characters or less
- Reference issues and pull requests liberally after the first line

### Pull Request Process

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following the guidelines above

3. **Test your changes** thoroughly

4. **Update documentation** if necessary

5. **Submit a pull request** with:
   - Clear description of changes
   - Reference to any related issues
   - Screenshots or examples if applicable

## Areas for Contribution

We welcome contributions in these areas:

### Features
- Additional LLM provider support (OpenAI, Anthropic, etc.)
- More output formats (JSON, HTML, etc.)
- Enhanced prompt templates
- Git workflow improvements
- Configuration validation

### Bug Fixes
- Error handling improvements
- Edge case handling
- Performance optimizations

### Documentation
- Better examples and tutorials
- API documentation
- Troubleshooting guides

### Testing
- Unit tests for core functionality
- Integration tests
- Test coverage improvements

## Reporting Issues

When reporting issues, please include:

1. **Environment information**:
   - Python version
   - Operating system
   - LM Studio version (if applicable)

2. **Steps to reproduce** the issue

3. **Expected vs actual behavior**

4. **Error messages** or logs (with sensitive information redacted)

5. **Configuration** (with sensitive paths/tokens removed)

## Security

If you discover a security vulnerability, please send an email to the maintainers rather than opening a public issue. Include:

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

## Questions?

- Open an issue for bug reports or feature requests
- Start a discussion for questions about usage or development
- Check existing issues and discussions before creating new ones

## License

By contributing to this project, you agree that your contributions will be licensed under the MIT License.

Thank you for contributing! 🎉