# Gitty Up - Technical Specification

**Version:** 1.0  
**Date:** November 8, 2025  
**Companion to**: project-plan.md

---

## 1. Module Specifications

### 1.1 CLI Module (`cli.py`)

**Purpose**: Handle command-line interface, argument parsing, and orchestration

**Key Functions**:
```python
def main() -> None:
    """Entry point for CLI application."""
    
def run_scan(path: Path, options: ScanOptions) -> ScanResult:
    """Orchestrate the scanning and updating process."""
    
def display_results(result: ScanResult, options: OutputOptions) -> None:
    """Display formatted results to user."""
```

**Dependencies**:
- click for CLI framework
- All other internal modules

**Key Design Patterns**:
- Command pattern for CLI commands
- Dependency injection for testability
- Configuration builder pattern

---

### 1.2 Scanner Module (`scanner.py`)

**Purpose**: Traverse directories and identify git repositories

**Key Functions**:
```python
async def scan_directory(
    root: Path,
    options: ScanOptions
) -> list[RepositoryInfo]:
    """Asynchronously scan directory tree for git repos."""
    
async def is_git_repository(path: Path) -> bool:
    """Check if directory contains a .git folder."""
    
def should_skip_directory(path: Path, exclusions: list[str]) -> bool:
    """Determine if directory should be skipped."""
    
async def get_repository_info(repo_path: Path) -> RepositoryInfo:
    """Gather information about a git repository."""
```

**Data Structures**:
```python
@dataclass
class ScanOptions:
    max_depth: Optional[int]
    exclusions: list[str]
    inclusions: list[str]
    follow_symlinks: bool

@dataclass
class RepositoryInfo:
    path: Path
    current_branch: Optional[str]
    has_uncommitted_changes: bool
    remote_urls: list[str]
    is_detached: bool
```

**Algorithm**:
1. Start from root path
2. Use async file system operations
3. For each directory:
   - Check if should skip (exclusions, depth)
   - Check if it's a git repo (.git exists)
   - If yes, gather repo info
   - If no, recurse into subdirectories
4. Return list of RepositoryInfo objects

**Performance Optimizations**:
- Use semaphore to limit concurrent file operations
- Early termination for deep paths
- Skip common non-repo directories immediately
- Cache directory stat results

---

### 1.3 Git Operations Module (`git_operations.py`)

**Purpose**: Execute git commands and parse results

**Key Functions**:
```python
async def pull_repository(
    repo: RepositoryInfo,
    options: GitOptions
) -> PullResult:
    """Execute git pull on repository."""
    
async def fetch_dry_run(repo: RepositoryInfo) -> FetchResult:
    """Perform dry-run fetch to check for updates."""
    
async def get_current_branch(repo_path: Path) -> Optional[str]:
    """Get current branch name."""
    
async def has_uncommitted_changes(repo_path: Path) -> bool:
    """Check for uncommitted changes."""
    
async def get_remote_urls(repo_path: Path) -> list[str]:
    """Get list of remote URLs."""
    
def parse_pull_output(stdout: str, stderr: str) -> PullStatus:
    """Parse git pull output to determine status."""
```

**Data Structures**:
```python
@dataclass
class GitOptions:
    timeout: int
    pull_args: list[str]
    dry_run: bool

@dataclass
class PullResult:
    repo: RepositoryInfo
    status: PullStatus
    message: str
    files_changed: Optional[int]
    insertions: Optional[int]
    deletions: Optional[int]
    duration: float

class PullStatus(Enum):
    SUCCESS = "success"
    ALREADY_UPDATED = "already_updated"
    FAST_FORWARD = "fast_forward"
    CONFLICT = "conflict"
    ERROR = "error"
    UNCOMMITTED_CHANGES = "uncommitted_changes"
    NO_REMOTE = "no_remote"
    AUTH_FAILED = "auth_failed"
    TIMEOUT = "timeout"
```

**Git Command Execution**:
```python
# Use asyncio.create_subprocess_exec, NOT shell=True
process = await asyncio.create_subprocess_exec(
    'git', '-C', str(repo_path), 'pull', '--all',
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE
)

stdout, stderr = await asyncio.wait_for(
    process.communicate(),
    timeout=options.timeout
)
```

