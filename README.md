# InfiniBand Hands-on: Fabric Management with ibsim

A self-contained devcontainer for practicing InfiniBand fabric
management commands against a simulated network, without needing real
IB hardware. The fabric is emulated with
[`ibsim`](https://github.com/linux-rdma/ibsim); students then run the
usual subnet manager and diagnostic tools against the simulated
fabric.

## What's installed

- `ibsim-utils` / `libumad2sim0` — the fabric simulator and the
  `umad2sim` wrapper that intercepts InfiniBand userspace calls and
  redirects them into the simulation.
- `opensm` — the subnet manager.
- `infiniband-diags` — `ibstat`, `ibportstate`, `smpquery`,
  `ibnetdiscover`, `ibqueryerrors`, `perfquery`, `saquery`, and more.
- `ibutils` — extra topology tools (`ibdiagnet` and friends are
  installed, but see the limitations note in the tutorial: their
  discovery mechanism doesn't work reliably against `ibsim`).
- `python3-graphviz` — used in the bonus exercise to turn a captured
  topology into a graph you can explore visually in Gephi Lite.

## Getting started

### 1. Prerequisites (one-time setup)

- **Docker Desktop** (or another Docker engine) installed and
  **running** — open the Docker Desktop app and wait for it to say
  "running" before continuing. This is the single most common reason
  "Reopen in Container" fails: VS Code can't build/start anything if
  the Docker daemon isn't up.
- **VS Code** with the **Dev Containers** extension
  (`ms-vscode-remote.remote-containers`) installed — search for "Dev
  Containers" in the Extensions panel (`Cmd/Ctrl+Shift+X`) if you
  don't have it yet.

### 2. Open the devcontainer

1. Open this project's folder in VS Code (`File > Open Folder...`).
2. VS Code should pop up a notification in the bottom right offering
   to *"Reopen in Container"* — click it.
   - If you don't see that notification, open the Command Palette
     (`Cmd/Ctrl+Shift+P`), type `Dev Containers: Reopen in Container`,
     and select it.
3. Wait for the build to finish (first time only — it installs all the
   InfiniBand packages, a minute or two). VS Code is now running
   *inside* the container; the terminal you open from here
   (`` Ctrl+` ``) is already the right environment.

If it still won't start, check the **"Dev Containers"** output panel
(`View > Output`, then pick "Dev Containers" from the dropdown) for the
actual error and make sure Docker is running (`docker info` in a
terminal should not error out).

### 3. Do the exercises

Follow [TUTORIAL.md](TUTORIAL.md) — it walks through launching the
simulated fabric and includes one exercise per management tool.

`OSM_CACHE_DIR` is already set to a writable directory for the
non-root `student` user, so `opensm`'s persistent cache works out of
the box (the tutorial covers the one extra flag `opensm` needs for its
log dumps).

## Using your own topology

Drop a real fabric capture into `topologies/` and point
`start-fabric.sh` at it:

```bash
ibnetdiscover > topologies/my-cluster.net
scripts/start-fabric.sh topologies/my-cluster.net
```

See [topologies/README.md](topologies/README.md) for the file format
and more example topologies.
