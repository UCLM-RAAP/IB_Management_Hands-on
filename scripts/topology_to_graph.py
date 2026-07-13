#!/usr/bin/env python3
"""Convert an ibnetdiscover/ibsim topology file into graph files.

Reads the same plain-text format ibsim consumes (see topologies/README.md).
Uses the Python `graphviz` module to build the graph and optionally
render a local PNG/SVG preview. Also writes a GraphML file, since Gephi
Lite (https://lite.gephi.org, the no-install web version of Gephi)
imports GraphML/GEXF but not Graphviz's DOT format.
"""

import argparse
import re
import sys
import xml.etree.ElementTree as ET

import graphviz

HEADER_RE = re.compile(
    r'^(?P<type>Switch|Hca|Ca)\s+\d+\s+"(?P<nodeid>[^"]+)"'
)
DESC_RE = re.compile(r'#\s*"(?P<desc>[^"]*)"')
LID_RE = re.compile(r'\blid\s+(?P<lid>\d+)\b')
PORT_RE = re.compile(
    r'^\[\d+\]\s*(?:\([0-9a-fA-F]+\))?\s*"(?P<remote>[^"]+)"\[\d+\]'
)

GRAPHML_NS = "http://graphml.graphdrawing.org/xmlns"


def parse(lines):
    nodes = {}  # nodeid -> (kind, label)
    edges = set()
    current = None

    for line in lines:
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue

        m = HEADER_RE.match(line)
        if m:
            nodeid = m.group("nodeid")
            kind = "switch" if m.group("type") == "Switch" else "host"
            desc_m, lid_m = DESC_RE.search(line), LID_RE.search(line)
            desc = desc_m.group("desc") if desc_m else None
            lid = lid_m.group("lid") if lid_m else None
            if kind == "host" and desc:
                label = desc.split(" HCA")[0].split(" mlx")[0]
            elif kind == "switch" and lid:
                label = f"SW-{lid}"
            else:
                label = nodeid
            nodes[nodeid] = (kind, label)
            current = nodeid
            continue

        m = PORT_RE.match(line)
        if m and current:
            edges.add(frozenset((current, m.group("remote"))))

    return nodes, edges


def build_graphviz(nodes, edges, name="fabric"):
    g = graphviz.Graph(name)
    g.attr("node", fontsize="10")
    for nodeid, (kind, label) in nodes.items():
        if kind == "switch":
            g.node(nodeid, label=label, shape="box",
                   style="filled", fillcolor="#a6cee3")
        else:
            g.node(nodeid, label=label, shape="ellipse",
                   style="filled", fillcolor="#b2df8a")
    for edge in edges:
        a, b = tuple(edge)
        if a in nodes and b in nodes:
            g.edge(a, b)
    return g


def write_graphml(nodes, edges, path):
    ET.register_namespace("", GRAPHML_NS)
    root = ET.Element(f"{{{GRAPHML_NS}}}graphml")
    ET.SubElement(root, f"{{{GRAPHML_NS}}}key", id="label",
                  **{"for": "node", "attr.name": "label", "attr.type": "string"})
    ET.SubElement(root, f"{{{GRAPHML_NS}}}key", id="kind",
                  **{"for": "node", "attr.name": "kind", "attr.type": "string"})
    graph_el = ET.SubElement(root, f"{{{GRAPHML_NS}}}graph",
                              id="G", edgedefault="undirected")

    ids = {nodeid: f"n{i}" for i, nodeid in enumerate(nodes)}
    for nodeid, (kind, label) in nodes.items():
        node_el = ET.SubElement(graph_el, f"{{{GRAPHML_NS}}}node", id=ids[nodeid])
        ET.SubElement(node_el, f"{{{GRAPHML_NS}}}data", key="label").text = label
        ET.SubElement(node_el, f"{{{GRAPHML_NS}}}data", key="kind").text = kind

    for i, edge in enumerate(edges):
        a, b = tuple(edge)
        if a in ids and b in ids:
            ET.SubElement(graph_el, f"{{{GRAPHML_NS}}}edge",
                           id=f"e{i}", source=ids[a], target=ids[b])

    ET.ElementTree(root).write(path, encoding="UTF-8", xml_declaration=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", nargs="?", type=argparse.FileType("r"),
                     default=sys.stdin,
                     help="topology file in ibnetdiscover format (default: stdin)")
    ap.add_argument("-o", "--output", default="topology",
                     help="output basename: writes <output>.dot and "
                          "<output>.graphml (default: topology)")
    ap.add_argument("--render", choices=["png", "svg"], default=None,
                     help="also render a local preview image with Graphviz's 'dot'")
    args = ap.parse_args()

    nodes, edges = parse(args.input)
    if not nodes:
        sys.exit("No nodes found -- is the input really an ibnetdiscover-format file?")

    g = build_graphviz(nodes, edges)
    dot_path = g.save(filename=f"{args.output}.dot")
    print(f"Wrote {dot_path} ({len(nodes)} nodes, {len(edges)} links)")

    graphml_path = f"{args.output}.graphml"
    write_graphml(nodes, edges, graphml_path)
    print(f"Wrote {graphml_path} -- import this one into Gephi Lite")

    if args.render:
        g.engine = "sfdp"
        g.format = args.render
        rendered = g.render(filename=args.output, cleanup=True)
        print(f"Rendered {rendered}")


if __name__ == "__main__":
    main()