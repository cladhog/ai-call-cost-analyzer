"""
CLI interface for AI Call Cost Analyzer
"""

import json
import sys
from pathlib import Path
from typing import Optional

import click

from .analyzer import (
    StaticAnalyzer,
    AnalysisResult,
    DEFAULT_PRICING,
    AIProvider,
    IssueType,
)


def print_header(text: str):
    """Print a section header"""
    from rich.console import Console
    from rich.style import Style

    console = Console()
    console.print(f"\n{text}", style=Style(color="cyan", bold=True))
    console.print("─" * 60, style="dim")


def print_summary(result: AnalysisResult):
    """Print analysis summary"""
    from rich.console import Console
    from rich.table import Table

    console = Console()

    print_header("📊 Summary")

    table = Table(show_header=False, box=None)
    table.add_row("[dim]Files analyzed:[/dim]", str(result.files_analyzed))
    table.add_row("[dim]API calls found:[/dim]", str(len(result.api_calls)))
    table.add_row("[dim]Issues found:[/dim]", str(len(result.issues)))
    table.add_row("[dim]Estimated tokens:[/dim]", f"{result.total_estimated_tokens:,}")
    table.add_row("[dim]Estimated monthly cost:[/dim]", f"[green]${result.total_estimated_cost:.2f}[/green]")
    table.add_row("[dim]Potential savings:[/dim]", f"[yellow]${result.potential_savings:.2f}[/yellow]")

    console.print(table)


def print_issues(result: AnalysisResult):
    """Print optimization issues"""
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text

    console = Console()

    print_header("🚨 Issues Found")

    # Group by issue type
    issues_by_type = {}
    for issue in result.issues:
        if issue.issue_type not in issues_by_type:
            issues_by_type[issue.issue_type] = []
        issues_by_type[issue.issue_type].append(issue)

    if not issues_by_type:
        console.print("[green]✓ No issues found![/green]")
        return

    for issue_type, issues in issues_by_type.items():
        icon = "⚠️"
        if issue_type == IssueType.REDUNDANT_CALLS:
            title = "Redundant Calls"
        elif issue_type == IssueType.INEFFICIENT_MODEL:
            title = "Inefficient Model Usage"
        elif issue_type == IssueType.MISSING_CACHE:
            title = "Missing Caching"
        elif issue_type == IssueType.TOKEN_WASTE:
            title = "Token Waste"
        else:
            title = issue_type.value

        total_savings = sum(i.potential_savings for i in issues)
        console.print(f"{icon} {len(issues)} {title} (potential savings: [yellow]${total_savings:.2f}[/yellow])")

        # Show top 3 issues of each type
        for issue in issues[:3]:
            text = Text()
            text.append(f"  • {Path(issue.file_path).name}:{issue.line_number}\n", style="dim")
            text.append(f"    {issue.description}\n")
            text.append(f"    💡 {issue.suggestion}", style="yellow")

            if issue.code_snippet:
                panel = Panel(text, title="[dim]Optimization[/dim]", border_style="yellow")
            else:
                panel = Panel(text, border_style="yellow")
            console.print(panel)

        if len(issues) > 3:
            console.print(f"  [dim]... and {len(issues) - 3} more[/dim]\n")


def print_api_calls(result: AnalysisResult, limit: int = 10):
    """Print detected API calls"""
    from rich.console import Console
    from rich.table import Table

    console = Console()

    print_header("🔍 Top API Calls")

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("File", style="dim")
    table.add_column("Line")
    table.add_column("Provider")
    table.add_column("Model")
    table.add_column("Tokens")
    table.add_column("Cost")

    # Sort by cost and show top N
    sorted_calls = sorted(result.api_calls, key=lambda x: x.estimated_tokens, reverse=True)[:limit]

    for call in sorted_calls:
        file_name = Path(call.file_path).name
        cost = calculate_call_cost(call)
        table.add_row(
            file_name,
            str(call.line_number),
            call.provider.value,
            call.model,
            f"{call.estimated_tokens:,}",
            f"${cost:.4f}",
        )

    console.print(table)
    if len(result.api_calls) > limit:
        console.print(f"[dim]... and {len(result.api_calls) - limit} more[/dim]")


def calculate_call_cost(call) -> float:
    """Calculate cost for a single call (simplified)"""
    # Default pricing if not in analyzer
    if call.provider == AIProvider.OPENAI:
        if "gpt-4" in call.model.lower():
            return (call.estimated_tokens / 1000) * 0.03
        else:
            return (call.estimated_tokens / 1000) * 0.0015
    elif call.provider == AIProvider.ANTHROPIC:
        if "opus" in call.model.lower():
            return (call.estimated_tokens / 1000) * 0.015
        else:
            return (call.estimated_tokens / 1000) * 0.003
    return 0.0


