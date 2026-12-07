FROM postgres:18.7-alpine3.24 AS base

# as per https://hub.docker.com/_/postgres docs
ENV POSTGRES_USER=postgres \
    POSTGRES_PASSWORD=postgres \
    POSTGRES_DB=events_db

# Copy the database initialization scripts to the container
# The docker-entrypoint.sh script will automatically run any scripts in this directory 
#when the container is started for the first time
COPY ./db_init/* /docker-entrypoint-initdb.d/


# Just informational, will not be published to the outside world...
# until you explicitly publish it with `docker run -p`
EXPOSE 5432