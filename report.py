"""
Terminal report formatter using the `rich` library.
Prints a structured, color-coded review to stdout.
"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box
from models import ReviewResult, AgentOutput, CriticOutput

console = Console()

SEVERITY_COLORS = {
    "CRITICAL": "bold red",
    "HIGH": "red",
    "MEDIUM": "yellow",
    "LOW": "cyan",
    "INFO": "dim",
}

SCORE_COLORS = {5: "green", 4: "green", 3: "yellow", 2: "red", 1: "bold red"}


def _severity_badge(severity: str) -> Text:
    color = SEVERITY_COLORS.get(severity, "white")
    return Text(f" {severity} ", style=f"bold {color} on default")


def _print_agent_section(title: str, emoji: str, output: AgentOutput) -> None:
    console.print()
    console.rule(f"[bold white]{emoji}  {title}[/bold white]")

    if not output.findings:
        console.print(f"  [green]✔ No findings.[/green]")
        console.print(f"  Summary: [dim]{output.summary}[/dim]")
        return

    table = Table(
        box=box.SIMPLE_HEAD,
        show_header=True,
        header_style="bold white",
        expand=True,
        padding=(0, 1),
    )
    table.add_column("Severity", width=10, no_wrap=True)
    table.add_column("Location", width=24, no_wrap=True)
    table.add_column("Issue", ratio=2)
    table.add_column("Suggestion", ratio=3)

    for f in output.findings:
        color = SEVERITY_COLORS.get(f.severity, "white")
        extra = f.extra.get("vulnerability_type") or f.extra.get("category") or ""
        loc = f.location if len(f.location) <= 24 else f.location[:21] + "..."
        table.add_row(
            Text(f.severity, style=f"bold {color}"),
            Text(loc, style="dim"),
            f.description,
            f"[green]{f.suggestion}[/green]",
        )

    console.print(table)
    console.print(f"  [dim]Summary:[/dim] {output.summary}")


def _print_critic_section(output: CriticOutput) -> None:
    console.print()
    console.rule("[bold white]⚖️  Critic / Checker Agent[/bold white]")

    dim_table = Table(box=box.SIMPLE, show_header=True, header_style="bold white")
    dim_table.add_column("Dimension", width=16)
    dim_table.add_column("Score", width=8, justify="center")
    dim_table.add_column("Justification")

    for d in output.dimensions:
        color = SCORE_COLORS.get(d.score, "white")
        dim_table.add_row(
            Text(d.name, style="bold"),
            Text(f"{d.score}/5", style=f"bold {color}"),
            d.justification,
        )

    console.print(dim_table)

    if output.weak_claims:
        console.print("\n  [bold yellow]Weak / unsupported claims:[/bold yellow]")
        for claim in output.weak_claims:
            console.print(f"    [yellow]• {claim}[/yellow]")
    else:
        console.print("\n  [green]No weak claims detected.[/green]")

    console.print(f"\n  [bold]Verdict:[/bold] {output.verdict}")
    console.print(
        f"\n  [bold cyan]Final Recommendation:[/bold cyan] {output.final_recommendation}"
    )


def print_report(result: ReviewResult) -> None:
    """Print the full structured review report to the terminal."""
    console.print()
    console.print(
        Panel(
            f"[bold white]Code Review Report[/bold white]\n"
            f"[dim]Source: {result.code_source}[/dim]",
            border_style="bright_blue",
            expand=False,
        )
    )

    # ── User input summary ────────────────────────────────────────────────────
    console.print()
    console.rule("[bold white]📄  User Input[/bold white]")
    preview = result.code[:400].strip()
    if len(result.code) > 400:
        preview += "\n  [dim]... (truncated)[/dim]"
    console.print(Panel(preview, title="Code snippet", border_style="dim", expand=False))

    # ── Agent outputs ─────────────────────────────────────────────────────────
    _print_agent_section("Bug Detection Agent", "🔍", result.bug_output)
    _print_agent_section("Security Analysis Agent", "🔒", result.security_output)
    _print_agent_section("Style & Quality Agent", "✏️", result.style_output)
    _print_critic_section(result.critic_output)

    # ── Final summary ─────────────────────────────────────────────────────────
    console.print()
    console.rule("[bold white]📊  Final Structured Answer[/bold white]")

    summary_table = Table(box=box.SIMPLE, show_header=False, expand=False)
    summary_table.add_column("Key", style="bold", width=22)
    summary_table.add_column("Value")

    summary_table.add_row("Total findings", str(result.total_findings))
    summary_table.add_row(
        "  • Bug findings", str(len(result.bug_output.findings))
    )
    summary_table.add_row(
        "  • Security findings", str(len(result.security_output.findings))
    )
    summary_table.add_row(
        "  • Style findings", str(len(result.style_output.findings))
    )

    for d in result.critic_output.dimensions:
        color = SCORE_COLORS.get(d.score, "white")
        summary_table.add_row(
            f"Critic: {d.name}",
            Text(f"{d.score} / 5", style=f"bold {color}"),
        )

    overall = result.critic_output.overall_score
    overall_color = SCORE_COLORS.get(round(overall), "white")
    summary_table.add_row(
        "Overall score",
        Text(f"{overall} / 5", style=f"bold {overall_color}"),
    )

    console.print(summary_table)
    console.print()
