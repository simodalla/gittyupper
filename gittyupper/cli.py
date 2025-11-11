"""
CLI interface for gittyupper.

This module provides the command-line interface using Click.
"""

import asyncio
import sys
import time
from pathlib import Path

import click
from colorama import Fore, Style, init

from gittyupper import __version__, git_operations, output, scanner
from gittyupper.exceptions import GittyUpperError, InvalidPathError
from gittyupper.models import GitOptions, OutputOptions, ScanOptions

# Initialize colorama for cross-platform color support
init(autoreset=True)


def print_banner() -> None:
    """Print the Gitty Up banner."""
    print(f"{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  Gitty Up! 🚀  v{__version__}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'=' * 60}{Style.RESET_ALL}\n")


def print_repo_result(repo_info, status_color: str, status_icon: str, message: str) -> None:
    """Print a single repository result."""
    print(f"{status_icon} {Fore.WHITE}{repo_info.path}{Style.RESET_ALL}")
    print(f"  └─ {status_color}{message}{Style.RESET_ALL}")


async def scan_and_pull(
    root_path: Path,
    scan_opts: ScanOptions,
    git_opts: GitOptions,
    output_opts: OutputOptions,
    concurrency: int,
    json_mode: bool = False,
) -> tuple[list, list]:
    """
    Scan for repositories and pull them.

    Returns:
        Tuple of (repositories, pull_results)
    """
    # Scan for repositories (skip output in JSON mode)
    if not output_opts.quiet and not json_mode:
        print(f"{Fore.BLUE}🔍 Scanning for git repositories...{Style.RESET_ALL}\n")

    repositories = scanner.scan_directory(root_path, scan_opts)

    if not repositories:
        if not output_opts.quiet and not json_mode:
            print(f"{Fore.YELLOW}No git repositories found.{Style.RESET_ALL}")
        return [], []

    if not output_opts.quiet and not json_mode:
        print(f"{Fore.GREEN}✓ Found {len(repositories)} repositories{Style.RESET_ALL}\n")

    # Pull all repositories concurrently
    if not output_opts.quiet and not json_mode:
        print(f"{Fore.BLUE}📥 Pulling repositories...{Style.RESET_ALL}\n")

    results = await git_operations.pull_repositories_concurrent(repositories, git_opts, concurrency)

    return repositories, results


def print_summary(repositories, results, total_time: float, output_opts: OutputOptions) -> None:
    """Print summary statistics."""
    if output_opts.quiet:
        return

    print(f"\n{Fore.CYAN}{'─' * 60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}Summary:{Style.RESET_ALL}")

    success_count = sum(1 for r in results if r.is_success)
    error_count = sum(1 for r in results if r.is_error)
    skipped_count = sum(1 for r in results if r.is_skipped)

    print(f"  Repositories found: {len(repositories)}")
    print(f"  {Fore.GREEN}Successfully updated: {success_count}{Style.RESET_ALL}")
    if skipped_count > 0:
        print(f"  {Fore.YELLOW}Skipped: {skipped_count}{Style.RESET_ALL}")
    if error_count > 0:
        print(f"  {Fore.RED}Failed: {error_count}{Style.RESET_ALL}")

    print(f"\nTotal time: {total_time:.2f} seconds")
    print(f"{Fore.CYAN}{'─' * 60}{Style.RESET_ALL}")


