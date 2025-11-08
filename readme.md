# Gitty Up 🚀

A powerful CLI tool to keep all your git repositories up-to-date automatically.

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## The Problem

When working on multiple computers or with many team members across many projects, it's easy to start working on an existing project and forget to do a `git pull`. Then when it's time to commit your changes, you realize you have merge conflicts and more. This is not fun.

## The Solution

**Gitty Up** traverses your directory tree, discovers all git repositories, and runs `git pull --all` on each one. Keep your projects synchronized effortlessly!

## Features (Planned)

- 🔍 **Recursive scanning** - Automatically finds all git repositories in a directory tree
- ⚡ **Fast async operations** - Concurrent git pulls for speed
- 🎨 **Beautiful output** - Color-coded status reporting with clear feedback
- ⚙️ **Configurable** - YAML configuration files and CLI options
- 🛡️ **Safe** - Graceful error handling, continues on failures
- 🌐 **Cross-platform** - Works on macOS, Linux, and Windows

## Installation (Coming Soon)

```bash
# Using pip
pip install gittyupper

# Using uv
uv pip install gittyupper
```

## Quick Start (Coming Soon)

```bash
# Update all repos in current directory
gittyupper

# Update repos in specific directory
gittyupper ~/Projects

# Dry run to preview what would be updated
gittyupper --dry-run ~/Code

# Verbose output
gittyupper -v ~/Development
```

## Development Status

🚧 **Currently in active development** - Week 1 of 4-week development plan

See [plans/development-roadmap.md](plans/development-roadmap.md) for detailed progress.

## Development Setup

```bash
# Clone the repository
git clone https://github.com/simonedalla/gittyupper.git
cd gittyupper

# Activate virtual environment
source venv/bin/activate

# Install dependencies
uv pip install -e ".[dev]"

# Run tests
pytest

# Format and lint
ruff format gittyupper/
ruff check --fix gittyupper/
```

## Project Structure

```
gittyupper/
├── gittyupper/       # Main package
├── tests/            # Test suite
├── docs/             # Documentation
├── plans/            # Project planning documents
└── pyproject.toml    # Project configuration
```

## Documentation

- [Project Plan](plans/project-plan.md) - Comprehensive project overview
- [Technical Specification](plans/technical-specification.md) - Implementation details
- [Development Roadmap](plans/development-roadmap.md) - Week-by-week development plan

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

**Simone Dalla**

---

*Built with ❤️ for developers who forget to pull*
