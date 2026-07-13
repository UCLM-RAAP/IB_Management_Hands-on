# Tutorial: Managing a Simulated InfiniBand Fabric

This walks you through launching the simulated fabric and running one exercise per management/diagnostic tool available in the container.
Every command below was verified against the `topologies/fattree-2-2-4.net` example topology before writing this guide, so your output should look close to what's shown here (LIDs may shift slightly depending on discovery order — that's normal, just use the LIDs *you* observe).

## 0. Launch the fabric

You'll want three terminals inside the devcontainer.

**Terminal 1 — the simulator itself:**

```bash
scripts/start-fabric.sh topologies/fattree-2-2-4.net
```

Leave this running. It prints `Network simulator ready.` and drops you
into a `sim>` console — that's normal, don't close it.

**Terminal 2 — the subnet manager, running continuously:**

```bash
ibsim-run opensm -f /tmp/opensm.log --dump_files_dir "$HOME/.cache/opensm"
```

Leave this in the foreground too. `opensm` must keep running for the
whole session: some tools (`saquery`, live port changes) talk to the
running SM, not just to the switches directly. You should see
`SUBNET UP` scroll by after a couple of seconds.

**Terminal 3 — your working shell for every exercise below:**

```bash
ibsim-run bash
```

Every InfiniBand command in this tutorial must run inside a shell
started with `ibsim-run` (or individually prefixed with it) — that's
what redirects the tool from the real `/dev/umadX` device to the
simulated fabric.

---

## Exercise 1 — Discover the topology: `ibnetdiscover`

```bash
ibnetdiscover
```

Dumps every node and link `opensm` found. You should see 4 switches
(`Spine1`, `Spine2`, `Leaf1`, `Leaf2`) and 4 hosts (`Host1`-`Host4`),
matching `topologies/fattree-2-2-4.net`.

**Try it:** redirect the output to a file and compare it, line by
line, against the `.net` file you started the simulator with. Every
link should appear twice (once from each side).

```bash
ibnetdiscover > /tmp/discovered.txt
cat /tmp/discovered.txt
```

---

## Exercise 2 — List nodes by type: `ibhosts`, `ibswitches`, `ibnodes`

```bash
ibhosts       # only the HCAs (hosts)
ibswitches    # only the switches
ibnodes       # both
```

Each line shows the node's GUID, port count, name, and — for
switches — the LID `opensm` assigned it.

**Try it:** build a little reference table of "node name → LID" from
this output. You'll reuse those LIDs in every exercise below, since
they depend on discovery order and may differ from the examples here.

---

## Exercise 3 — Local port status: `ibstat`

```bash
ibstat
```

Shows the state of the port your shell is currently attached to
(`Active` / `LinkUp`, its rate, base LID, SM LID, etc). Since
`ibsim-run` attaches you at a fixed point in the topology, this is
effectively "my own port's status".

> `ibstatus` is *not* included here — it reads `/sys/class/infiniband`
> directly instead of going through `libibumad`, so `ibsim-run` can't
> redirect it into the simulator. See the limitations note at the
> bottom of this file.

**Try it:** compare the `Base lid` field here with the LID
`ibswitches`/`ibhosts` reported for the same node:

```bash
ibstat
ibswitches
```

---

## Exercise 4 — Query a node/port over SMPs: `smpquery`

```bash
smpquery nodeinfo <LID>
smpquery portinfo <LID> <port>
```

Example, querying node info for LID 1:

```bash
smpquery nodeinfo 1
```

`smpquery` talks directly to the node via Subnet Management Packets —
no SM or SA involved, just like a real management station probing a
switch.

**Try it:** run `smpquery portinfo` for every port of one of the leaf
switches and check which ports are `Active` (connected) vs `Down`:

```bash
for p in 1 2 3 4 5 6 7 8; do smpquery portinfo <LID> $p; done
```

---

## Exercise 5 — Find the master subnet manager: `sminfo`

```bash
sminfo
```

Reports the LID, GUID, priority and state (`SMINFO_MASTER`, etc.) of
whichever SM currently owns the fabric — the `opensm` you started in
terminal 2.

