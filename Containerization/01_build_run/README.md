## Build images
Target stage-one:
```
docker build --target stage-one --tag stage-one-01-alpine --file .\Dockerfile.01_build_run .
```

Target stage-two:
```
docker build --target stage-two --tag stage-two-01-alpine --file .\Dockerfile.01_build_run .
```

Target stage-fastfetch:
```
docker build --target stage-fastfetch --tag stage-fastfetch-01-alpine --file .\Dockerfile.01_build_run .
```

Target stage-debug-example:
```
docker build --target stage-debug-example --tag stage-debug-example-01-alpine --file .\Dockerfile.01_build_run .
```
## Create and run containers
```
docker run --name stage-one-01-alpine stage-one-01-alpine
```
```
docker run --name stage-two-01-alpine stage-two-01-alpine
```
```
docker run --name stage-fasetfetch-01-alpine stage-fastfetch-01-alpine
```

## More details with BUILDKIT turned off
This is an example to best see the layers and their hashes.

Turn off BUILDKIT before build:
```
$env:DOCKER_BUILDKIT = 0
```
Then run build command:
```
docker build ...
```
and after the build turn BUILDKIT back on:
```
$env:DOCKER_BUILDKIT = 1
```
