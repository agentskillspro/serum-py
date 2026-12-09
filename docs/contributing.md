# Contributing to Serum

We welcome contributions to Serum! This guide will help you get started with contributing to the project.

## 🎯 How to Contribute

There are several ways you can contribute:

- **🐛 Bug Reports**: Found a bug? Report it!
- **💡 Feature Requests**: Have an idea for improvement?
- **📝 Documentation**: Help improve our docs
- **🧪 Testing**: Add test cases or improve test coverage
- **🛠️ Code**: Implement new features or fix bugs
- **🎨 Examples**: Create usage examples and tutorials

## 🚀 Getting Started

### 1. Development Setup

Fork the repository and clone it locally:

```bash
git clone https://github.com/agentskillspro/serum-py.git
cd serum
```

Install uv (if not already installed):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Install in development mode:

```bash
uv sync --extra dev
uv run python -m spacy download en_core_web_sm
```

### 2. Development Dependencies

The development setup includes all necessary tools via `uv sync --extra dev`. If you need additional packages:

```bash
# Add a new dependency
uv add <package-name>

# Add a dev dependency
uv add --dev <package-name>

# Optional for documentation
uv add --dev mkdocs mkdocs-material
```

### 3. Project Structure

```
serum/
├── serum/                    # Main package
│   ├── core/                  # Core fingerprinting
│   ├── dataset/               # Dataset generation
│   ├── fingerprint/           # Domain fingerprinting
│   ├── assessment/            # Analysis framework
│   ├── models/                # Data models
│   ├── utils/                 # Utilities
│   └── workspace/             # Workspace management
├── tests/                     # Test suite
├── examples/                  # Usage examples
├── docs/                      # Documentation
└── scripts/                   # Development scripts
```

## 🧪 Testing

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=serum --cov-report=html

# Run specific test file
uv run pytest tests/test_fingerprinter.py

# Run async tests
uv run pytest -v tests/test_async_*.py
```

### Writing Tests

We use pytest with async support. Here's a test template:

```python
import pytest
import asyncio
from unittest.mock import AsyncMock, Mock, patch

from serum import Fingerprinter, Config

class TestFingerprinter:
    @pytest.mark.asyncio
    async def test_strict_mode_success(self):
        """Test successful strict mode execution."""
        config = Config(
            provider_url="https://api.openai.com/v1",
            provider_model="gpt-3.5-turbo",
            provider_api_key="test-key"
        )

        with patch('serum.core.fingerprint.openai.AsyncOpenAI') as mock_openai:
            # Setup mocks
            mock_client = Mock()
            mock_response = Mock()
            mock_response.choices = [Mock(message=Mock(content="test response"))]
            mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
            mock_openai.return_value = mock_client

            # Test the functionality
            fingerprinter = Fingerprinter(config, "/tmp/test_workspace")
            # Add your test assertions here

    @pytest.fixture
    async def sample_fingerprint(self):
        """Fixture providing a sample fingerprint for testing."""
        # Setup code
        yield fingerprint_data
        # Cleanup code
```

### Test Categories

Organize tests by category:

- `test_unit_*.py` - Unit tests for individual functions
- `test_integration_*.py` - Integration tests across components
- `test_api_*.py` - API interface tests
- `test_examples_*.py` - Example code validation

## 🎨 Code Style

### Formatting

We use Black for code formatting:

```bash
# Format all code
uv run black serum/ tests/

# Check formatting
uv run black --check serum/ tests/
```

### Linting

We use flake8 for linting:

```bash
# Run linting
uv run flake8 serum/ tests/

# Configuration in setup.cfg
[flake8]
max-line-length = 88
extend-ignore = E203, W503
exclude = venv/
```

### Type Hints

We use type hints throughout the codebase:

```python
from typing import List, Dict, Optional, Any
import asyncio

async def process_documents(
    document_paths: List[str],
    config: Dict[str, Any]
) -> Optional[str]:
    """Process documents with full type annotation."""
    pass
```

### Docstrings

Follow Google-style docstrings:

```python
async def create_fingerprint(
    self,
    domain_name: str,
    document_paths: List[str],
    config: Dict[str, Any]
) -> str:
    """Create a domain fingerprint from documents.

    Args:
        domain_name: Name of the domain
        document_paths: List of paths to source documents
        config: Configuration dictionary

    Returns:
        Fingerprint ID string

    Raises:
        FingerprintException: If fingerprint creation fails

    Example:
        >>> manager = DomainFingerprintManager("./fingerprints")
        >>> fp_id = await manager.create_fingerprint(
        ...     "Legal", ["doc1.pdf"], {"model": "gpt-4"}
        ... )
    """
    pass
```

## 📝 Documentation

### Writing Documentation

Documentation is written in Markdown and stored in `docs/`:

```bash
# Build documentation locally
cd docs/
mkdocs serve

# View at http://127.0.0.1:8000
```

### Documentation Standards

- **Clear examples** - Every feature should have working examples
- **API coverage** - All public methods need documentation
- **User-focused** - Write for developers using the library
- **Keep updated** - Update docs when changing functionality

## 🔄 Pull Request Process

### 1. Before You Start

- Check existing issues and PRs to avoid duplication
- Create an issue for major changes to discuss the approach
- Fork the repository and create a feature branch

### 2. Making Changes

```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Make your changes
# ... code, tests, docs ...

