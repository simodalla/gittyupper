# Gitty Up - Usage Guide

Comprehensive guide to using Gitty Up for managing your git repositories.

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Basic Usage](#basic-usage)
3. [Command-Line Options](#command-line-options)
4. [Common Workflows](#common-workflows)
5. [Output Understanding](#output-understanding)
6. [Advanced Usage](#advanced-usage)
7. [Tips & Best Practices](#tips--best-practices)

---

## Quick Start

### Installation

```bash
# From source (for now)
cd /path/to/gittyupper
source venv/bin/activate
python -m gittyupper --help
```

### Basic Commands

```bash
# Update all repos in current directory
gittyupper

# Update repos in a specific directory
gittyupper ~/Projects

# Preview what would be updated (dry-run)
gittyupper --dry-run

# Show detailed output
gittyupper --verbose
```

---

## Basic Usage

### Update All Repositories

The simplest usage - update all git repositories in the current directory:

```bash
gittyupper
```

**What it does:**
1. Recursively scans current directory for git repositories
2. Finds all directories containing `.git` folders
3. Runs `git pull --all` on each repository
4. Shows colored status for each operation
5. Displays summary statistics

### Update Repositories in Specific Directory

```bash
gittyupper ~/Projects
```

This scans and updates all repositories under `~/Projects`.

### Dry Run Mode

Preview what would be updated without making any changes:

```bash
gittyupper --dry-run ~/Projects
```

**Use cases:**
- Check which repos need updating before committing
- Verify repository discovery is working correctly
- Preview operations before running them

---

## Command-Line Options

### Path Argument

```bash
gittyupper [PATH]
```

- **Default**: Current directory (`.`)
- **Description**: Root directory to scan for repositories
- **Example**: `gittyupper ~/Development`

### `-d, --depth INTEGER`

Limit how deep to traverse the directory tree:

```bash
gittyupper --depth 3 ~/Projects
```

- **Default**: Unlimited (scans all subdirectories)
- **Use case**: Prevent scanning very deep nested directories
- **Example**: `--depth 2` stops after 2 levels of subdirectories

### `-n, --dry-run`

Preview operations without executing git pull:

```bash
gittyupper --dry-run
```

- **Effect**: Shows what would be done without making changes
- **Use case**: Verify before running, check for issues

### `-v, --verbose`

Show detailed output including error details:

```bash
gittyupper --verbose ~/Code
```

- **Shows**: Full git command output, detailed error messages
- **Use case**: Debugging issues, understanding what's happening

### `-q, --quiet`

Minimal output (errors only):

```bash
gittyupper --quiet ~/Projects
```

- **Shows**: Only errors and final summary
- **Use case**: Running in scripts, cron jobs

### `-j, --jobs INTEGER`

Number of concurrent git operations:

```bash
gittyupper --jobs 8 ~/Projects
```

- **Default**: 4
- **Range**: 1 to N (practical limit ~20)
- **Use case**: 
  - Higher values for faster updates (if network allows)
  - Lower values to reduce system load

### `-f, --filter PATTERN`

Only process repositories matching pattern:

```bash
gittyupper --filter "*python*" ~/Projects
```

- **Supports**: Wildcards (`*`, `?`)
- **Matches**: Repository directory name or path
- **Example**: `--filter "work-*"` matches work-project1, work-project2, etc.

### `-e, --exclude PATTERN`

Exclude repositories matching pattern (can use multiple times):

```bash
gittyupper --exclude "archive" --exclude "old-*" ~/Projects
```

- **Supports**: Wildcards (`*`, `?`)
- **Multiple**: Can specify multiple exclusion patterns
- **Example**: `--exclude "test-*"` excludes all test repositories

### `--no-color`

Disable colored output:

```bash
gittyupper --no-color
```

- **Use case**: Piping output, logging, terminals without color support

### `--timeout INTEGER`

Git operation timeout in seconds:

```bash
gittyupper --timeout 60 ~/Projects
```

- **Default**: 30 seconds
- **Use case**: Large repositories, slow network connections
- **Example**: `--timeout 120` for very large repos

### `--version`

Show version information:

```bash
gittyupper --version
```

### `--help`

Show help message with all options:

```bash
gittyupper --help
```

---

## Common Workflows

### 1. Daily Development Workflow

**Start of day - update all work projects:**

```bash
gittyupper ~/Work --verbose
```

**Before starting work - dry run check:**

```bash
gittyupper --dry-run ~/CurrentProject
```

### 2. Multi-Machine Synchronization

**On machine 1 (after work):**
```bash
# Push your changes
cd ~/project
git add .
git commit -m "Day's work"
git push

# Update all other projects
gittyupper ~/Projects --quiet
```

**On machine 2 (before work):**
```bash
# Pull all updates
gittyupper ~/Projects
```

### 3. Managing Large Repository Collections

**Update with controlled concurrency:**

```bash
gittyupper --jobs 2 --timeout 120 ~/LargeProjects
```

**Update only specific repositories:**

```bash
gittyupper --filter "client-*" ~/Projects
```

### 4. Continuous Integration / Scripts

**In a cron job or script:**

```bash
#!/bin/bash
# Update all repos quietly, log errors only
gittyupper --quiet ~/Projects 2>&1 | tee -a ~/git-updates.log

# Check exit code
if [ $? -ne 0 ]; then
    echo "Some repositories failed to update" | mail -s "Git Update Alert" admin@example.com
fi
```

### 5. Selective Updates

**Update only Python projects:**

```bash
gittyupper --filter "*python*" ~/Projects
```

**Update everything except archives:**

```bash
gittyupper --exclude "archive" --exclude "*-old" ~/Projects
```

### 6. Handling Problematic Repositories

**Find repos with uncommitted changes:**

```bash
gittyupper --dry-run --verbose ~/Projects | grep "uncommitted"
```

**Update with depth limit to skip nested repos:**

```bash
gittyupper --depth 2 ~/Projects
```

---

## Output Understanding

### Status Icons

Gitty Up uses colored icons to show repository status:

- **✓ (Green)**: Successful operation
  - Repository updated successfully
  - Already up-to-date (no changes)
  - Fast-forward merge completed

- **⚠ (Yellow)**: Warning / Skipped
  - Uncommitted changes present
  - No remote repository configured
  - Operation skipped for safety

- **✗ (Red)**: Error
  - Pull failed
  - Authentication failed
  - Network timeout
  - Permission denied
  - Merge conflict detected

### Output Example

```
============================================================
  Gitty Up! 🚀  v0.1.0
============================================================

Scanning: /Users/dev/Projects

🔍 Scanning for git repositories...

✓ Found 5 repositories

📥 Pulling repositories...

✓ project-a
  └─ Already up to date

✓ project-b
  └─ Fast-forward (3 files changed)

⚠ project-c
  └─ Repository has uncommitted changes

✗ project-d
  └─ Error: Authentication failed

⚠ project-e
  └─ No remote repository configured

────────────────────────────────────────────────────────────
Summary:
  Repositories found: 5
  Successfully updated: 2
  Skipped: 2
  Failed: 1

Total time: 2.34 seconds
────────────────────────────────────────────────────────────
```

### Understanding Exit Codes

Gitty Up returns different exit codes for scripting:

- **0**: Success (all repositories updated)
- **1**: Partial success (some repositories failed)
- **2**: Failure (all repositories failed to update)
- **3**: Configuration error
- **4**: Invalid path provided
- **130**: Interrupted by user (Ctrl+C)

**Example usage in script:**

```bash
#!/bin/bash
gittyupper ~/Projects

case $? in
    0)
        echo "All repositories updated successfully"
        ;;
    1)
        echo "Some repositories had issues"
        ;;
    2)
        echo "All updates failed"
        ;;
    *)
        echo "Error occurred"
        ;;
esac
```

---

## Advanced Usage

### 1. Combining Options

**Quiet mode with increased concurrency:**

```bash
gittyupper --quiet --jobs 10 ~/Projects
```

**Verbose dry-run with filtering:**

```bash
gittyupper --verbose --dry-run --filter "work-*" ~/Projects
```

**Limited depth with exclusions:**

```bash
gittyupper --depth 3 --exclude "node_modules" --exclude ".venv" ~/Code
```

### 2. Working with Large Repositories

For repositories with large histories or slow networks:

```bash
gittyupper --timeout 300 --jobs 1 ~/LargeRepos
```

- `--timeout 300`: 5-minute timeout per repository
- `--jobs 1`: One at a time to avoid network congestion

### 3. Pattern Matching Examples

**Match by prefix:**
```bash
gittyupper --filter "client-*"  # client-abc, client-xyz
```

**Match by suffix:**
```bash
gittyupper --filter "*-python"  # project-python, tool-python
```

**Match by content:**
```bash
gittyupper --filter "*web*"  # webapp, website, web-tools
```

**Exclude patterns:**
```bash
gittyupper --exclude "test*" --exclude "*backup"
```

### 4. Monitoring Progress

**Real-time verbose output:**
```bash
gittyupper --verbose ~/Projects 2>&1 | tee git-update-$(date +%Y%m%d).log
```

This logs all output to a dated file while showing it on screen.

### 5. Handling Different Scenarios

**Repositories with uncommitted changes:**

Gitty Up will skip these with a warning. To update them:

1. Commit or stash changes first
2. Then run `gittyupper`

**Detached HEAD state:**

Gitty Up will attempt to pull but may report issues. Fix manually:

```bash
cd problem-repo
git checkout main  # or your default branch
```

**Authentication issues:**

If you see authentication failures:

1. Check your SSH keys or credentials
2. Use credential helpers: `git config --global credential.helper store`
3. Or use SSH keys with ssh-agent

---

## Tips & Best Practices

### 1. Regular Updates

**Daily routine:**
```bash
# Add to your shell startup (~/.bashrc or ~/.zshrc)
alias git-morning="gittyupper ~/Projects --quiet && echo '✓ All repos updated'"
```

### 2. Safe Practices

**Always dry-run first on new directories:**
```bash
gittyupper --dry-run ~/NewProjectFolder
```

**Use verbose mode when troubleshooting:**
```bash
gittyupper --verbose ~/ProblemRepo
```

### 3. Performance Optimization

**For many small repos (fast network):**
```bash
gittyupper --jobs 8 ~/ManySmallRepos
```

**For few large repos (slow network):**
```bash
gittyupper --jobs 2 --timeout 120 ~/LargeRepos
```

### 4. Directory Organization

Organize your projects for efficient updates:

```
~/Projects/
├── active/           # Current projects
├── archived/         # Old projects
└── experiments/      # Test projects
```

Then update selectively:
```bash
gittyupper ~/Projects/active
gittyupper --exclude "test*" ~/Projects/experiments
```

### 5. Automation

**Cron job (runs daily at 8 AM):**

```bash
# Add to crontab (crontab -e)
0 8 * * * /path/to/venv/bin/gittyupper ~/Projects --quiet >> ~/git-updates.log 2>&1
```

**Pre-work script:**

```bash
#!/bin/bash
# ~/bin/start-work.sh

echo "Updating repositories..."
gittyupper ~/Work --quiet

echo "Ready to work! ✓"
```

### 6. Troubleshooting Common Issues

**Issue: "Repository has uncommitted changes"**
- Solution: Commit or stash changes, then update

**Issue: "Authentication failed"**
- Solution: Check SSH keys, credentials, or use credential helper

**Issue: "Permission denied"**
- Solution: Check directory permissions

**Issue: "Network timeout"**
- Solution: Increase timeout with `--timeout 60` or check network

**Issue: "Too many repositories, too slow"**
- Solution: Use `--jobs` to increase concurrency or `--filter` to limit scope

---

## Examples Summary

### Common Commands

```bash
# Basic update
gittyupper

# Specific directory
gittyupper ~/Projects

# Dry run
gittyupper --dry-run

# Verbose output
gittyupper -v ~/Code

# Quiet mode
gittyupper -q ~/Projects

# With concurrency
gittyupper --jobs 8 ~/Projects

# With filtering
gittyupper --filter "*python*" ~/Projects

# With exclusions
gittyupper --exclude "archive" --exclude "old-*" ~/Projects

# Limited depth
gittyupper --depth 2 ~/Projects

# Increased timeout
gittyupper --timeout 120 ~/LargeRepos

# Combined options
gittyupper -v --jobs 4 --depth 3 --exclude "test*" ~/Projects
```

---

## Getting Help

- **Command help**: `gittyupper --help`
- **Version info**: `gittyupper --version`
- **Troubleshooting**: See [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- **Configuration**: See [CONFIGURATION.md](CONFIGURATION.md)
- **GitHub Issues**: Report bugs or request features

---

*Happy Git pulling! 🚀*

