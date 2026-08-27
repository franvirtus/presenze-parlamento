#!/usr/bin/env python3
"""Scarica l'elenco dei senatori attualmente in carica da dati.senato.it."""

from __future__ import annotations

import csv
import json
import pathlib
import urllib.parse
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
ENDPOINT = "https://dati.senato.it/sparql"

QUERY = """
PREFIX osr: <http://dati.senato.it/osr/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>

SELECT DISTINCT ?senatore ?nome ?cognome ?inizioMandato ?legislatura ?tipoMandato
WHERE {
  ?senatore a osr:Senatore.
  ?senatore foaf:firstName ?nome.
  ?senatore foaf:lastName ?cognome.
  ?senatore osr:mandato ?mandato.
  ?mandato osr:legislatura ?legislatura.
  ?mandato osr:inizio ?inizioMandato.
  ?mandato osr:tipoMandato ?tipoMandato.
  OPTIONAL { ?mandato osr:fine ?fineMandato. }
  FILTER(!bound(?fineMandato))
}
ORDER BY ?cognome ?nome
""".strip()


def value(binding: dict, key: str) -> str:
    item = binding.get(key)
    return item.get("value", "") if item else ""


def fetch() -> dict:
    params = urllib.parse.urlencode({"query": QUERY, "format": "application/sparql-results+json"})
    request = urllib.request.Request(
        f"{ENDPOINT}?{params}",
        headers={"Accept": "application/sparql-results+json", "User-Agent": "presenze-parlamento/0.1"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    payload = fetch()
    raw_path = RAW_DIR / "senato_senatori_correnti.json"
    raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    rows = []
    for binding in payload["results"]["bindings"]:
        rows.append(
            {
                "id_parlamentare": value(binding, "senatore"),
                "camera": "Senato",
                "legislatura": value(binding, "legislatura"),
                "nome": value(binding, "nome"),
                "cognome": value(binding, "cognome"),
                "inizio_mandato": value(binding, "inizioMandato"),
                "tipo_mandato": value(binding, "tipoMandato"),
                "fonte_url": value(binding, "senatore"),
            }
        )

    csv_path = PROCESSED_DIR / "senato_senatori_correnti.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)

    print(f"Salvati {len(rows)} senatori in {csv_path}")


if __name__ == "__main__":
    main()