**Try it:** in terminal 2, stop `opensm` with `Ctrl-C`, rerun `sminfo`
in terminal 3, then restart it:

```bash
ibsim-run opensm -f /tmp/opensm.log --dump_files_dir "$HOME/.cache/opensm"
```

Notice how the "activity count" keeps climbing each time it re-sweeps
the fabric.

---

## Exercise 6 — Per-switch link status: `iblinkinfo`

```bash
iblinkinfo
```

Lists every switch, one line per port, with link state, speed/width,
and what's on the other end. Ports with nothing connected show as
`Down/ Polling`.

**Try it:** find a switch with unused ports (any port beyond 4 on our
8-port switches) and confirm they show as down — those are "free
slots" you could cable a 5th host to.

---

## Exercise 7 — Read the forwarding tables: `ibroute`

```bash
ibroute <switch-LID>
```

Example, dumping the leaf switch whose LID you found in Exercise 2:

```bash
ibroute 4
```

Shows the unicast forwarding table `opensm` programmed into that
switch: for every LID in the fabric, which output port a packet gets
sent out.

**Try it:** pick one of the destination LIDs from the table and find
the matching entry in `iblinkinfo`'s output for that switch — confirm
the port numbers agree.

---

## Exercise 8 — Trace a path: `ibtracert`

```bash
ibtracert <source-LID> <destination-LID>
```

Example, between two hosts:

```bash
ibtracert 2 8
```

Prints the hop-by-hop path a packet takes from source to destination,
through every switch on the way.

**Try it:** trace between two hosts hanging off the *same* leaf switch
and compare the (shorter) path to one between hosts on different leaf
switches:

```bash
ibtracert 2 6   # Host1 -> Host2, same leaf switch
ibtracert 2 8   # Host1 -> Host4, different leaf switch
```

---

## Exercise 9 — Port counters: `perfquery`

```bash
perfquery <LID> <port>
```

Example:

```bash
perfquery 4 1
```

Dumps the port's error and traffic counters (`PortXmitPkts`,
`PortRcvData`, `SymbolErrorCounter`, etc).

**Try it:** note down `PortXmitPkts`/`PortRcvPkts`, generate some SMP
traffic, then query the same port again — the counters should have
gone up:

```bash
perfquery 4 1
ibnetdiscover > /dev/null
ibtracert 2 8
perfquery 4 1
```

---

## Exercise 10 — Fabric-wide error scan: `ibqueryerrors`

```bash
ibqueryerrors
```

Walks every node and port, flags anything with error counters past a
threshold. On a freshly-simulated fabric you should get a clean
summary (`0 bad nodes found`).

**Try it:** this is the tool you'd run first thing on a real cluster
to get a one-screen health summary — compare its output style to
`ibnetdiscover`'s (topology) and `perfquery`'s (single port detail).

---

## Exercise 11 — Query and change port state: `ibportstate`

Query a port:

```bash
ibportstate <LID> <port>
```

> You may see a harmless `Connection timed out` / `smp query nodeinfo
> failed` warning above the actual port info — that's a known quirk of
> the simulator's extended-speed query, not a real error. The
> `PortInfo` block printed above is the real answer.

Now try actually managing the fabric — disable an inter-switch link
and watch the topology react:

```bash
ibportstate <leaf-LID> <uplink-port> disable
ibnetdiscover   # that link should be gone
ibportstate <leaf-LID> <uplink-port> enable
```

**Try it:** after `disable`, rerun `ibtracert` between two hosts that
used to route through that link and confirm `opensm` rerouted them
through the remaining spine:

```bash
ibtracert 2 8
```

Note: in the simulator, `enable` doesn't always bring the link back to
`Active` on its own — if `ibnetdiscover` still doesn't show it after a
few seconds, restart `ibsim` (terminal 1) to reset the fabric.

---

## Exercise 12 — Query the Subnet Administrator: `saquery`

```bash
saquery
```

Unlike `smpquery` (direct node queries) or `ibroute` (a switch's local
table), `saquery` asks the **SM's own database** for every node record
it holds — this only works while `opensm` is actually running (not a
one-shot `-o` run), since the SA is a service the SM provides.