def print_json_output(result: AnalysisResult):
    """Print results as JSON"""
    output = {
        "files_analyzed": result.files_analyzed,
        "api_calls": [
            {
                "file_path": call.file_path,
                "line_number": call.line_number,
                "provider": call.provider.value,
                "model": call.model,
                "method": call.method,
                "prompt_tokens": call.prompt_tokens,
                "estimated_tokens": call.estimated_tokens,
                "cost": calculate_call_cost(call),
            }
            for call in result.api_calls
        ],
        "issues": [
            {
                "type": issue.issue_type.value,
                "file_path": issue.file_path,
                "line_number": issue.line_number,
                "description": issue.description,
                "potential_savings": issue.potential_savings,
                "suggestion": issue.suggestion,
            }
            for issue in result.issues
        ],
        "summary": {
            "total_estimated_tokens": result.total_estimated_tokens,
            "total_estimated_cost": result.total_estimated_cost,
            "potential_savings": result.potential_savings,
            "total_issues": len(result.issues),
        },
    }

    print(json.dumps(output, indent=2))


def load_config(config_path: Optional[str]) -> Optional[dict]:
    """Load configuration from JSON file"""
    if config_path is None:
        config_path = ".ai-cost-analyzer.json"

    path = Path(config_path)
    if not path.exists():
        return None

    with open(path, "r") as f:
        return json.load(f)


@click.group()
def cli():
    """AI Call Cost Analyzer - Optimize your AI API usage costs"""
    pass


@cli.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option(
    "--include",
    "-i",
    multiple=True,
    default=["*.py", "*.js", "*.ts", "*.jsx", "*.tsx"],
    help="File patterns to include",
)
@click.option(
    "--exclude",
    "-e",
    multiple=True,
    default=["node_modules/*", ".venv/*", "venv/*", "build/*", "dist/*"],
    help="Patterns to exclude",
)
@click.option(
    "--json",
    "json_output",
    is_flag=True,
    help="Output results as JSON",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="Path to config file",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Verbose output",
)
@click.option(
    "--limit",
    "-l",
    type=int,
    default=10,
    help="Limit number of API calls shown",
)
def scan(directory, include, exclude, json_output, config, verbose, limit):
    """
    Scan a directory for AI API calls and estimate costs

    Example: ai-cost-analyzer scan ./my-project
    """
    # Load config
    config_data = load_config(config)
    pricing = DEFAULT_PRICING

    if config_data and "pricing" in config_data:
        # Convert config pricing to our format
        pricing = {}
        for provider_name, models in config_data["pricing"].items():
            try:
                provider = AIProvider(provider_name)
                pricing[provider] = {}
                for model_name, prices in models.items():
                    pricing[provider][model_name] = pricing[provider].get(
                        model_name,
                        type("Pricing", (), {"input_price": prices["input"], "output_price": prices["output"]}),
                    )
            except ValueError:
                if verbose:
                    click.echo(f"[dim]Unknown provider: {provider_name}[/dim]")

    # Create analyzer
    analyzer = StaticAnalyzer(pricing=pricing)

    # Run analysis
    click.echo(f"[cyan]🔍 Scanning {directory}...[/cyan]")

    if verbose:
        click.echo(f"[dim]Include patterns: {', '.join(include)}[/dim]")
        click.echo(f"[dim]Exclude patterns: {', '.join(exclude)}[/dim]")

    result = analyzer.analyze_directory(
        directory=directory,
        file_patterns=list(include),
        exclude_patterns=list(exclude),
    )

    # Output results
    if json_output:
        print_json_output(result)
    else:
        print_summary(result)

        if result.issues:
            print_issues(result)

        if verbose or result.api_calls:
            print_api_calls(result, limit=limit)

        click.echo()


@cli.command()
@click.argument("directory", type=click.Path(exists=True))
def init(directory):
    """
    Initialize a config file in the project directory

    Example: ai-cost-analyzer init ./my-project
    """
    config_path = Path(directory) / ".ai-cost-analyzer.json"

    if config_path.exists():
        click.echo(f"[yellow]Config file already exists at {config_path}[/yellow]")
        return

    config = {
        "pricing": {
            "openai": {
                "gpt-4": {"input": 0.03, "output": 0.06},
                "gpt-4-turbo": {"input": 0.01, "output": 0.03},
                "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
            },
            "anthropic": {
                "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
                "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.015},
            },
        },
        "exclude_patterns": [
            "node_modules/*",
            ".venv/*",
            "venv/*",
            "build/*",
            "dist/*",
            "*.test.js",
            "*.spec.js",
        ],
    }

    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

    click.echo(f"[green]✓ Created config file at {config_path}[/green]")
    click.echo("[dim]Edit this file to customize pricing and patterns[/dim]")


@cli.command()
def version():
    """Show version information"""
    from . import __version__
    click.echo(f"AI Call Cost Analyzer v{__version__}")


def main():
    """Entry point for CLI"""
    cli()
