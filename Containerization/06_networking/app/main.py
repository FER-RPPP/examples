from html import escape
import os

import psycopg
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from psycopg.rows import dict_row

app = FastAPI(title="Events API")


@app.get("/events", response_class=HTMLResponse)
def list_events() -> HTMLResponse:
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as connection:
        rows = connection.execute(
            "SELECT id, name, event_date FROM event ORDER BY id"
        ).fetchall()

    event_rows = "\n".join(
        f"<tr><td>{row['id']}</td><td>{escape(row['name'])}</td>"
        f"<td>{row['event_date'].isoformat()}</td></tr>"
        for row in rows
    )
    if not event_rows:
        event_rows = '<tr><td colspan="3">No events found.</td></tr>'

    return HTMLResponse(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Events</title>
</head>
<body>
  <h1>Events</h1>
  <table>
    <thead><tr><th>ID</th><th>Name</th><th>Date</th></tr></thead>
    <tbody>{event_rows}</tbody>
  </table>
</body>
</html>"""
    )
