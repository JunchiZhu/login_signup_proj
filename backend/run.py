from __future__ import annotations

from flask.cli import with_appcontext
import click

from app import create_app
from app.extensions import db

app = create_app()


@app.cli.command("init-db")
@with_appcontext
def init_db_command():
    """Create tables using SQLAlchemy metadata (dev helper)."""
    db.create_all()
    click.echo("database tables created")


if __name__ == "__main__":
    # Development only. For production, use WSGI server (e.g. gunicorn).
    app.run(host="0.0.0.0", port=5001)

