# FastAPI and PostgreSQL with Docker Compose

Start the API and database:

```powershell
docker compose up --build
```

The database image includes the sample event initializer from `04_postgres`. The
API waits for PostgreSQL to become healthy and serves an HTML table of all events at
[`http://localhost:8000/events`](http://localhost:8000/events).

Compose connects the services using its default network. No volumes are used, so
database data is lost when its container is removed.

Stop and remove the containers:

```powershell
docker compose down
```