**Try it:** compare a `NodeRecord` from `saquery`'s output against the
matching node in `ibnetdiscover`'s — same GUIDs, same LID.

---

## Exercise 13 (bonus) — Visualize a real fabric with Graphviz + Gephi

Everything so far has been text output. This exercise turns a topology
into an actual picture: parse it with Python's `graphviz` module, then
explore it visually in [Gephi Lite](https://lite.gephi.org) — the
no-install, browser-based version of Gephi.

`topologies/cluster-36nodes.net` is a real capture from an actual
InfiniBand cluster — 48 switches and 36 hosts — much bigger and messier
than the 4-switch example, which is what makes it worth looking at as a
graph instead of scrolling through text.

**1. Load the bigger topology.** In terminal 1, stop the current
`ibsim` (`Ctrl-C`) and restart it against the real capture:

```bash
scripts/start-fabric.sh topologies/cluster-36nodes.net
```

In terminal 2, restart `opensm` the same way as before and wait for
`SUBNET UP`.

**2. Capture the topology and convert it to a graph.** In terminal 3:

```bash
mkdir -p output
ibnetdiscover > output/cluster-36nodes.txt
python3 scripts/topology_to_graph.py -o output/cluster-36nodes --render png output/cluster-36nodes.txt
```

`scripts/topology_to_graph.py` uses the `graphviz` module to build the
graph and, because you passed `--render png`, drops a quick local
preview at `output/cluster-36nodes.png` (open it right away — switches
are blue boxes labeled with their LID, hosts are green ellipses labeled
with their hostname). It also writes `output/cluster-36nodes.graphml`:
that's the file you'll actually upload, since Gephi Lite reads
GraphML/GEXF, not Graphviz's `.dot` format.

> Writing into `output/` (inside the project) instead of `/tmp` matters
> here: the devcontainer mounts your project folder directly from your
> machine, so anything saved there already shows up in your normal
> file explorer/Finder next to the repo — nothing to download.

**3. Open it in Gephi Lite.**

1. Go to <https://lite.gephi.org> in a browser on your own machine (no
   install, nothing sent to a server — it all runs locally in the tab).
2. "Open a local file" and pick `output/cluster-36nodes.graphml` from
   your project folder.
3. In the **Layout** panel, pick **ForceAtlas2**, run it for a few
   seconds, then stop it once the graph settles.
4. In the **Appearance** panel, color and/or size nodes by the `kind`
   attribute (switch vs. host) or by degree — the spine switches (many
   connections) should visually stand out from the leaf switches
   (fewer) and hosts (exactly one).

> The `topology_to_graph.py` → GraphML pipeline above was tested
> end-to-end (including validating the XML); the Gephi Lite import
> steps follow its documented GraphML support but weren't run through
> an actual Gephi Lite session while writing this guide.

**Try it:** run the same commands from step 2 against the small
`topologies/fattree-2-2-4.net` example instead (point `start-fabric.sh`
at it first) and compare how much clearer an 8-node graph looks than
the 84-node one — then imagine trying to understand either one from
`ibnetdiscover` text alone.

---

## Known limitations of the simulator

- **`ibstatus`** reads `/sys/class/infiniband` directly instead of
  going through `libibumad`, so `ibsim-run`'s `LD_PRELOAD` trick can't
  redirect it — there's no real IB kernel module in the container to
  populate that sysfs tree. Use `ibstat` instead (Exercise 3).
- **`ibdiagnet`** (from `ibutils`) is installed, but in testing it
  consistently discovers `0 nodes` under `ibsim` — its discovery
  library doesn't route through the simulated `umad` device the way
  `infiniband-diags` tools do. Use `ibnetdiscover` + `ibqueryerrors`
  for the same "full fabric health check" purpose instead.
- **`ibping`** did not reliably reach a `-S` server attached at a
  different simulated node in testing; skip it for these exercises.

---

## Going further

Bring in a real fabric capture and repeat any of the exercises above
against it:

```bash
ibnetdiscover > topologies/my-cluster.net
scripts/start-fabric.sh topologies/my-cluster.net
```

See [topologies/README.md](topologies/README.md) for the file format.
