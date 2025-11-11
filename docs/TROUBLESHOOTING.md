# Gitty Up - Troubleshooting Guide

Solutions to common issues and problems.

---

## Table of Contents

1. [Common Issues](#common-issues)
2. [Error Messages](#error-messages)
3. [Performance Problems](#performance-problems)
4. [Git-Specific Issues](#git-specific-issues)
5. [Platform-Specific Issues](#platform-specific-issues)
6. [Advanced Troubleshooting](#advanced-troubleshooting)
7. [Getting Help](#getting-help)

---

## Common Issues

### Issue: "Repository has uncommitted changes"

**Status**: ⚠️ Warning (Yellow)

**What it means**: The repository has uncommitted or unstaged changes that would be overwritten by a pull.

**Solutions**:

1. **Commit your changes**:
   ```bash
   cd /path/to/repo
   git add .
   git commit -m "Your message"
   # Then run gittyupper again
   ```

2. **Stash your changes**:
   ```bash
   cd /path/to/repo
   git stash
   # Then run gittyupper again
   # Later: git stash pop
   ```

3. **Discard changes** (⚠️ careful!):
   ```bash
   cd /path/to/repo
   git reset --hard
   # Then run gittyupper again
   ```

**Prevention**: Commit or stash before running `gittyupper`.

---

### Issue: "No remote repository configured"

**Status**: ⚠️ Warning (Yellow)

**What it means**: The repository doesn't have a remote configured to pull from.

**Check remotes**:
```bash
cd /path/to/repo
git remote -v
```

**Solutions**:

1. **Add a remote**:
   ```bash
   cd /path/to/repo
   git remote add origin https://github.com/user/repo.git
   ```

2. **This is a local-only repo**: If intentional, this is fine. Gitty Up will skip it.

3. **Exclude from scanning**:
   ```bash
   gittyupper --exclude "local-repo-name" ~/Projects
   ```

---

### Issue: "Authentication failed"

**Status**: ✗ Error (Red)

**What it means**: Git cannot authenticate with the remote repository.

**Solutions**:

1. **For HTTPS repos** - Use credential helper:
   ```bash
   git config --global credential.helper store
   # Then manually pull once to save credentials
   cd /path/to/repo
   git pull
   ```

2. **For SSH repos** - Check SSH keys:
   ```bash
   # Test SSH connection
   ssh -T git@github.com
   
   # Add key if needed
   ssh-add ~/.ssh/id_rsa
   
   # Or start ssh-agent
   eval "$(ssh-agent -s)"
   ssh-add
   ```

3. **Use SSH instead of HTTPS**:
   ```bash
   cd /path/to/repo
   git remote set-url origin git@github.com:user/repo.git
   ```

4. **Check repository access**: Ensure you have pull permissions.

---

### Issue: "Operation timed out"

**Status**: ✗ Error (Red)

**What it means**: The git pull took longer than the timeout period.

**Solutions**:

1. **Increase timeout**:
   ```bash
   gittyupper --timeout 120 ~/Projects  # 2 minutes
   ```

2. **Reduce concurrent operations**:
   ```bash
   gittyupper --jobs 2 --timeout 120 ~/Projects
   ```

3. **Check network connection**:
   ```bash
   ping github.com
   ```

4. **Update one repository at a time**:
   ```bash
   gittyupper --jobs 1 --timeout 300 ~/LargeRepo
   ```

---

### Issue: "Permission denied"

**Status**: ✗ Error (Red)

**What it means**: Insufficient permissions to access the directory or repository.

**Solutions**:

1. **Check directory permissions**:
   ```bash
   ls -la /path/to/repo
   ```

2. **Fix permissions**:
   ```bash
   sudo chown -R $USER:$USER /path/to/repo
   ```

3. **Run with appropriate permissions**: Don't run as root unless necessary.

---

### Issue: Merge Conflicts Detected

**Status**: ✗ Error (Red)

**What it means**: Local changes conflict with remote changes.

**Solution**: Manual intervention required:

```bash
cd /path/to/repo
git status  # See conflicting files
# Resolve conflicts manually
git add resolved-files
git commit
```

**Prevention**: Always commit or stash before updating.

---

### Issue: Too Many Repositories Found

**Status**: ⚠️ Performance concern

**Symptoms**: Scan takes a long time, finds too many repos.

**Solutions**:

1. **Limit depth**:
   ```bash
   gittyupper --depth 3 ~/Projects
   ```

2. **Use exclusions**:
   ```bash
   gittyupper --exclude "archive*" --exclude "old*" ~/Projects
   ```

3. **Use filtering**:
   ```bash
   gittyupper --filter "active-*" ~/Projects
   ```

4. **Scan specific subdirectory**:
   ```bash
   gittyupper ~/Projects/active
   ```

---

## Error Messages

### "Path does not exist"

**Error Code**: 4

**Cause**: The specified path doesn't exist.

**Solution**:
```bash
# Check path
ls -d ~/Projects

# Use correct path
gittyupper ~/correct/path
```

---

### "Path is not a directory"

**Error Code**: 4

**Cause**: The path points to a file, not a directory.

**Solution**: Provide a directory path, not a file.

---

### "Git command not found"

**Error Code**: 3

**Cause**: Git is not installed or not in PATH.

**Solutions**:

1. **Install git**:
   ```bash
   # macOS
   brew install git
   
   # Ubuntu/Debian
   sudo apt-get install git
   
   # Fedora
   sudo dnf install git
   ```

2. **Check PATH**:
   ```bash
   which git
   echo $PATH
   ```

---

### "Unexpected error"

**Error Code**: 1

**Cause**: Unknown error occurred.

**Solutions**:

1. **Run with verbose mode**:
   ```bash
   gittyupper --verbose ~/Projects
   ```

2. **Check the error message** for specific details.

3. **Try dry-run first**:
   ```bash
   gittyupper --dry-run ~/Projects
   ```

---

## Performance Problems

### Problem: Updates Are Too Slow

**Symptoms**: Takes a long time to update repositories.

**Diagnosis**:

1. **Check if it's the scanning or pulling**:
   ```bash
   time gittyupper --dry-run ~/Projects  # Just scanning
   time gittyupper ~/Projects             # Full update
   ```

2. **Check number of repositories**:
   ```bash
   find ~/Projects -name .git -type d | wc -l
   ```

**Solutions**:

1. **Increase concurrency**:
   ```bash
   gittyupper --jobs 8 ~/Projects
   ```

2. **Limit scope**:
   ```bash
   gittyupper --depth 3 --exclude "archive*" ~/Projects
   ```

3. **Update in batches**:
   ```bash
   gittyupper ~/Projects/active
   gittyupper ~/Projects/work
   # etc.
   ```

---

### Problem: System Becomes Unresponsive

**Symptoms**: Computer slows down during updates.

**Solutions**:

1. **Reduce concurrent operations**:
   ```bash
   gittyupper --jobs 2 ~/Projects
   ```

2. **Increase timeout** (fewer retries):
   ```bash
   gittyupper --jobs 2 --timeout 120 ~/Projects
   ```

3. **Run at low priority**:
   ```bash
   nice -n 10 gittyupper ~/Projects
   ```

---

### Problem: High Memory Usage

**Symptoms**: System runs out of memory.

**Solutions**:

1. **Reduce concurrent operations**:
   ```bash
   gittyupper --jobs 1 ~/Projects
   ```

2. **Update in batches**: Split into smaller groups.

3. **Check for memory leaks**: Report issue on GitHub.

---

## Git-Specific Issues

### Issue: Detached HEAD State

**Symptoms**: Warning about detached HEAD.

**What it means**: Repository is not on a branch.

**Solution**:
```bash
cd /path/to/repo
git branch        # See current state
git checkout main # Or your default branch
```

**Then run gittyupper again.**

---

### Issue: Diverged Branches

**Symptoms**: "Your branch and 'origin/main' have diverged"

**What it means**: Local and remote histories have diverged.

**Solution**: Manual intervention required:

```bash
cd /path/to/repo

# Option 1: Merge
git pull origin main

# Option 2: Rebase
git pull --rebase origin main

# Option 3: Reset (⚠️ loses local commits)
git reset --hard origin/main
```

---

### Issue: Large File Transfer

**Symptoms**: Timeout on repositories with large files.

**Solutions**:

1. **Increase timeout**:
   ```bash
   gittyupper --timeout 600 ~/LargeRepo  # 10 minutes
   ```

2. **Use Git LFS** if repository uses large files:
   ```bash
   cd /path/to/repo
   git lfs install
   git lfs pull
   ```

3. **Update separately**:
   ```bash
   cd /path/to/large-repo
   git pull
   ```

---

### Issue: Submodule Problems

**Symptoms**: Submodules not updated.

**Current Status**: Gitty Up only pulls the main repository.

**Workaround**: Update submodules separately:

```bash
cd /path/to/repo
git submodule update --init --recursive
```

**Future**: Submodule support planned for future release.

---

## Platform-Specific Issues

### macOS Issues

**Issue**: "Operation not permitted"

**Cause**: macOS security restrictions.

**Solutions**:

1. Grant Terminal full disk access:
   - System Preferences → Security & Privacy → Privacy
   - Select "Full Disk Access"
   - Add Terminal (or your terminal app)

2. Check directory permissions:
   ```bash
   ls -la ~/Projects
   ```

---

### Linux Issues

**Issue**: "Too many open files"

**Cause**: System limit on open file descriptors.

**Solution**: Increase limit:

```bash
# Temporary
ulimit -n 4096

# Permanent (add to /etc/security/limits.conf)
* soft nofile 4096
* hard nofile 8192
```

Then run gittyupper again.

---

### Windows Issues (Future)

**Note**: Windows support is planned but not yet tested.

**Potential issues**:
- Path format differences
- Line ending issues
- Permission models

**Workaround**: Use WSL (Windows Subsystem for Linux) for now.

---

## Advanced Troubleshooting

### Enable Detailed Logging

**Run with maximum verbosity**:

```bash
gittyupper --verbose ~/Projects 2>&1 | tee gittyup-debug.log
```

This captures all output to a file for analysis.

---

### Test Individual Repository

**Isolate the problem**:

```bash
# Test one repository
cd /path/to/problem-repo
git pull --all

# Check what gittyupper sees
gittyupper --dry-run --verbose /path/to/problem-repo
```

---

### Check Git Configuration

**Verify git setup**:

```bash
cd /path/to/repo

# Check remotes
git remote -v

# Check branch
git branch -vv

# Check status
git status

# Check config
git config --list
```

---

### Verify Installation

**Check gittyupper installation**:

```bash
# Check version
gittyupper --version

# Check Python version
python --version  # Should be 3.10+

# Check dependencies
pip list | grep -E "click|colorama|pyyaml"
```

---

### Reset Git Configuration

**If git is misconfigured**:

```bash
cd /path/to/repo

# Reset to track remote branch
git branch --set-upstream-to=origin/main main

# Verify
git branch -vv
```

---

## Common Workflows Issues

### Issue: Can't Update While Working

**Problem**: Don't want to interrupt current work.

**Solution**: Use different terminal or background:

```bash
# In separate terminal
gittyupper --exclude "current-project" ~/Projects

# Or run in background (careful!)
nohup gittyupper ~/Projects > ~/gittyup.log 2>&1 &
```

---

### Issue: Some Repos Always Fail

**Problem**: Certain repositories consistently fail.

**Solution**: Exclude them:

```bash
# Exclude specific repos
gittyupper --exclude "problem-repo" ~/Projects

# Or fix and update separately
cd ~/Projects/problem-repo
# Fix the issue
git pull
```

---

### Issue: Need Different Settings Per Repo

**Problem**: Different repositories need different timeouts/settings.

**Current Workaround**: Use aliases:

```bash
alias gu-normal='gittyupper --timeout 30'
alias gu-large='gittyupper --timeout 300 --jobs 1'

# Then:
gu-normal ~/Projects/small-repos
gu-large ~/Projects/large-repo
```

**Future**: Configuration files will support per-repo settings.

---

## Debugging Checklist

When something goes wrong, check these:

- [ ] **Git is installed**: `git --version`
- [ ] **Path exists**: `ls -d ~/Projects`
- [ ] **Path is accessible**: `cd ~/Projects && ls`
- [ ] **Repositories are valid**: `ls -d ~/Projects/*/.git`
- [ ] **Network is working**: `ping github.com`
- [ ] **Credentials are set up**: `git config --list | grep credential`
- [ ] **SSH keys work**: `ssh -T git@github.com`
- [ ] **No uncommitted changes**: `git status` in repos
- [ ] **Remotes are configured**: `git remote -v` in repos
- [ ] **Verbose mode used**: `gittyupper --verbose`
- [ ] **Dry-run first**: `gittyupper --dry-run`

---

## Error Code Reference

| Code | Meaning | Solution |
|------|---------|----------|
| 0 | Success | All repositories updated |
| 1 | Partial success | Some repos failed, check output |
| 2 | All failed | Check network, permissions, auth |
| 3 | Config error | Check command-line options |
| 4 | Invalid path | Verify path exists and is directory |
| 130 | Interrupted | User pressed Ctrl+C |

**In scripts**:

```bash
gittyupper ~/Projects
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "All good!"
elif [ $EXIT_CODE -eq 1 ]; then
    echo "Some issues, check logs"
else
    echo "Failed, exit code: $EXIT_CODE"
fi
```

---

## Getting Help

### Before Asking for Help

1. **Try verbose mode**: `gittyupper --verbose`
2. **Try dry-run**: `gittyupper --dry-run`
3. **Check this guide**: Review relevant sections
4. **Test manually**: Try `git pull` in problem repos
5. **Check git status**: Run `git status` in repos

### Reporting Issues

When reporting a bug, include:

1. **Version**: `gittyupper --version`
2. **Platform**: OS and version
3. **Command used**: Exact command that failed
4. **Error message**: Full error output
5. **Verbose output**: Run with `--verbose`
6. **Expected behavior**: What you expected to happen
7. **Actual behavior**: What actually happened

**Example bug report**:

```
Version: gittyupper 0.1.0
Platform: macOS 14.0
Command: gittyupper --jobs 8 ~/Projects
Error: TimeoutError on repo-x
Expected: Repository updates successfully
Actual: Times out after 30 seconds

Verbose output:
[paste verbose output here]
```

### Getting Support

- **Documentation**: Check [USAGE.md](USAGE.md) and [CONFIGURATION.md](CONFIGURATION.md)
- **GitHub Issues**: Report bugs and request features
- **Discussions**: Ask questions in GitHub Discussions

---

## Quick Reference

### Common Commands for Troubleshooting

```bash
# Dry run to test
gittyupper --dry-run ~/Projects

# Verbose for debugging
gittyupper --verbose ~/Projects

# Single repo at a time
gittyupper --jobs 1 ~/Projects

# Increased timeout
gittyupper --timeout 120 ~/Projects

# Exclude problems
gittyupper --exclude "problem-repo" ~/Projects

# Limited scope
gittyupper --depth 2 ~/Projects

# Check specific repo
cd /path/to/repo && git pull --all
```

---

*Having issues not covered here? Please open a GitHub issue!*

