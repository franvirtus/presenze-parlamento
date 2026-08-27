# Schema Dati Iniziale

Schema ipotizzato per il primo output normalizzato.

## Parlamentari

```text
id_parlamentare
camera
legislatura
nome
cognome
gruppo
circoscrizione
inizio_mandato
fine_mandato
fonte_url
```

## Votazioni

```text
id_votazione
camera
legislatura
data
seduta
titolo
tipo
fonte_url
```

## Voti Individuali

```text
id_votazione
id_parlamentare
esito_voto
presente
assente
giustificato
fonte_url
```

## Metriche Presenza

```text
id_parlamentare
periodo_da
periodo_a
votazioni_totali
presenze
assenze
assenze_giustificate
presenza_percentuale
ultimo_aggiornamento
```

Lo schema verra adattato dopo l'ispezione dei dataset reali.
