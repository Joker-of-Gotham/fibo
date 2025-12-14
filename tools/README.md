# FIBO RDF to JSON exporter

This directory contains a helper script that converts the RDF serialization of
FIBO into a JSON summary. The output includes namespaces, counts, and the full
set of classes and properties with their labels, comments, parents, and
children to help visualize the ontology hierarchy.

## Installation

Install the dependencies once (Python 3.10+ recommended):

```bash
python -m pip install -r requirements.txt
```

## Usage

Run the exporter from the repository root. By default it parses every `.rdf`
file in the repository tree and writes `fibo.json` next to them. You can
provide specific RDF inputs and a custom output path if needed.

```bash
python tools/generate_fibo_json.py \
  --input AboutFIBOProd.rdf MetadataFIBO.rdf \
  --output ./fibo.json
```

Use `--indent` to control JSON indentation (defaults to `2`).