@click.command()
@click.argument(
    "path",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=".",
)
@click.option(
    "-d",
    "--depth",
    type=int,
    default=None,
    help="Maximum directory depth to traverse",
)
@click.option(
    "-n",
    "--dry-run",
    is_flag=True,
    default=False,
    help="Preview operations without executing pulls",
)
@click.option("-v", "--verbose", is_flag=True, default=False, help="Verbose output")
@click.option("-q", "--quiet", is_flag=True, default=False, help="Minimal output (errors only)")
@click.option(
    "-j",
    "--jobs",
    type=int,
    default=4,
    help="Number of concurrent operations (default: 4)",
)
@click.option(
    "-f",
    "--filter",
    "filter_pattern",
    type=str,
    default=None,
    help="Only process repos matching pattern",
)
@click.option(
    "-e",
    "--exclude",
    multiple=True,
    help="Exclude repos matching pattern (can be used multiple times)",
)
@click.option("--no-color", is_flag=True, default=False, help="Disable colored output")
@click.option(
    "--json", "json_output", is_flag=True, default=False, help="Output results in JSON format"
)
@click.option(
    "--timeout",
    type=int,
    default=30,
    help="Git operation timeout in seconds (default: 30)",
)
@click.version_option(version=__version__, prog_name="gittyupper")
def main(
    path: Path,
    depth: int | None,
    dry_run: bool,
    verbose: bool,
    quiet: bool,
    jobs: int,
    filter_pattern: str | None,
    exclude: tuple[str, ...],
    no_color: bool,
    json_output: bool,
    timeout: int,
) -> None:
    """
    Gitty Up - Recursively update all git repositories.

    Scans PATH (default: current directory) for git repositories and runs
    'git pull --all' on each one.

    Examples:

      \b
      # Update all repos in current directory
      $ gittyupper

      \b
      # Update repos in specific directory
      $ gittyupper ~/Projects

      \b
      # Dry run to preview what would be updated
      $ gittyupper --dry-run

      \b
      # Limit depth and concurrency
      $ gittyupper --depth 3 --jobs 2
    """
    # Disable colors if requested or in JSON mode
    if no_color or json_output:
        init(strip=True, convert=False)

    start_time = time.time()

    try:
        # Print banner (skip in JSON mode)
        if not quiet and not json_output:
            print_banner()
            print(f"Scanning: {Fore.CYAN}{path.absolute()}{Style.RESET_ALL}\n")

            if dry_run:
                print(f"{Fore.YELLOW}🔍 DRY RUN MODE - No changes will be made{Style.RESET_ALL}\n")

        # Build configuration
        exclusions = list(exclude) if exclude else []
        inclusions = [filter_pattern] if filter_pattern else []

        scan_opts = ScanOptions(
            max_depth=depth,
            exclusions=exclusions,
            inclusions=inclusions,
            follow_symlinks=False,
        )

        git_opts = GitOptions(timeout=timeout, dry_run=dry_run)

        output_opts = OutputOptions(color=not no_color, verbose=verbose, quiet=quiet)

        # Run async scan and pull
        repositories, results = asyncio.run(
            scan_and_pull(path, scan_opts, git_opts, output_opts, jobs, json_output)
        )

        # Display results
        total_time = time.time() - start_time

        if json_output:
            # Output JSON format
            json_str = output.format_json_output(repositories, results, path, total_time)
            print(json_str)
        else:
            # Display normal colored output
            if not quiet and results:
                for result in results:
                    if result.is_success:
                        icon = f"{Fore.GREEN}✓{Style.RESET_ALL}"
                        color = Fore.GREEN
                        if result.files_changed:
                            msg = f"{result.message} ({result.files_changed} files changed)"
                        else:
                            msg = result.message
                    elif result.is_error:
                        icon = f"{Fore.RED}✗{Style.RESET_ALL}"
                        color = Fore.RED
                        msg = result.message
                    elif result.is_skipped:
                        icon = f"{Fore.YELLOW}⚠{Style.RESET_ALL}"
                        color = Fore.YELLOW
                        msg = result.message
                    else:
                        icon = "•"
                        color = Fore.WHITE
                        msg = result.message

                    print_repo_result(result.repo, color, icon, msg)

                    if verbose and result.error_detail:
                        print(
                            f"     {Fore.RED}Error detail: {result.error_detail}{Style.RESET_ALL}"
                        )

            # Print summary
            print_summary(repositories, results, total_time, output_opts)

        # Exit with appropriate code
        if results:
            error_count = sum(1 for r in results if r.is_error)
            if error_count > 0:
                if error_count == len(results):
                    sys.exit(2)  # All failed
                else:
                    sys.exit(1)  # Partial success

        sys.exit(0)  # Success

    except InvalidPathError as e:
        click.echo(f"{Fore.RED}Error: {e}{Style.RESET_ALL}", err=True)
        sys.exit(4)

    except GittyUpperError as e:
        click.echo(f"{Fore.RED}Error: {e}{Style.RESET_ALL}", err=True)
        sys.exit(3)

    except KeyboardInterrupt:
        click.echo(f"\n{Fore.YELLOW}Interrupted by user{Style.RESET_ALL}", err=True)
        sys.exit(130)

    except Exception as e:
        click.echo(f"{Fore.RED}Unexpected error: {e}{Style.RESET_ALL}", err=True)
        if verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
