# Presenze Parlamento

Progetto civico per monitorare presenza e attivita documentata dei parlamentari italiani usando fonti istituzionali aperte.

## Obiettivo

Pubblicare statistiche verificabili su:

- presenza alle votazioni elettroniche;
- partecipazione documentata all'attivita parlamentare;
- atti presentati o firmati;
- interventi in Aula e, dove disponibile, in Commissione;
- andamenti nel tempo per parlamentare, gruppo, Camera/Senato e territorio.

Il progetto evita giudizi personali: mostra indicatori, fonti, definizioni e limiti metodologici.

## Struttura

- `data/raw`: dati originali scaricati dalle fonti;
- `data/processed`: dati normalizzati e pronti per il sito;
- `scripts`: script di raccolta, pulizia e calcolo metriche;
- `site`: sito statico o app di visualizzazione;
- `docs`: metodo, fonti, note legali e scelte editoriali;
- `outputs`: esportazioni e report generati.

## Primo MVP

1. Partire dal Senato, perche il portale dati.senato.it rende disponibili download CSV/JSON/XML delle votazioni elettroniche con dettaglio dei singoli senatori.
2. Calcolare presenza, assenza e missioni/congedi se presenti nei dati.
3. Aggiungere un secondo indicatore semplice di attivita: interventi o atti, a seconda della qualita dei dati ottenuti.
4. Pubblicare una dashboard statica con classifica, schede individuali e pagina Metodo.

## Stato attuale

MVP pubblicabile:

- pipeline SPARQL sul Senato;
- metriche di presenza sulle votazioni recenti con dettaglio individuale;
- dashboard statica in `site`;
- esportazioni CSV/JSON per revisione.

## Fonti iniziali

- Senato Open Data: https://dati.senato.it/sito/scarica_i_dati
- Senato SPARQL: https://dati.senato.it/sparql
- Camera Open Data: https://dati.camera.it
- Camera SPARQL: https://dati.camera.it/sparql

## Principi editoriali

- Ogni numero deve avere una fonte riproducibile.
- Le classifiche devono indicare periodo osservato, camera, legislatura e data di aggiornamento.
- Il termine "produttivita" va usato con cautela: preferire "attivita documentata" o "partecipazione parlamentare".
- I dati vanno presentati con limiti espliciti e diritto di rettifica.
