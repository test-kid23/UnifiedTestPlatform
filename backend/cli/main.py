import typer

from cli.generate import app as generate_app
from cli.run import app as run_app

app = typer.Typer(
    name="pscli",
    help="Unified Test Platform CLI",
    no_args_is_help=True,
)

app.add_typer(run_app, name="run", help="Run test cases/plans")
app.add_typer(generate_app, name="generate", help="Generate test cases from specs")


@app.callback()
def callback() -> None:
    """Unified Test Platform CLI - pscli"""


if __name__ == "__main__":
    app()