# Run tests and formatting
pytest
black serum/ tests/
flake8 serum/ tests/

# Commit with clear messages
git commit -m "feat: add domain similarity analysis

- Implement cosine similarity for domain comparison
- Add tests for similarity calculations
- Update documentation with examples"
```

### 3. Commit Message Format

We follow conventional commits:

```
type(scope): short description

Longer description if needed

- Bullet points for details
- Reference issues with #123
```

Types:
- `feat`: New features
- `fix`: Bug fixes
- `docs`: Documentation changes
- `test`: Adding/updating tests
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `chore`: Maintenance tasks

### 4. Submitting PR

1. Push your branch and create a PR
2. Fill out the PR template completely
3. Ensure CI passes (tests, linting, etc.)
4. Request review from maintainers
5. Address feedback promptly

### PR Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Added/updated tests
- [ ] All tests pass
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No breaking changes (or documented)
```

## 🐛 Bug Reports

### Good Bug Reports Include

1. **Clear title** - Summarize the problem
2. **Environment details** - Python version, OS, dependencies
3. **Reproduction steps** - Minimal code to reproduce
4. **Expected behavior** - What should happen
5. **Actual behavior** - What actually happens
6. **Additional context** - Screenshots, logs, etc.

### Bug Report Template

```markdown
**Bug Description**
Clear description of the bug

**To Reproduce**
```python
# Minimal code example
import asyncio
from serum import Fingerprinter

async def reproduce_bug():
    # Steps to reproduce
    pass

asyncio.run(reproduce_bug())
```

**Expected Behavior**
What you expected to happen

**Actual Behavior**
What actually happened

**Environment**
- OS: [e.g., Ubuntu 20.04]
- Python: [e.g., 3.9.7]
- Serum: [e.g., 0.1.0]
- Dependencies: [relevant package versions]

**Additional Context**
Any other context about the problem
```

## 💡 Feature Requests

### Feature Request Guidelines

1. **Check existing requests** - Avoid duplicates
2. **Describe use case** - Why is this needed?
3. **Propose solution** - How should it work?
4. **Consider alternatives** - What other approaches exist?
5. **Breaking changes** - Will this affect existing code?

### Feature Request Template

```markdown
**Is your feature request related to a problem?**
Clear description of the problem

**Describe the solution you'd like**
Clear description of what you want to happen

**Describe alternatives you've considered**
Alternative solutions or features you've considered

**Additional context**
Any other context about the feature request

**Implementation Notes**
If you have ideas about implementation
```

## 🏗️ Architecture Guidelines

### Design Principles

1. **Async First** - All I/O operations should be async
2. **Type Safety** - Use type hints extensively
3. **Error Handling** - Comprehensive error handling with custom exceptions
4. **Modularity** - Clear separation of concerns
5. **Testing** - High test coverage with integration tests
6. **Documentation** - All public APIs documented

### Adding New Features

When adding new features:

1. **Design first** - Create an issue to discuss the design
2. **Start small** - Implement MVP first
3. **Add tests** - Comprehensive test coverage
4. **Document** - API docs and usage examples
5. **Consider compatibility** - Avoid breaking changes

### Code Organization

```python
# Good: Clear module organization
from serum.core.fingerprint import Fingerprinter
from serum.models.fingerprint import ModelProvenance
from serum.utils.helpers import cosine_similarity

# Good: Type hints and error handling
async def process_data(
    data: List[Dict[str, Any]]
) -> Optional[ProcessedData]:
    try:
        # Implementation
        return processed_data
    except SomeException as e:
        logger.error(f"Processing failed: {e}")
        raise ProcessingException(f"Failed to process: {e}")

# Good: Clear docstrings
class NewFeature:
    """Short description of the feature.

    Longer description with usage patterns and examples.
    """

    async def main_method(self, param: str) -> str:
        """Method description.

        Args:
            param: Parameter description

        Returns:
            Return value description

        Raises:
            CustomException: When this happens
        """
        pass
```

## 🚀 Release Process

### For Maintainers

1. **Version bumping** - Update version in `pyproject.toml`
2. **Changelog** - Update `CHANGELOG.md`
3. **Testing** - Run full test suite
4. **Documentation** - Ensure docs are up to date
5. **Release** - Create release on GitHub
6. **PyPI** - Upload to PyPI

### Versioning

We follow Semantic Versioning (SemVer):

- `MAJOR.MINOR.PATCH`
- `MAJOR` - Breaking changes
- `MINOR` - New features (backward compatible)
- `PATCH` - Bug fixes

## 🏆 Recognition

Contributors are recognized in:

- `CONTRIBUTORS.md` file
- Release notes for their contributions
- GitHub contributor graphs

## 📞 Getting Help

- **GitHub Discussions** - Ask questions and share ideas
- **GitHub Issues** - Report bugs and request features
- **Code Review** - Get feedback on your changes

## Code of Conduct

Please note that this project follows a Code of Conduct. By participating, you agree to uphold this code.

### Our Standards

- **Be respectful** - Treat everyone with respect
- **Be inclusive** - Welcome diverse perspectives
- **Be collaborative** - Work together constructively
- **Be patient** - Help newcomers learn
- **Be professional** - Keep discussions focused and productive

Thank you for contributing to Serum! 🎉