**Status Detection Patterns**:
```python
PULL_PATTERNS = {
    PullStatus.ALREADY_UPDATED: [
        "Already up to date",
        "Already up-to-date"
    ],
    PullStatus.FAST_FORWARD: [
        "Fast-forward"
    ],
    PullStatus.CONFLICT: [
        "CONFLICT",
        "Automatic merge failed"
    ],
    PullStatus.UNCOMMITTED_CHANGES: [
        "Please commit your changes",
        "Your local changes would be overwritten"
    ],
    PullStatus.AUTH_FAILED: [
        "Authentication failed",
        "Permission denied",
        "Could not read from remote"
    ]
}
```

---

### 1.4 Output Module (`output.py`)

**Purpose**: Format and display results with colors and structure

**Key Functions**:
```python
def format_repository_result(
    result: PullResult,
    options: OutputOptions
) -> str:
    """Format single repository result."""
    
def format_summary(results: list[PullResult]) -> str:
    """Format summary statistics."""
    
def print_progress(current: int, total: int, repo_path: Path) -> None:
    """Display progress indicator."""
    
def get_status_color(status: PullStatus) -> str:
    """Get color code for status."""
    
def format_json_output(results: list[PullResult]) -> str:
    """Format results as JSON."""
```

**Data Structures**:
```python
@dataclass
class OutputOptions:
    color: bool
    verbose: bool
    quiet: bool
    format: OutputFormat  # tree, flat, json

class OutputFormat(Enum):
    TREE = "tree"
    FLAT = "flat"
    JSON = "json"
```

**Color Scheme**:
```python
STATUS_COLORS = {
    PullStatus.SUCCESS: Fore.GREEN,
    PullStatus.ALREADY_UPDATED: Fore.GREEN,
    PullStatus.FAST_FORWARD: Fore.GREEN,
    PullStatus.CONFLICT: Fore.RED,
    PullStatus.ERROR: Fore.RED,
    PullStatus.UNCOMMITTED_CHANGES: Fore.YELLOW,
    PullStatus.NO_REMOTE: Fore.YELLOW,
    PullStatus.AUTH_FAILED: Fore.RED,
    PullStatus.TIMEOUT: Fore.RED,
}
```

**Output Examples**:

Tree format:
```
Scanning /Users/dev/Projects...

✓ project-a [main]
  └─ Already up to date

✓ project-b [develop]
  └─ Fast-forward: 3 files changed, 45 insertions(+), 12 deletions(-)

⚠ project-c [feature/new-thing]
  └─ Uncommitted changes, skipping pull

✗ project-d [main]
  └─ Error: Authentication failed

────────────────────────────────────────
Summary:
  Repositories found: 4
  Successfully updated: 2
  Already up to date: 1
  Skipped: 1
  Failed: 1
  
Total time: 3.2 seconds
```

Flat format:
```
[✓] /Users/dev/Projects/project-a - Already up to date
[✓] /Users/dev/Projects/project-b - Updated (3 files)
[⚠] /Users/dev/Projects/project-c - Skipped: uncommitted changes
[✗] /Users/dev/Projects/project-d - Failed: authentication
```

---

### 1.5 Configuration Module (`config.py`)

**Purpose**: Load and manage configuration from files and CLI args

**Key Functions**:
```python
def load_configuration(
    config_path: Optional[Path] = None
) -> Configuration:
    """Load configuration from files with priority order."""
    
def find_config_files() -> list[Path]:
    """Find all applicable config files."""
    
def merge_configurations(configs: list[dict]) -> Configuration:
    """Merge multiple config sources with priority."""
    
def validate_configuration(config: Configuration) -> None:
    """Validate configuration values."""
```

**Data Structures**:
```python
@dataclass
class Configuration:
    defaults: DefaultOptions
    exclusions: list[str]
    inclusions: list[str]
    git: GitOptions
    output: OutputOptions
    
@dataclass
class DefaultOptions:
    depth: Optional[int]
    jobs: int
    verbose: bool
    dry_run: bool
```

**Configuration File Format (YAML)**:
```yaml
# .gittyupper.yaml
version: 1

defaults:
  depth: 10
  jobs: 4
  verbose: false
  dry_run: false

exclusions:
  - "node_modules"
  - ".venv"
  - "venv"
  - ".tox"
  - "build"
  - "dist"
  - ".git"
  - "__pycache__"
  - "*.egg-info"

inclusions:
  # Only scan these patterns if specified
  # - "*python*"

git:
  timeout: 30
  pull_args:
    - "--all"
  # Alternative: ["--rebase", "--autostash"]

output:
  color: true
  format: "tree"  # tree, flat, json
  show_progress: true
```

