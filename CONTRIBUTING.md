# Contributing to Common System

<!-- SSOT: The single source of truth for contribution guidelines is
     docs/contributing/CONTRIBUTING.md (registry doc_id COM-PROJ-017).
     This root file is a brief quick-start redirect; keep substantive
     contribution policy in the canonical document to avoid drift. -->

> **Canonical document:** The full contribution guide is maintained at
> [`docs/contributing/CONTRIBUTING.md`](docs/contributing/CONTRIBUTING.md)
> (the single source of truth). This page is a brief quick-start summary.

Thank you for considering contributing to Common System\! This document provides guidelines and instructions for contributors.

## Table of Contents

- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Code Standards](#code-standards)
- [Testing](#testing)
- [Pull Requests](#pull-requests)

## Getting Started

### Prerequisites

- C++20 compatible compiler (GCC 11+, Clang 14+, Apple Clang 14+, MSVC 2022+)
- CMake 3.20 or higher
- Git
- vcpkg (recommended)

### Building from Source

```bash
git clone https://github.com/kcenon/common_system.git
cd common_system
cmake --preset default
cmake --build build
```

### Running Tests

```bash
cd build
ctest --output-on-failure
```

## Development Workflow

1. Fork the repository
2. Create a feature branch from `develop` (`git checkout -b feature/your-feature develop`)
3. Make your changes
4. Run tests and ensure they pass
5. Commit your changes (see commit message guidelines below)
6. Push to your fork (`git push origin feature/your-feature`)
7. Open a Pull Request targeting `develop` (or `main` for release-promotion / hotfix PRs; branch synchronization and promotion between `develop` and `main` use merge commits per `common_system#766` Decision D2)

### Commit Message Guidelines

Follow the [Conventional Commits](https://www.conventionalcommits.org/) format:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `refactor`: Code refactoring
- `test`: Adding or modifying tests
- `perf`: Performance improvement
- `chore`: Maintenance tasks

## Code Standards

### C++ Style

- Use C++20 features when beneficial
- Follow existing code style (clang-format configuration provided)
- Prefer RAII for resource management
- Use `auto` for obvious types
- Avoid raw pointers; use smart pointers
- Prefer standard library over custom implementations

### Naming Conventions

- **Classes/Structs**: `snake_case`
- **Functions/Methods**: `snake_case`
- **Variables**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE`
- **Template Parameters**: `PascalCase`
- **Namespaces**: `kcenon::common`

### Documentation

Use Doxygen-style comments:

```cpp
/**
 * @brief Brief description
 * @param param Parameter description
 * @return Return value description
 * @thread_safety Thread-safe / Not thread-safe
 */
auto function(int param) -> int;
```

## Testing

### Test Requirements

All code contributions must include tests:

- **Unit tests**: Test individual components
- **Integration tests**: Test component interactions
- **Platform tests**: Test platform-specific code paths

### Writing Tests

Use Google Test framework:

```cpp
#include <gtest/gtest.h>

TEST(ComponentTest, BasicFunctionality) {
    // Test implementation
}
```

### Test Coverage

Aim for:
- New code: > 80% coverage
- Critical paths: 100% coverage
- Error handling: Test failure scenarios

## Pull Requests

### PR Checklist

Before submitting a PR, ensure:

- [ ] Code compiles without warnings
- [ ] All tests pass
- [ ] New tests added for new functionality
- [ ] Documentation updated
- [ ] Code follows project style
- [ ] Commit messages follow conventional format
- [ ] No merge conflicts with main branch

### Review Process

1. Automated checks run (build, tests, linting)
2. Maintainer reviews code
3. Address review comments
4. Approved PR is merged (squash merge preferred)

### Local macOS Verification

Ready same-repository PRs into `develop` and `develop -> main` promotions verify macOS arm64 suites locally via the trusted controller (`kcenon-ci`) outside this checkout:

```bash
kcenon-ci plan --repo common_system --pr <number>
kcenon-ci run --repo common_system --pr <number> --merge-sha <reviewed-merge-sha> --publish
kcenon-ci verify-cleanup
```

The read-only Linux workflow `.github/workflows/local-macos.yml` validates the owner-issued `kcenon/macos-isolated` commit status against the PR number, full merge commit SHA, and verified runner removal. Hosted macOS runners are reserved for `v*` release tags.

## Getting Help

- Check [existing issues](https://github.com/kcenon/common_system/issues) or open a new issue for questions

## License

By contributing, you agree that your contributions will be licensed under the Apache-2.0 WITH LLVM-exception license.
