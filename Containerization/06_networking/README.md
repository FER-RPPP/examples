# Docker networking

## Run containers on a user-defined bridge

Run these commands from this directory. Build the app and database images:

```powershell
docker build --tag 06-networking-app --file Dockerfile.app .
docker build --tag 06-networking-db --file Dockerfile.events_db .
```

Create a bridge network:

```powershell
docker network create events-network
```

Start the database on that network:

```powershell
docker run --detach --name events-db --network events-network `
  --env POSTGRES_USER=postgres `
  --env POSTGRES_PASSWORD=postgres `
  --env POSTGRES_DB=events_db `
  06-networking-db
```

Wait until PostgreSQL accepts connections:

```powershell
docker exec events-db pg_isready --username=postgres --dbname=events_db
```

Start the app on the same network, using the database container name as its
hostname:

```powershell
docker run --detach --name events-app --network events-network `
  --publish 8000:8000 `
  --env "DATABASE_URL=postgresql://postgres:postgres@events-db:5432/events_db" `
  06-networking-app
```

The app and database can resolve each other by container name because they are
on the same user-defined network. Only the app's port is published to the host;
open [`http://localhost:8000/events`](http://localhost:8000/events) to view the
events.

Remove the containers and network when finished:

```powershell
docker rm --force events-app events-db
docker network rm events-network
```

## Compare Compose network access

Compose also starts the app and database on the custom `events-network`. The
`network-check` service is on that network; `isolated-check` is left on
Compose's default network. Start the services:

```powershell
docker compose up --build --detach
```

Both Alpine check services run `ping -c 3 db` as their entrypoint. Inspect the
results:

```powershell
docker compose logs network-check isolated-check
docker compose ps --all
```

`network-check` should resolve `app` and receive ping replies. `isolated-check`
cannot resolve `app` because it is not on `events-network`, so its ping should
fail. Ping demonstrates network reachability and name resolution, but does not
check whether PostgreSQL accepts database connections.

Stop and remove the Compose containers and networks:

```powershell
docker compose down
```