**Configuration Priority** (highest to lowest):
1. CLI arguments
2. `.gittyupper.yaml` in current directory
3. `~/.config/gittyupper/config.yaml`
4. Built-in defaults

---

### 1.6 Models Module (`models.py`)

**Purpose**: Define all data classes and types

**Contents**:
- All @dataclass definitions
- Enums
- Type aliases
- Constants

**Example**:
```python
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

# Enums
class PullStatus(Enum):
    SUCCESS = "success"
    ALREADY_UPDATED = "already_updated"
    # ... more statuses

class OutputFormat(Enum):
    TREE = "tree"
    FLAT = "flat"
    JSON = "json"

# Data classes
@dataclass
class RepositoryInfo:
    path: Path
    current_branch: Optional[str]
    has_uncommitted_changes: bool
    remote_urls: list[str]
    is_detached: bool

@dataclass
class PullResult:
    repo: RepositoryInfo
    status: PullStatus
    message: str
    files_changed: Optional[int]
    insertions: Optional[int]
    deletions: Optional[int]
    duration: float

@dataclass
class ScanResult:
    repositories: list[RepositoryInfo]
    pull_results: list[PullResult]
    total_time: float
    errors: list[str]

# Type aliases
RepoPath = Path
GitCommand = list[str]

# Constants
DEFAULT_EXCLUSIONS = [
    "node_modules",
    ".venv",
    "venv",
    ".tox",
    "build",
    "dist",
    "__pycache__",
]

DEFAULT_TIMEOUT = 30
DEFAULT_CONCURRENCY = 4
```

---

### 1.7 Exceptions Module (`exceptions.py`)

**Purpose**: Define custom exception hierarchy

**Exception Classes**:
```python
class GittyUpperError(Exception):
    """Base exception for all gittyupper errors."""
    pass

class ConfigurationError(GittyUpperError):
    """Configuration file or validation errors."""
    pass

class InvalidPathError(GittyUpperError):
    """Invalid root path provided."""
    pass

class GitCommandError(GittyUpperError):
    """Git command execution error."""
    def __init__(self, message: str, repo_path: Path, returncode: int):
        self.repo_path = repo_path
        self.returncode = returncode
        super().__init__(message)

class GitTimeoutError(GitCommandError):
    """Git command timed out."""
    pass

class PermissionError(GittyUpperError):
    """Permission denied for path."""
    pass
```

---

## 2. Async Architecture

### 2.1 Concurrency Model

**Overview**:
- Use asyncio for I/O-bound operations
- Semaphore to limit concurrent git operations
- Task groups for managing async tasks

**Implementation**:
```python
async def process_repositories(
    repos: list[RepositoryInfo],
    options: GitOptions,
    concurrency: int
) -> list[PullResult]:
    """Process repositories with controlled concurrency."""
    semaphore = asyncio.Semaphore(concurrency)
    
    async def process_with_semaphore(repo: RepositoryInfo) -> PullResult:
        async with semaphore:
            return await pull_repository(repo, options)
    
    tasks = [process_with_semaphore(repo) for repo in repos]
    return await asyncio.gather(*tasks, return_exceptions=True)
```

### 2.2 Progress Reporting

**Challenge**: Update UI while async operations run

**Solution**: Use asyncio.Queue for progress updates

```python
async def scan_with_progress(
    root: Path,
    options: ScanOptions,
    progress_queue: asyncio.Queue
) -> list[RepositoryInfo]:
    """Scan with progress updates."""
    # Send progress updates to queue
    await progress_queue.put(("scanning", current_path))
    # Continue scanning...
    
async def display_progress(progress_queue: asyncio.Queue) -> None:
    """Display progress from queue."""
    while True:
        event_type, data = await progress_queue.get()
        if event_type == "done":
            break
        # Update display
```

---

## 3. Testing Strategy Details

### 3.1 Test Structure

```
tests/
├── unit/
│   ├── test_scanner.py
│   ├── test_git_operations.py
│   ├── test_config.py
│   ├── test_output.py
│   └── test_models.py
├── integration/
│   ├── test_cli.py
│   ├── test_full_scan.py
│   └── test_config_loading.py
├── e2e/
│   └── test_complete_workflow.py
├── fixtures/
│   ├── sample_repos/
│   └── config_files/
└── conftest.py  # Shared fixtures
```

### 3.2 Key Test Fixtures

