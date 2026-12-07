# Docker volume backed by a host directory

This example uses only Docker CLI commands; no image build or Compose file is
needed. It creates a Docker volume named `volume-dir` whose data is stored in
the local `host-volume-dir` directory beside this README. Files added or changed
in that host directory are visible at `/container-volume-dir` in the Ubuntu
container, and changes made in the container appear in the host directory.

Run the following commands from this directory in PowerShell.

## Create the volume

Resolve the host directory to an absolute path, then create a local-driver
volume backed by that directory:

```powershell
$hostPath = (Resolve-Path .\host-volume-dir).Path
docker volume create `
  --driver local `
  --opt type=none `
  --opt o=bind `
  --opt "device=$hostPath" `
  example-volume
```

The local volume driver normally manages its own storage. The `type=none`
and `o=bind` options make the named volume use the specified host directory
instead. The directory must exist before creating the volume.

Create a file on the host (that you will later see in the container):

```powershell
Set-Content .\host-volume-dir\host_created.txt "Hello from the host"
```

## Start Ubuntu container and observe the volume files work in both directions

Start an interactive Ubuntu container with the volume mounted:

```powershell
docker run --rm -it `
  --mount "type=volume,source=example-volume,target=/container-volume-dir" `
  ubuntu bash
```

At the container prompt, read the example file from the host, create another
file in the mounted directory, and exit:

```bash
ls -la /container-volume-dir
cat /container-volume-dir/host_example.txt
cat /container-volume-dir/host_created.txt
echo "Hello from the container" > /container-volume-dir/container_created.txt
exit
```

Back in PowerShell, confirm the container's file is now on the host:

```powershell
Get-Content .\host-volume-dir\container_created.txt
```

The container uses `--rm`, so it is removed when you exit, but the Docker volume
and host files remain. Remove the Docker volume reference when finished:

```powershell
docker volume rm volume-dir
```

This does not delete the files in `host-volume-dir`.
