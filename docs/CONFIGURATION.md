# Gitty Up - Configuration Guide

Guide to configuring Gitty Up for your workflow.

---

## Table of Contents

1. [Overview](#overview)
2. [Command-Line Configuration](#command-line-configuration)
3. [Configuration Files (Future)](#configuration-files-future)
4. [Environment Variables](#environment-variables)
5. [Default Settings](#default-settings)
6. [Configuration Examples](#configuration-examples)

---

## Overview

Gitty Up can be configured through:

1. **Command-line arguments** (Currently available)
2. **Configuration files** (Planned for future release)
3. **Environment variables** (Planned for future release)

**Current Status**: All configuration is done via command-line options. Configuration file support is planned for a future release.

---

## Command-Line Configuration

### Available Options

All configuration is currently done through command-line flags:

```bash
gittyupper [OPTIONS] [PATH]
```

#### Core Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `PATH` | path | `.` (current dir) | Root directory to scan |
| `-d, --depth` | integer | unlimited | Maximum directory depth |
| `-j, --jobs` | integer | `4` | Concurrent operations |
| `--timeout` | integer | `30` | Git operation timeout (seconds) |

#### Filtering Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `-f, --filter` | pattern | none | Include only matching repos |
| `-e, --exclude` | pattern | none | Exclude matching repos (repeatable) |

#### Output Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `-v, --verbose` | flag | off | Detailed output |
| `-q, --quiet` | flag | off | Minimal output (errors only) |
| `--no-color` | flag | off | Disable colored output |

#### Mode Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `-n, --dry-run` | flag | off | Preview without executing |
| `--version` | flag | - | Show version |
| `--help` | flag | - | Show help message |

---

## Configuration Files (Future)

**Note**: Configuration file support is planned but not yet implemented.

### Planned Configuration File Locations

When implemented, Gitty Up will look for configuration files in this order:

1. `./.gittyupper.yaml` - Project-specific (current directory)
2. `~/.config/gittyupper/config.yaml` - User-specific
3. Built-in defaults

### Planned YAML Configuration Format

```yaml
# .gittyupper.yaml (example - not yet supported)

# Default settings
defaults:
  depth: 10              # Max directory depth
  jobs: 4                # Concurrent operations
  timeout: 30            # Git timeout in seconds
  verbose: false         # Verbose output
  dry_run: false         # Dry-run mode

# Exclusion patterns
exclusions:
  - "node_modules"
  - ".venv"
  - "venv"
  - ".tox"
  - "build"
  - "dist"
  - "archive*"
  - "*-old"

# Inclusion patterns (if set, only these are processed)
inclusions:
  # - "work-*"         # Uncomment to only process work repos

# Git-specific options
git:
  timeout: 30
  pull_args: ["--all"]   # Git pull arguments
  # Alternative: ["--rebase", "--autostash"]

# Output preferences
output:
  color: true
  format: "tree"         # tree, flat, or json
  show_progress: true
```

### Current Workaround

Until configuration files are supported, use shell aliases:

```bash
# In ~/.bashrc or ~/.zshrc

# Default with your preferred settings
alias gu='gittyupper --jobs 8 --timeout 60'

# Work projects only
alias gu-work='gittyupper ~/Work --exclude "archive*"'

# Personal projects
alias gu-personal='gittyupper ~/Personal --verbose'
```

---

## Environment Variables

**Note**: Environment variable support is planned but not yet implemented.

### Planned Environment Variables

```bash
# These will be supported in a future release:

export GITTYUPPER_JOBS=8
export GITTYUPPER_TIMEOUT=60
export GITTYUPPER_DEPTH=10
export GITTYUPPER_VERBOSE=1
export GITTYUPPER_NO_COLOR=1
```

### Current Workaround

Use shell functions:

```bash
# In ~/.bashrc or ~/.zshrc

gittyupper-custom() {
    local jobs=${GITTYUPPER_JOBS:-4}
    local timeout=${GITTYUPPER_TIMEOUT:-30}
    gittyupper --jobs "$jobs" --timeout "$timeout" "$@"
}
```

---

## Default Settings

### Built-in Defaults

Gitty Up uses these defaults when no options are specified:

```python
# Directory scanning
max_depth: None           # Unlimited depth
follow_symlinks: False    # Don't follow symlinks

# Git operations
timeout: 30               # 30 seconds per operation
jobs: 4                   # 4 concurrent operations
pull_args: ["--all"]      # Pull from all remotes
dry_run: False            # Actually execute pulls

# Output
color: True               # Colored output enabled
verbose: False            # Normal output level
quiet: False              # Show normal messages
format: "tree"            # Tree-style output

# Exclusions (always applied)
DEFAULT_EXCLUSIONS = [
    "node_modules",
    ".venv",
    "venv",
    ".tox",
    "build",
    "dist",
    "__pycache__",
    ".git",              # Don't recurse into .git
    "*.egg-info",
    "target",            # Rust build dir
]
```

### Why These Defaults?

- **Jobs: 4** - Balance between speed and system load
- **Timeout: 30s** - Reasonable for most repositories
- **No symlinks** - Prevent loops and duplicates
- **Colored output** - Better visual feedback
- **Exclude common dirs** - Skip non-repository directories

---

## Configuration Examples

### Example 1: High-Performance Setup

For fast network and many repositories:

```bash
gittyupper --jobs 10 --timeout 15 ~/Projects
```

or create an alias:

```bash
alias gu-fast='gittyupper --jobs 10 --timeout 15'
```

### Example 2: Conservative Setup

For slow network or large repositories:

```bash
gittyupper --jobs 2 --timeout 120 ~/LargeRepos
```

### Example 3: Selective Updates

Only update work-related projects:

```bash
gittyupper --filter "work-*" --exclude "archive" ~/Projects
```

### Example 4: Automated/Scripted

For cron jobs or scripts:

```bash
gittyupper --quiet --timeout 60 ~/Projects
```

### Example 5: Development Mode

For active development with detailed feedback:

```bash
gittyupper --verbose --jobs 2 ~/CurrentWork
```

### Example 6: Large Directory Tree

Limit depth to avoid too many repositories:

```bash
gittyupper --depth 3 --exclude "test*" ~/Code
```

---

## Best Practices

### 1. Start Conservative

When first using Gitty Up on a new directory:

```bash
# First, preview what will be done
gittyupper --dry-run ~/NewDirectory

# Then run with verbose to see details
gittyupper --verbose ~/NewDirectory

# Finally, use normal mode
gittyupper ~/NewDirectory
```

### 2. Tune Concurrency

**Low concurrency (1-2 jobs):**
- Slow network connections
- Large repositories
- System resource constraints
- Debugging issues

**Medium concurrency (4-6 jobs):**
- Normal usage
- Mixed repository sizes
- Good network connection

**High concurrency (8+ jobs):**
- Fast network
- Many small repositories
- Powerful system
- Time-critical updates

### 3. Set Appropriate Timeouts

**Short timeout (15-30s):**
- Small repositories
- Fast network
- Catch hanging operations quickly

**Medium timeout (30-60s):**
- Normal repositories
- Standard network
- Default setting

**Long timeout (120-300s):**
- Large repositories (GB size)
- Slow network
- Repositories with many branches

### 4. Use Filters Effectively

**Inclusion patterns** (process only these):
```bash
gittyupper --filter "client-*" ~/Projects
```

**Exclusion patterns** (process all except these):
```bash
gittyupper --exclude "archive" --exclude "*-old" ~/Projects
```

**Combined** (include client repos, exclude old ones):
```bash
gittyupper --filter "client-*" --exclude "*-old" ~/Projects
```

### 5. Create Workflow Aliases

```bash
# Daily morning update
alias gu-morning='gittyupper ~/Work --quiet && echo "✓ All updated"'

# Pre-commit check
alias gu-check='gittyupper --dry-run --verbose'

# Quick update with high concurrency
alias gu-quick='gittyupper --jobs 10 --quiet'

# Safe update (low concurrency, verbose)
alias gu-safe='gittyupper --jobs 1 --verbose --timeout 120'
```

---

## Configuration Patterns

### Pattern 1: Multi-Environment Setup

For developers working across multiple environments:

```bash
# ~/.bashrc or ~/.zshrc

# Work repositories
alias gu-work='gittyupper ~/Work --exclude "personal" --jobs 6'

# Personal repositories  
alias gu-personal='gittyupper ~/Personal --exclude "work" --jobs 4'

# All repositories
alias gu-all='gittyupper ~ --depth 4 --exclude "Downloads" --jobs 8'
```

### Pattern 2: Project-Specific Updates

For focused work on specific projects:

```bash
# Current sprint repos
alias gu-sprint='gittyupper ~/Projects --filter "sprint-*"'

# Client-specific
alias gu-client-a='gittyupper ~/Projects --filter "clienta-*" --verbose'

# Tech stack specific
alias gu-python='gittyupper ~/Projects --filter "*-python"'
alias gu-js='gittyupper ~/Projects --filter "*-js" --filter "*-node"'
```

### Pattern 3: Time-Based Updates

For scheduled or regular updates:

```bash
# Quick morning update
alias gu-am='gittyupper ~/Active --quiet --jobs 8'

# End of day update
alias gu-pm='gittyupper ~/Active --verbose'

# Weekly comprehensive update
alias gu-weekly='gittyupper ~ --depth 5 --verbose --timeout 120'
```

---

## Troubleshooting Configuration

### Issue: Too Many Concurrent Operations

**Symptoms**: System slowdown, network congestion

**Solution**: Reduce `--jobs` value
```bash
gittyupper --jobs 2 ~/Projects
```

### Issue: Operations Timing Out

**Symptoms**: Many timeout errors

**Solution**: Increase `--timeout` value
```bash
gittyupper --timeout 120 ~/Projects
```

### Issue: Too Many Repositories Found

**Symptoms**: Updates take too long

**Solutions**:
- Use `--depth` to limit scanning
- Use `--filter` to process only needed repos
- Use `--exclude` to skip unnecessary repos

```bash
gittyupper --depth 3 --exclude "archive*" ~/Projects
```

### Issue: Want Different Settings Per Directory

**Current Solution**: Use shell aliases or functions

```bash
# In ~/.bashrc
gu() {
    case "$1" in
        work)
            gittyupper ~/Work --jobs 8 --exclude "archive"
            ;;
        personal)
            gittyupper ~/Personal --jobs 4 --verbose
            ;;
        *)
            gittyupper "$@"
            ;;
    esac
}

# Usage:
# gu work
# gu personal
# gu --dry-run ~/Other
```

---

## Future Configuration Features

Features planned for future releases:

### 1. Configuration File Support
- YAML configuration files
- Multiple config file locations
- Configuration inheritance

### 2. Per-Repository Settings
```yaml
repositories:
  large-repo:
    timeout: 300
    jobs: 1
  
  quick-repos:
    timeout: 15
    jobs: 10
```

### 3. Profiles
```yaml
profiles:
  work:
    path: ~/Work
    exclusions: ["archive*"]
    jobs: 8
  
  personal:
    path: ~/Personal
    verbose: true
    jobs: 4
```

Usage: `gittyupper --profile work`

### 4. Custom Git Commands
```yaml
git:
  pull_command: ["pull", "--rebase", "--autostash"]
```

---

## Getting Help

- **See all options**: `gittyupper --help`
- **Usage examples**: See [USAGE.md](USAGE.md)
- **Troubleshooting**: See [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- **Report issues**: GitHub Issues

---

*Configuration file support coming soon!*

