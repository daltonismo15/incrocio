# Vigile vs semaforo in un incrocio asimmetrico. PROGETTO ANCORA EMBRIONALE, sviluppato su mio imput e sotto mia supervisione da Claude (Opus 4.8, Fable 5)

Simulazione Monte Carlo a tempo discreto di un incrocio asimmetrico (asse Est‑Ovest a 3 corsie con traffico dominante, asse Nord‑Sud a 2 corsie) in cui si confrontano due strategie di controllo:

- **Semaforo fisso ottimizzato** — ciclo con verdi fissi (g_EW, g_NS), ottimizzati via grid search per ogni scenario di domanda;
- **Vigile adattivo** — un agente che osserva le code e cambia fase quando la strada in attesa ha veicoli e il verde minimo è trascorso (o la propria coda è vuota), con un tasso di errore `p` che modella distrazioni (la fase corrente viene prolungata inutilmente).

Entrambe le strategie scaricano i veicoli alla stessa portata di saturazione (corsie / headway): il vigile comanda il segnale, quindi non ha penalità di scarico manuale. Il confronto è **puramente di temporizzazione**.

## Modello

- Arrivi Poisson al secondo per asse, con utilizzazione totale `rho = 0.85` e rapporto di flusso `k = λ_EW / λ_NS ∈ {2, 5, 10, 100}`.
- Attesa di un veicolo = tempo dall'arrivo all'inizio del verde in cui viene servito (0 se arriva a verde e c'è capacità). I veicoli ancora in coda a fine simulazione contribuiscono con l'attesa maturata.
- Metrica principale: `max(attesa media NS, attesa media EW)` — penalizza le soluzioni che sacrificano l'asse minore.
- Tempo perso per cambio fase: `clearance = 3 s` per entrambe le strategie.

## Risultati principali

| k | Semaforo fisso ottimo (MAX wait) | Vigile a p = 0 (MAX wait) | Errore di crossover |
|---|---|---|---|
| 2 | ~18 s (42s/34s, ciclo 82s) | ~10 s | ~14 % |
| 5 | ~24 s (48s/18s) | ~15 s | ~21 % |
| 10 | ~26 s (54s/12s) | ~16 s | ~4–5 % |
| 100 | ~27 s (52s/3s) | ~3 s | ~40 % |

Il vigile attento batte sempre il semaforo fisso ottimo; il vantaggio è enorme quando il flusso è molto sbilanciato (k = 100), perché il semaforo fisso è costretto a dare comunque un verde ciclico all'asse quasi vuoto. Il vantaggio si erode all'aumentare del tasso di errore: il punto di pareggio dipende fortemente da k.

![Risultati principali](figures/fig_asymmetric.png)

![Split ottimo e attesa migliore](figures/fig_asym_optimal.png)

## Struttura

```
src/
  asymmetric.py        # modello: parametri, arrivi, simulatori, ottimizzazione
  run_asymmetric.py    # esegue lo studio completo e salva figures/asym_results.json
  make_asym_figure.py  # figura 2x2: attesa vs tasso di errore del vigile
  make_asym_optimal.py # figura riassuntiva: split ottimo e attesa minima vs k
figures/               # output: JSON dei risultati, PNG e PDF delle figure
```

## Esecuzione

```bash
pip install -r requirements.txt
cd src
python run_asymmetric.py      # ~1-2 minuti: ottimizza e salva i risultati
python make_asym_figure.py    # genera figures/fig_asymmetric.{png,pdf}
python make_asym_optimal.py   # genera figures/fig_asym_optimal.{png,pdf}
```

## Limiti noti

- Passo temporale di 1 s e servizio "a inizio verde": si trascura lo shuffle di scarico della coda entro il verde.
- Il vigile decide guardando solo la presenza di veicoli in coda (non la lunghezza relativa delle code): la politica è controllata dal solo `min_green`.
- Nessuna modellazione di pedoni, svolte, o corsie dedicate.

## Licenza

MIT — vedi [LICENSE](LICENSE).