```python
import pytest
from pathlib import Path
import tempfile

@pytest.fixture
def temp_repo_structure(tmp_path: Path) -> Path:
    """Create temporary repo structure for testing."""
    # Create multiple git repos
    for i in range(3):
        repo_path = tmp_path / f"repo{i}"
        repo_path.mkdir()
        git_dir = repo_path / ".git"
        git_dir.mkdir()
    return tmp_path

@pytest.fixture
def mock_git_command(mocker):
    """Mock git command execution."""
    return mocker.patch('asyncio.create_subprocess_exec')

@pytest.fixture
def sample_config(tmp_path: Path) -> Path:
    """Create sample config file."""
    config_path = tmp_path / ".gittyupper.yaml"
    config_path.write_text("""
    defaults:
      jobs: 2
    """)
    return config_path
```

### 3.3 Test Examples

**Scanner Tests**:
```python
@pytest.mark.asyncio
async def test_scan_finds_git_repos(temp_repo_structure):
    """Test that scanner finds all git repositories."""
    options = ScanOptions(max_depth=None, exclusions=[], inclusions=[])
    repos = await scan_directory(temp_repo_structure, options)
    assert len(repos) == 3

@pytest.mark.asyncio
async def test_scan_respects_depth_limit(temp_repo_structure):
    """Test depth limiting works."""
    options = ScanOptions(max_depth=1, exclusions=[], inclusions=[])
    repos = await scan_directory(temp_repo_structure, options)
    # Should only find top-level repos
```

**Git Operations Tests**:
```python
@pytest.mark.asyncio
async def test_pull_success(mock_git_command, tmp_path):
    """Test successful pull operation."""
    mock_git_command.return_value.communicate.return_value = (
        b"Already up to date.",
        b""
    )
    mock_git_command.return_value.returncode = 0
    
    repo = RepositoryInfo(path=tmp_path, ...)
    result = await pull_repository(repo, GitOptions())
    
    assert result.status == PullStatus.ALREADY_UPDATED
```

**CLI Tests**:
```python
def test_cli_help():
    """Test help message displays."""
    from click.testing import CliRunner
    runner = CliRunner()
    result = runner.invoke(cli.main, ['--help'])
    assert result.exit_code == 0
    assert 'gittyupper' in result.output

def test_cli_dry_run(temp_repo_structure):
    """Test dry-run mode."""
    runner = CliRunner()
    result = runner.invoke(
        cli.main,
        ['--dry-run', str(temp_repo_structure)]
    )
    assert result.exit_code == 0
    assert 'DRY RUN' in result.output
```

---

## 4. Error Handling Patterns

### 4.1 Error Handling Hierarchy

```python
async def pull_repository(repo: RepositoryInfo, options: GitOptions) -> PullResult:
    """Pull with comprehensive error handling."""
    try:
        # Attempt pull
        result = await _execute_git_pull(repo, options)
        return result
        
    except asyncio.TimeoutError:
        return PullResult(
            repo=repo,
            status=PullStatus.TIMEOUT,
            message=f"Timeout after {options.timeout}s",
            duration=options.timeout
        )
        
    except GitCommandError as e:
        # Parse error to determine specific issue
        if "Authentication failed" in str(e):
            status = PullStatus.AUTH_FAILED
        elif "CONFLICT" in str(e):
            status = PullStatus.CONFLICT
        else:
            status = PullStatus.ERROR
            
        return PullResult(
            repo=repo,
            status=status,
            message=str(e),
            duration=0.0
        )
        
    except Exception as e:
        # Unexpected errors
        return PullResult(
            repo=repo,
            status=PullStatus.ERROR,
            message=f"Unexpected error: {e}",
            duration=0.0
        )
```

### 4.2 Graceful Degradation

**Principle**: Never let one failure stop the entire operation

```python
async def process_all_repositories(
    repos: list[RepositoryInfo],
    options: GitOptions
) -> list[PullResult]:
    """Process all repos, continuing on failures."""
    results = []
    
    for repo in repos:
        try:
            result = await pull_repository(repo, options)
            results.append(result)
        except Exception as e:
            # Log error but continue
            error_result = PullResult(
                repo=repo,
                status=PullStatus.ERROR,
                message=f"Fatal error: {e}",
                duration=0.0
            )
            results.append(error_result)
    
    return results
```

---

## 5. Performance Optimization Techniques

### 5.1 Directory Scanning Optimization

