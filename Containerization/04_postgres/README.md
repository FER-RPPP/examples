## Build image
```
docker build --tag 04-postgres --file Dockerfile.04_postgres .
```
## Creat and run container
Notice the publish flag and the mapping of `host:container`
```
docker run --detach --name 04-postgres --publish 5000:5432 04-postgres
```
