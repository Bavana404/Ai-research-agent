"""CLI interface for the AI Research Agent.

Run from the project root::

    python cli.py

The CLI provides a lightweight, dependency-free way to invoke the full
research pipeline.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Ensure the project root is on sys.path so ``src`` is importable
_PROJECT_ROOT = Path(__file__).resolve().parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from src.agent import run_research
from src.config import settings

console = Console()

_BANNER = """
[bold cyan]
    ╔═══════════════════════════════════════════╗
    ║        AI Research Agent — CLI            ║
    ╚═══════════════════════════════════════════╝
[/bold cyan]
"""


def _print_report_table(result) -> None:
    """Pretty-print a summary table of the research run."""
    table = Table(title="Research Summary", show_header=True, header_style="bold magenta")
    table.add_column("Metric", style="dim", width=28)
    table.add_column("Value", style="bold")

    table.add_row("Question", result.question)
    table.add_row("Plan items", str(len(result.plan.plan_items) if result.plan else 0))
    table.add_row("Search results", str(result.search_results_count))
    table.add_row("Pages scraped", str(result.pages_scraped))
    table.add_row("Successful scrapes", str(result.successful_scrapes))
    table.add_row("Sources summarised", str(len(result.summaries)))
    table.add_row("Report sections", str(len(result.report.model_dump()) if result.report else 0))
    table.add_row("Elapsed", f"{result.elapsed_seconds:.1f}s")
    if result.report_path:
        table.add_row("Saved to", str(result.report_path))

    console.print(table)


def main() -> None:
    """Entry point for the CLI."""
    console.print(_BANNER)

    # Gather configuration
    console.print("[bold]Configuration:[/bold]")
    console.print(f"  Model:        {settings.MODEL_NAME}")
    console.print(f"  Temperature:  {settings.TEMPERATURE}")
    console.print(f"  Max articles: {settings.MAX_ARTICLES}")
    console.print(f"  Top results:  {settings.TOP_RESULTS}")
    console.print()

    # API key sanity check
    if not settings.OPENAI_API_KEY:
        console.print(
            "[bold red]ERROR:[/bold red] OPENAI_API_KEY is not set. "
            "Create a .env file or export the variable."
        )
        sys.exit(1)
    if not settings.TAVILY_API_KEY:
        console.print(
            "[bold yellow]WARNING:[/bold yellow] TAVILY_API_KEY is not set. "
            "Web search will not work."
        )

    # Get research question
    question = console.input("[bold green]Research topic:[/bold green] ").strip()
    if not question:
        console.print("[red]No question provided. Exiting.[/red]")
        sys.exit(0)

    console.print()

    # Progress callback
    def progress(step: str, current: int, total: int) -> None:
        console.print(f"  [dim]({current}/{total})[/dim] {step}")

    with console.status("[bold cyan]Researching...[/bold cyan]", spinner="dots"):
        result = run_research(question, on_progress=progress)

    console.print()
    _print_report_table(result)

    # Print the report
    if result.report:
        console.print()
        console.print(Panel(
            Markdown(result.report.to_markdown()),
            title="[bold]Research Report[/bold]",
            border_style="bright_blue",
            padding=(1, 2),
        ))
    else:
        console.print("[red]No report was generated.[/red]")


if __name__ == "__main__":
    main()
