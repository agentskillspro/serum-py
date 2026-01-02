# Contributing

Guidelines for contributing to Decomp and the fingerprint registry.

---

## Ways to Contribute

| Type | Description | Where |
|------|-------------|-------|
| **Code** | Bug fixes, features, improvements | [decomp](https://github.com/anthropics/decomp) |
| **Fingerprints** | Share behavioral fingerprints | [decomp-registry](https://github.com/anthropics/decomp-registry) |
| **Documentation** | Improve docs, add examples | [decomp/docs](https://github.com/anthropics/decomp) |
| **Issues** | Report bugs, request features | GitHub Issues |

---

## Development Setup

### Prerequisites

- Python 3.8+ (3.10+ recommended)
- [uv](https://github.com/astral-sh/uv) package manager
- Git

### Clone and Setup

```bash
# Clone the repository
git clone https://github.com/anthropics/decomp.git
cd decomp

# Install dependencies
uv sync --extra dev

# Install SpaCy model
uv run python -m spacy download en_core_web_sm
```

### Verify Setup

```bash
# Run tests
uv run pytest

# Run linting
uv run flake8 decomp/

# Run type checking
uv run mypy decomp/
```

---

## Code Contributions

### Workflow

1. **Fork** the repository on GitHub
2. **Clone** your fork locally
3. **Create a branch** for your changes
4. **Make changes** following the style guide
5. **Test** your changes
6. **Submit a pull request**

### Branch Naming

```
feature/add-new-scorer
fix/embedding-timeout
docs/update-api-reference
```

### Commit Messages

Follow conventional commits:

```
feat: add support for PDF document parsing
fix: handle empty responses in fuzzy evaluation
docs: add examples for cross-model testing
test: add unit tests for DomainAssessor
refactor: simplify fingerprint versioning logic
```

---

## Code Style

### Python Style

- **Formatter**: Black
- **Linter**: Flake8
- **Type hints**: Required for public APIs

```bash
# Format code
uv run black decomp/

# Check linting
uv run flake8 decomp/

# Check types
uv run mypy decomp/
```

### Example

```python
from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class FingerprintConfig(BaseModel):
    """Configuration for fingerprint generation.

    Attributes:
        model: LLM model to use for generation
        chunk_size: Size of document chunks in characters
        overlap: Overlap between chunks
    """

    model: str
    chunk_size: int = 1200
    overlap: int = 150


async def create_fingerprint(
    documents: List[str],
    config: FingerprintConfig,
    output_dir: Optional[str] = None
) -> str:
    """Create a behavioral fingerprint from documents.

    Args:
        documents: Paths to source documents
        config: Generation configuration
        output_dir: Output directory for fingerprint

    Returns:
        Fingerprint ID

    Raises:
        ValueError: If documents list is empty
    """
    if not documents:
        raise ValueError("Documents list cannot be empty")

    # Implementation...
    return fingerprint_id
```

### Key Guidelines

- Use type hints for all function signatures
- Write docstrings for public APIs
- Keep functions focused and small
- Prefer async/await for I/O operations
- Handle errors gracefully with custom exceptions

---

## Testing

### Test Organization

```
decomp/tests/
├── conftest.py           # Shared fixtures
├── test_helpers.py       # Utility function tests
├── test_reporting.py     # Report generation tests
├── test_fingerprint.py   # Fingerprint manager tests
└── test_tester.py        # Cross-model tester tests
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=decomp

# Run specific file
uv run pytest decomp/tests/test_helpers.py

# Run specific test
uv run pytest decomp/tests/test_helpers.py::test_cosine_similarity -v

# Run async tests
uv run pytest --asyncio-mode=auto
```

### Writing Tests

```python
import pytest
from decomp.utils.helpers import cosine_similarity


class TestCosineSimilarity:
    """Tests for cosine_similarity function."""

    def test_identical_vectors(self):
        """Identical vectors should have similarity of 1.0."""
        vec = [1.0, 2.0, 3.0]
        assert cosine_similarity(vec, vec) == pytest.approx(1.0)

    def test_orthogonal_vectors(self):
        """Orthogonal vectors should have similarity of 0.0."""
        vec1 = [1.0, 0.0]
        vec2 = [0.0, 1.0]
        assert cosine_similarity(vec1, vec2) == pytest.approx(0.0)

    @pytest.mark.asyncio
    async def test_async_operation(self):
        """Test async functionality."""
        result = await some_async_function()
        assert result is not None
```

---

## Contributing Fingerprints

### Quality Standards

Contributed fingerprints should meet these criteria:

| Criterion | Requirement |
|-----------|-------------|
| **Scenarios** | Minimum 100 evaluation scenarios |
| **Documents** | Authoritative, domain-specific sources |
| **Metadata** | Clear name, appropriate domain type |
| **Version** | Start at 1.0.0 |
| **Privacy** | No PII or sensitive information |

### Submission Process

1. **Create your fingerprint**

    ```bash
    decomp fingerprint create \
      --name "My Domain" \
      --type general \
      --documents ./my-docs/
    ```

2. **Fork the registry**

    ```bash
    git clone https://github.com/YOUR_USERNAME/decomp-registry.git
    cd decomp-registry
    uv sync
    ```

3. **Add your fingerprint**

    ```bash
    uv run decomp-registry fingerprint add ./my-fingerprint \
      --name "My Domain" \
      --type general \
      --tags "tag1,tag2"
    ```

4. **Submit pull request**

    ```bash
    git add .
    git commit -m "Add my domain fingerprint"
    git push origin main
    ```

---

## Documentation

### Building Docs

```bash
cd documentation
pip install mkdocs-material mkdocstrings[python]
mkdocs serve
```

Visit `http://localhost:8000` to preview.

### Documentation Style

- Use clear, concise language
- Include code examples
- Add "tabs" for CLI vs Python alternatives
- Use admonitions for tips and warnings

```markdown
=== "CLI"

    ```bash
    decomp fingerprint create --name "Test"
    ```

=== "Python"

    ```python
    manager.create_fingerprint(name="Test")
    ```

!!! tip "Pro Tip"
    Use fuzzy mode for behavioral evaluation.

!!! warning
    Never commit API keys to the repository.
```

---

## Pull Request Guidelines

### Before Submitting

- [ ] Code follows the style guide
- [ ] All tests pass (`uv run pytest`)
- [ ] Linting passes (`uv run flake8 decomp/`)
- [ ] Type checking passes (`uv run mypy decomp/`)
- [ ] Documentation updated if needed
- [ ] Commit messages follow convention

### PR Template

```markdown
## Description

Brief description of changes.

## Type of Change

- [ ] Bug fix
- [ ] New feature
- [ ] Documentation
- [ ] Refactoring

## Testing

Describe how you tested the changes.

## Checklist

- [ ] Tests pass
- [ ] Linting passes
- [ ] Documentation updated
```

---

## Issue Guidelines

### Bug Reports

Include:

- Decomp version (`decomp --version`)
- Python version
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Error messages/stack traces

### Feature Requests

Include:

- Use case description
- Proposed solution
- Alternatives considered
- Willingness to implement

---

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Welcome newcomers
- Assume good intentions

---

## Getting Help

- **GitHub Issues**: Bug reports and feature requests
- **Discussions**: Questions and ideas
- **Documentation**: [decomp docs](https://anthropics.github.io/decomp/)

---

## License

Decomp is released under the MIT License. By contributing, you agree that your contributions will be licensed under the same license.