**Problem**: Scanning large directory trees can be slow

**Solutions**:
1. **Early termination**: Skip known non-repo directories immediately
2. **Async I/O**: Use aiofiles for file operations
3. **Depth limiting**: Don't traverse too deep
4. **Symlink handling**: Detect and skip loops

```python
# Quick exclusion check before any I/O
QUICK_SKIP_DIRS = {
    "node_modules", ".venv", "venv", "__pycache__",
    "build", "dist", ".tox", "target"
}

async def should_scan_directory(path: Path) -> bool:
    """Quick check if directory should be scanned."""
    # Fast string check first
    if path.name in QUICK_SKIP_DIRS:
        return False
    
    # Then check exclusion patterns
    return True
```

### 5.2 Git Operation Optimization

**Problem**: Many git operations can be slow

**Solutions**:
1. **Parallel execution**: Use asyncio.gather with semaphore
2. **Fetch before pull**: Check if update needed
3. **Timeout**: Don't wait forever
4. **Connection reuse**: Git handles this internally

```python
async def smart_pull(repo: RepositoryInfo, options: GitOptions) -> PullResult:
    """Only pull if updates are available."""
    if options.dry_run:
        # Fetch to check for updates
        fetch_result = await fetch_dry_run(repo)
        if not fetch_result.has_updates:
            return PullResult(
                status=PullStatus.ALREADY_UPDATED,
                message="No updates available (dry-run)"
            )
    
    # Proceed with pull
    return await pull_repository(repo, options)
```

---

## 6. CLI User Experience Details

### 6.1 Progress Indicators

**Spinner during scan**:
```
⠋ Scanning directories... (42 repos found)
```

**Progress bar for updates**:
```
Updating repositories: [████████░░] 80% (8/10)
```

### 6.2 Interactive Prompts (Future)

```
Found 50 repositories. Continue? [Y/n]: 
Repository 'project-x' has uncommitted changes. Skip pull? [Y/n]:
```

### 6.3 Exit Codes

```python
class ExitCode(Enum):
    SUCCESS = 0           # All repos updated successfully
    PARTIAL_SUCCESS = 1   # Some repos updated, some failed
    NO_UPDATES = 2        # No repos needed updates
    CONFIG_ERROR = 3      # Configuration error
    INVALID_PATH = 4      # Invalid root path
    PERMISSION_ERROR = 5  # Permission denied
```

---

## 7. Logging Strategy

### 7.1 Log Levels

- **DEBUG**: Detailed diagnostic information
- **INFO**: General informational messages
- **WARNING**: Warning messages (skipped repos, etc.)
- **ERROR**: Error messages (failed pulls)
- **CRITICAL**: Critical errors (should never happen)

### 7.2 Log Output

**Console**: Formatted, colored output for user  
**File**: Detailed logs in `~/.gittyupper/logs/` (optional)

```python
import logging

def setup_logging(verbose: bool, log_file: Optional[Path]) -> None:
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    
    # Console handler (formatted)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(ColoredFormatter())
    
    # File handler (detailed)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(DetailedFormatter())
        
    # Configure root logger
    logging.basicConfig(
        level=level,
        handlers=[console_handler, file_handler] if log_file else [console_handler]
    )
```

---

## 8. Security Considerations Details

### 8.1 Command Injection Prevention

**Never use shell=True**:
```python
# ✓ SAFE
process = await asyncio.create_subprocess_exec(
    'git', '-C', str(repo_path), 'pull', '--all'
)

# ✗ UNSAFE - vulnerable to command injection
process = await asyncio.create_subprocess_shell(
    f'cd {repo_path} && git pull --all'
)
```

### 8.2 Path Traversal Prevention

```python
def validate_path(path: Path, root: Path) -> None:
    """Ensure path doesn't escape root."""
    resolved_path = path.resolve()
    resolved_root = root.resolve()
    
    if not str(resolved_path).startswith(str(resolved_root)):
        raise InvalidPathError(
            f"Path {path} escapes root directory {root}"
        )
```

### 8.3 Symlink Loop Detection

```python
def check_symlink_loop(path: Path, seen: set[Path]) -> bool:
    """Detect symlink loops."""
    if not path.is_symlink():
        return False
        
    resolved = path.resolve()
    if resolved in seen:
        return True
        
    seen.add(resolved)
    return False
```

---

## 9. Platform Compatibility

### 9.1 Path Handling

