#!/usr/bin/env python3
"""Scarica votazioni recenti del Senato e calcola presenze individuali."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SITE_DATA_DIR = ROOT / "site" / "data"
ENDPOINT = "https://dati.senato.it/sparql"


def sparql(query: str) -> dict:
    params = urllib.parse.urlencode({"query": query, "format": "application/sparql-results+json"})
    request = urllib.request.Request(
        f"{ENDPOINT}?{params}",
        headers={
            "Accept": "application/sparql-results+json",
            "User-Agent": "presenze-parlamento/0.1",
        },
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def value(binding: dict, key: str) -> str:
    item = binding.get(key)
    return item.get("value", "") if item else ""


def int_value(binding: dict, key: str) -> int:
    raw = value(binding, key)
    return int(raw) if raw else 0


def vote_list_query(limit: int) -> str:
    return f"""
PREFIX osr: <http://dati.senato.it/osr/>

SELECT ?votazione ?data ?numeroSeduta ?label ?tipo ?favorevoli ?contrari ?astenuti ?presenti ?congedoMissione
WHERE {{
  ?votazione a osr:Votazione ;
    osr:seduta ?seduta .
  ?seduta osr:legislatura 19 ;
    osr:dataSeduta ?data ;
    osr:numeroSeduta ?numeroSeduta .
  OPTIONAL {{ ?votazione <http://www.w3.org/2000/01/rdf-schema#label> ?label . }}
  OPTIONAL {{ ?votazione osr:tipoVotazione ?tipo . }}
  OPTIONAL {{ ?votazione osr:favorevoli ?favorevoli . }}
  OPTIONAL {{ ?votazione osr:contrari ?contrari . }}
  OPTIONAL {{ ?votazione osr:astenuti ?astenuti . }}
  OPTIONAL {{ ?votazione osr:presenti ?presenti . }}
  OPTIONAL {{ ?votazione osr:congedoMissione ?congedoMissione . }}
}}
ORDER BY DESC(?data) DESC(?numeroSeduta) ?votazione
LIMIT {limit}
""".strip()


def senators_query() -> str:
    return """
PREFIX osr: <http://dati.senato.it/osr/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>

SELECT DISTINCT ?senatore ?nome ?cognome ?inizioMandato ?tipoMandato
WHERE {
  ?senatore a osr:Senatore.
  ?senatore foaf:firstName ?nome.
  ?senatore foaf:lastName ?cognome.
  ?senatore osr:mandato ?mandato.
  ?mandato osr:legislatura ?legislatura.
  ?mandato osr:inizio ?inizioMandato.
  ?mandato osr:tipoMandato ?tipoMandato.
  OPTIONAL { ?mandato osr:fine ?fineMandato. }
  FILTER(?legislatura=19)
  FILTER(!bound(?fineMandato))
}
ORDER BY ?cognome ?nome
""".strip()


def individual_votes_query(vote_uri: str) -> str:
    return f"""
PREFIX osr: <http://dati.senato.it/osr/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>

SELECT DISTINCT ?predicate ?senatore ?nome ?cognome
WHERE {{
  <{vote_uri}> ?predicate ?senatore .
  ?senatore a osr:Senatore ;
    foaf:firstName ?nome ;
    foaf:lastName ?cognome .
  FILTER(?predicate IN (osr:favorevole, osr:contrario, osr:astenuto))
}}
ORDER BY ?predicate ?cognome ?nome
""".strip()


def local_vote_value(predicate_uri: str) -> str:
    return predicate_uri.rstrip("/").split("/")[-1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--sleep", type=float, default=0.2)
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    SITE_DATA_DIR.mkdir(parents=True, exist_ok=True)

    senators_payload = sparql(senators_query())
    senators = {}
    for binding in senators_payload["results"]["bindings"]:
        senatore = value(binding, "senatore")
        senators[senatore] = {
            "id_parlamentare": senatore,
            "nome": value(binding, "nome"),
            "cognome": value(binding, "cognome"),
            "nome_completo": f"{value(binding, 'nome')} {value(binding, 'cognome')}",
            "inizio_mandato": value(binding, "inizioMandato"),
            "tipo_mandato": value(binding, "tipoMandato"),
        }

    votes_payload = sparql(vote_list_query(args.limit))
    vote_bindings = votes_payload["results"]["bindings"]
    votazioni = []
    votazioni_escluse = []
    individual_rows = []
    presence_by_senator = Counter()
    vote_value_counts = defaultdict(Counter)

    for index, binding in enumerate(vote_bindings, start=1):
        vote_uri = value(binding, "votazione")
        vote = {
            "id_votazione": vote_uri,
            "data": value(binding, "data"),
            "seduta": value(binding, "numeroSeduta"),
            "titolo": value(binding, "label"),
            "tipo": value(binding, "tipo"),
            "favorevoli": int_value(binding, "favorevoli"),
            "contrari": int_value(binding, "contrari"),
            "astenuti": int_value(binding, "astenuti"),
            "presenti_dichiarati": int_value(binding, "presenti"),
            "congedo_missione_dichiarati": int_value(binding, "congedoMissione"),
        }

        payload = sparql(individual_votes_query(vote_uri))
        seen_in_vote = set()
        for row in payload["results"]["bindings"]:
            senator_uri = value(row, "senatore")
            esito = local_vote_value(value(row, "predicate"))
            seen_in_vote.add(senator_uri)
            vote_value_counts[senator_uri][esito] += 1
            individual_rows.append(
                {
                    "id_votazione": vote_uri,
                    "data": vote["data"],
                    "seduta": vote["seduta"],
                    "id_parlamentare": senator_uri,
                    "nome": value(row, "nome"),
                    "cognome": value(row, "cognome"),
                    "esito_voto": esito,
                    "presente": "1",
                }
            )

        vote["presenti_individuali_rilevati"] = len(seen_in_vote)
        if not seen_in_vote:
            votazioni_escluse.append(
                {
                    **vote,
                    "motivo_esclusione_metriche": "Nessun voto individuale trovato come favorevole, contrario o astenuto.",
                }
            )
            print(f"[{index}/{len(vote_bindings)}] {vote['data']} seduta {vote['seduta']}: esclusa, dettagli individuali non trovati")
            time.sleep(args.sleep)
            continue

        votazioni.append(vote)
        for senator_uri in seen_in_vote:
            presence_by_senator[senator_uri] += 1

        print(f"[{index}/{len(vote_bindings)}] {vote['data']} seduta {vote['seduta']}: {len(seen_in_vote)} presenti individuali")
        time.sleep(args.sleep)

    total_votes = len(votazioni)
    metric_rows = []
    for senator_uri, senator in senators.items():
        presenze = presence_by_senator[senator_uri]
        assenze_non_classificate = total_votes - presenze
        metric_rows.append(
            {
                **senator,
                "camera": "Senato",
                "legislatura": "19",
                "votazioni_considerate": total_votes,
                "presenze": presenze,
                "assenze_non_classificate": assenze_non_classificate,
                "favorevole": vote_value_counts[senator_uri]["favorevole"],
                "contrario": vote_value_counts[senator_uri]["contrario"],
                "astenuto": vote_value_counts[senator_uri]["astenuto"],
                "presenza_percentuale": round((presenze / total_votes * 100), 2) if total_votes else 0,
                "fonte_url": senator_uri,
            }
        )

    metric_rows.sort(key=lambda row: (-row["presenza_percentuale"], row["cognome"], row["nome"]))
    generated_at = datetime.now(timezone.utc).isoformat()

    write_csv(PROCESSED_DIR / "senato_votazioni_recenti.csv", votazioni)
    write_csv(PROCESSED_DIR / "senato_votazioni_recenti_escluse.csv", votazioni_escluse)
    write_csv(PROCESSED_DIR / "senato_voti_individuali_recenti.csv", individual_rows)
    write_csv(PROCESSED_DIR / "senato_metriche_presenza_recenti.csv", metric_rows)

    site_payload = {
        "generated_at": generated_at,
        "fonte": "https://dati.senato.it/sparql",
        "camera": "Senato",
        "legislatura": "19",
        "periodo": {
            "da": min((v["data"] for v in votazioni), default=""),
            "a": max((v["data"] for v in votazioni), default=""),
        },
        "note_metodo": "Presenza calcolata quando il senatore compare come favorevole, contrario o astenuto nella votazione. Le missioni/congedi sono per ora disponibili solo come conteggio aggregato della votazione e non attribuite al singolo senatore.",
        "votazioni": votazioni,
        "votazioni_escluse": votazioni_escluse,
        "metriche": metric_rows,
    }
    (SITE_DATA_DIR / "senato-presenze.json").write_text(
        json.dumps(site_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (SITE_DATA_DIR / "senato-presenze.js").write_text(
        "window.SENATO_PRESENZE = " + json.dumps(site_payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"Generate metriche per {len(metric_rows)} senatori su {total_votes} votazioni")


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
