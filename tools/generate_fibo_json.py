"""
Generate a JSON representation of the FIBO ontology from RDF sources.

The script merges the supplied RDF files, extracts classes and properties,
and writes a JSON file that preserves labels, comments, and hierarchy
relationships (parents and children). By default all ``.rdf`` files in the
repository root are used.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable, List, Mapping, MutableMapping

from rdflib import RDF, RDFS, OWL, Graph
from rdflib.term import Identifier


def collect_rdf_files(inputs: Iterable[str] | None, repo_root: Path) -> List[Path]:
    if inputs:
        return [Path(path).expanduser().resolve() for path in inputs]

    return sorted(repo_root.rglob("*.rdf"))


def load_graph(files: Iterable[Path]) -> Graph:
    graph = Graph()
    for rdf_file in files:
        graph.parse(rdf_file)
    return graph


def collect_classes(graph: Graph) -> MutableMapping[Identifier, Mapping[str, List[str]]]:
    class_nodes: MutableMapping[Identifier, MutableMapping[str, List[str]]] = {}

    class_candidates = set(graph.subjects(RDF.type, OWL.Class)) | set(
        graph.subjects(RDF.type, RDFS.Class)
    )

    for node in class_candidates:
        class_nodes.setdefault(node, {"label": [], "comment": [], "parents": []})

    for node, details in class_nodes.items():
        for label in graph.objects(node, RDFS.label):
            details["label"].append(str(label))
        for comment in graph.objects(node, RDFS.comment):
            details["comment"].append(str(comment))
        for parent in graph.objects(node, RDFS.subClassOf):
            details["parents"].append(str(parent))

    children: defaultdict[str, List[str]] = defaultdict(list)
    for node, details in class_nodes.items():
        for parent in details["parents"]:
            children[parent].append(str(node))

    for node, details in class_nodes.items():
        details["label"] = sorted(set(details["label"]))
        details["comment"] = sorted(set(details["comment"]))
        details["parents"] = sorted(set(details["parents"]))
        details["children"] = sorted(set(children.get(str(node), [])))

    return class_nodes


def collect_properties(graph: Graph) -> MutableMapping[Identifier, Mapping[str, List[str]]]:
    property_nodes: MutableMapping[Identifier, MutableMapping[str, List[str]]] = {}
    property_types = {
        OWL.ObjectProperty: "ObjectProperty",
        OWL.DatatypeProperty: "DatatypeProperty",
        OWL.AnnotationProperty: "AnnotationProperty",
    }

    for property_type, type_label in property_types.items():
        for node in graph.subjects(RDF.type, property_type):
            property_nodes.setdefault(
                node,
                {
                    "label": [],
                    "comment": [],
                    "type": type_label,
                    "domains": [],
                    "ranges": [],
                    "parents": [],
                },
            )

    for node, details in property_nodes.items():
        for label in graph.objects(node, RDFS.label):
            details["label"].append(str(label))
        for comment in graph.objects(node, RDFS.comment):
            details["comment"].append(str(comment))
        for domain in graph.objects(node, RDFS.domain):
            details["domains"].append(str(domain))
        for range_ in graph.objects(node, RDFS.range):
            details["ranges"].append(str(range_))
        for parent in graph.objects(node, RDFS.subPropertyOf):
            details["parents"].append(str(parent))

    children: defaultdict[str, List[str]] = defaultdict(list)
    for node, details in property_nodes.items():
        for parent in details["parents"]:
            children[parent].append(str(node))

    for node, details in property_nodes.items():
        details["label"] = sorted(set(details["label"]))
        details["comment"] = sorted(set(details["comment"]))
        details["domains"] = sorted(set(details["domains"]))
        details["ranges"] = sorted(set(details["ranges"]))
        details["parents"] = sorted(set(details["parents"]))
        details["children"] = sorted(set(children.get(str(node), [])))

    return property_nodes


def build_payload(graph: Graph) -> Mapping[str, object]:
    classes = collect_classes(graph)
    properties = collect_properties(graph)

    return {
        "prefixes": {str(prefix): str(namespace) for prefix, namespace in graph.namespaces()},
        "stats": {
            "class_count": len(classes),
            "property_count": len(properties),
        },
        "classes": [
            {"id": str(node), **details}
            for node, details in sorted(classes.items(), key=lambda item: str(item[0]))
        ],
        "properties": [
            {"id": str(node), **details}
            for node, details in sorted(properties.items(), key=lambda item: str(item[0]))
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate JSON from FIBO RDF files.")
    parser.add_argument(
        "--input",
        nargs="*",
        help="Paths to RDF files. Defaults to all .rdf files in the repository root.",
    )
    parser.add_argument(
        "--output",
        default="fibo.json",
        help="Path to write the generated JSON (default: fibo.json in repository root).",
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="Indentation level for the output JSON (default: 2).",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    rdf_files = collect_rdf_files(args.input, repo_root)
    if not rdf_files:
        raise SystemExit("No RDF files were found. Provide explicit paths with --input.")

    graph = load_graph(rdf_files)
    payload = build_payload(graph)

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = repo_root / output_path

    output_path.write_text(json.dumps(payload, indent=args.indent, ensure_ascii=False))
    print(f"Wrote ontology JSON to {output_path}")


if __name__ == "__main__":
    main()