**Always use pathlib.Path**:
```python
from pathlib import Path

# Handles Windows/Unix differences automatically
repo_path = Path('/Users/dev/project')
git_dir = repo_path / '.git'  # Works on all platforms
```

### 9.2 Color Output

**Use colorama for Windows compatibility**:
```python
from colorama import init, Fore

# Initialize colorama (converts ANSI codes on Windows)
init(autoreset=True)

print(f"{Fore.GREEN}Success!{Fore.RESET}")
```

### 9.3 Git Command Compatibility

**Use git porcelain commands when possible**:
```python
# Porcelain commands have stable output
git_status = await run_git(['status', '--porcelain'])

# Plumbing commands are more stable across versions
current_branch = await run_git(['symbolic-ref', '--short', 'HEAD'])
```

---

## 10. Future Extension Points

### 10.1 Plugin System (Post-1.0)

**Hooks for custom behavior**:
```python
class GittyUpperPlugin:
    """Base class for plugins."""
    
    async def before_scan(self, root: Path) -> None:
        """Called before scanning starts."""
        pass
        
    async def on_repository_found(self, repo: RepositoryInfo) -> None:
        """Called when repository is found."""
        pass
        
    async def after_pull(self, result: PullResult) -> None:
        """Called after pull completes."""
        pass
```

### 10.2 API Mode (Post-1.0)

**Use as a library**:
```python
from gittyupper import GittyUpper

async def main():
    scanner = GittyUpper(root_path='/Users/dev/projects')
    results = await scanner.scan_and_update()
    
    for result in results:
        if result.status == PullStatus.ERROR:
            print(f"Failed: {result.repo.path}")
```

### 10.3 Integration Points

- GitHub/GitLab API for repository metadata
- Notification systems (macOS, Linux, Windows)
- CI/CD integration
- IDE plugins

---

## 11. Development Workflow

### 11.1 Development Commands

```bash
# Set up development environment
cd /Users/simo/Projects/gittyupper
source venv/bin/activate
uv pip install -e .

# Run tests
pytest tests/ -v --cov=gittyupper

# Lint and format
ruff format gittyupper/
ruff check --fix gittyupper/

# Type checking
mypy gittyupper/

# Run CLI in development
python -m gittyupper --help
```

### 11.2 Git Workflow

```bash
# Feature branch workflow
git checkout -b feature/scanner-implementation
# ... make changes ...
git add .
git commit -m "feat: implement async directory scanner"
git push origin feature/scanner-implementation
```

### 11.3 Release Process

```bash
# Update version in pyproject.toml
# Update CHANGELOG.md
# Tag release
git tag v0.1.0
git push origin v0.1.0

# Build package
python -m build

# Upload to PyPI (test first)
twine upload --repository testpypi dist/*
twine upload dist/*
```

---

## 12. Implementation Checklist

### Phase 1: Foundation
- [ ] Set up project structure
- [ ] Create pyproject.toml with dependencies
- [ ] Set up pytest configuration
- [ ] Create basic CLI with Click
- [ ] Implement synchronous directory scanner
- [ ] Implement basic git pull operation
- [ ] Add colorama for colored output
- [ ] Write initial unit tests
- [ ] Set up ruff configuration
- [ ] Create README with quick start

### Phase 2: Core Features
- [ ] Convert scanner to async
- [ ] Implement concurrent git operations with semaphore
- [ ] Create all CLI options
- [ ] Implement configuration system (YAML)
- [ ] Add comprehensive error handling
- [ ] Create all data models
- [ ] Implement output formatting (tree, flat, JSON)
- [ ] Add progress indicators
- [ ] Expand test coverage to 80%+
- [ ] Add type hints throughout

### Phase 3: Polish
- [ ] Write comprehensive documentation
- [ ] Create usage examples
- [ ] Optimize performance
- [ ] Cross-platform testing
- [ ] Add logging system
- [ ] Create troubleshooting guide
- [ ] Implement dry-run mode
- [ ] Add filter/exclude patterns
- [ ] Performance benchmarks
- [ ] Final code review

### Phase 4: Distribution
- [ ] Package for PyPI
- [ ] Create GitHub Actions CI/CD
- [ ] Write installation guide
- [ ] Create demo video/GIF
- [ ] Set up documentation site (optional)
- [ ] Publish to PyPI
- [ ] Write announcement post
- [ ] Create GitHub release

---

*This technical specification complements the project plan and provides implementation-level details for developers.*

