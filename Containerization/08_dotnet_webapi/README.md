# .NET Web API with PostgreSQL

This example reuses the PostgreSQL database schema and seed scripts from
`04_postgres`. The `events_web_api` solution
contains the scaffolded EF Core model, the Web API, and controller tests.

The docker compose specifies a database and Web API service. Both services are set in a specified bridge network. 
Only the port on the Web API is published. The Web API creates log entries in a file. 
The log files are exposed to the host machine through a volume.

The Web API docker file is an example of a sequential stage file, similar to example `01_build_run`.

Since the `events_web_api` directory is effectively representative of a development environment, the `.dockerignore` file is specified to ignore specific build-related and miscellaneous files not required for deployment.

> The `appsettings.json` file is present with a connection string inside it to simplify running the example. The connection string only refers to a containerized database within this example and is not a security issue in this case. Connection strings in general should not be published to code repositories.

## Run with Docker Compose

From this directory, build and start the API and database:

```powershell
docker compose up --build --detach
```

The API is available at `http://localhost:8080/api/events` and
`http://localhost:8080/api/events/1`. PostgreSQL is not published to the host;
the API and database communicate over a bridge network. The API image build
runs the test stage before publishing the production image.

Request logs are written to rolling files in `./logs` on the host. Stop
the services with:

```powershell
docker compose down
```

## Run tests locally

```powershell
dotnet test .\events_web_api\Events.sln
```

Controller tests use EF Core's in-memory provider, so they do not need a
running PostgreSQL server. The API's default connection string targets
PostgreSQL on `localhost:5432`; Compose overrides it to use the database
service.


## Note
This Web API does not contain all the functionalities and techniques required for the assignment in this course.