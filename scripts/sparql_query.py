#!/usr/bin/env python3
"""Esegue una query SPARQL da file e salva il risultato JSON."""

from __future__ import annotations

import argparse
import json
import pathlib
import urllib.parse
import urllib.request


def fetch(endpoint: str, query: str) -> dict:
    params = urllib.parse.urlencode({"query": query, "format": "application/sparql-results+json"})
    request = urllib.request.Request(
        f"{endpoint}?{params}",
        headers={
            "Accept": "application/sparql-results+json",
            "User-Agent": "presenze-parlamento/0.1",
        },
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", default="https://dati.senato.it/sparql")
    parser.add_argument("--query-file", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    query = pathlib.Path(args.query_file).read_text(encoding="utf-8")
    payload = fetch(args.endpoint, query)
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Salvate {len(payload.get('results', {}).get('bindings', []))} righe in {out_path}")


if __name__ == "__main__":
    main()
