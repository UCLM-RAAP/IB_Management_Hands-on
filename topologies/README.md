# Topologies

`ibsim` consumes a plain-text fabric description compatible with the
output of `ibnetdiscover`. Two kinds of files live in this directory:

- **Provided examples** — small, hand-written topologies for early
  exercises (e.g. `fattree-2-2-4.net`: 2 spine switches, 2 leaf
  switches, 4 hosts) plus one real-world capture for the visualization
  exercise (`cluster-36nodes.net`: 48 switches, 36 hosts).
- **Real captures** — drop in a snapshot from an actual fabric, then
  feed it straight into the simulator:

  ```bash
  ibnetdiscover > topologies/my-cluster.net
  ibsim -s topologies/my-cluster.net
  ```

## File format

```text
type(Switch|Hca)  ports(1-255)  "node-id"
[local-port]  "remote-node-id"[remote-port]
```

Each physical link is declared from **both** endpoints. Optionally,
link width can be set with `w=(1|4|12)`. The first port line
encountered in the file becomes the default attachment point for the
simulated local interface (matched against `SIM_HOST` when set).

See `ibsim(1)` and the `net-examples/` directory in
[linux-rdma/ibsim](https://github.com/linux-rdma/ibsim) for more sample
files and the `include` / `do` directives.
