## Build stages
Image with build args stored in a txt file - bad practice, but just an example:
```
docker build --target file-stored-build-args --tag 02-arg-env --file .\Dockerfile.02_arg_env .
```

Image without stored build args - falsely saved to somewhere nonce:
```
docker build --target unstored-build-args --tag 02-arg-env --file .\Dockerfile.02_arg_env .
```

Image with build args stored to ENV - ok practice
```
docker build --target env-stored-build-args --tag 02-arg-env --file .\Dockerfile.02_arg_env .
```

## Pass build args as parameters
Pass build args to override the Dockerfile defaults:
```
docker build --target env-stored-build-args --tag 02-arg-env-custom --build-arg APP_VERSION=2.4.0 --build-arg BUILD_MODE=staging --file .\Dockerfile.02_arg_env .
```

```
docker build --target env-file --tag 02-arg-env --file .\Dockerfile.02_arg_env .
```

## Create and run containers
```
docker run --name 02-arg-env 02-arg-env
```

Set an environment variable when starting the container:
```
docker run --name 02-arg-env --env BUILD_MODE=development --env APP_VERSION=alpha-0.1 02-arg-env
```

Set an environment variables with file when starting the container:
```
docker run --name 02-arg-env --env-file .env 02-arg-env
```