# Mappa Sputnik: LLM rilevanti e satelliti attivi per nazione

Questo repository aggiorna ogni lunedì in automatico il file `dati/mappa_sputnik.csv`.
Le mappe Datawrapper di "Segnali dallo Sputnik" leggono quel file.

- **Satelliti:** [CelesTrak SATCAT](https://celestrak.org/satcat/). Conta i payload ancora in orbita con stato operativo (`+`, `P`, `B`, `S`, `X`).
- **LLM:** [Epoch AI, database completo "All AI models"](https://epoch.ai/data/ai-models). `llm_totale` conta i modelli con dominio "Language" pubblicati dal 1° gennaio 2023, `ai_totale` tutti i modelli di qualsiasi tipo (immagini, video, biologia…) dallo stesso periodo.

---

## Parte A: mettere i file su GitHub (una volta sola, 10 minuti)

1. Vai su <https://github.com/new>.
   - **Repository name:** `sputnik-dati`
   - Seleziona **Public**. Serve perché Datawrapper possa leggere il CSV, e dentro ci sono solo dati pubblici.
   - Spunta **Add a README file**, poi clicca **Create repository**.
2. Nel repository clicca **Add file → Upload files**.
   Trascina **il contenuto** della cartella `sputnik-dati` che hai scaricato: le cartelle `config`, `dati`, `script` e il file `requirements.txt`.
   Clicca **Commit changes**.
3. Il file dell'automazione va creato a mano, perché il caricamento dal browser a volte salta le cartelle che iniziano col punto:
   - Clicca **Add file → Create new file**.
   - Come nome scrivi esattamente `.github/workflows/aggiorna.yml` (le barre creano le cartelle da sole).
   - Incolla il contenuto del file `aggiorna.yml` che ti ho dato e clicca **Commit changes**.
4. Dai il permesso di scrittura all'automazione:
   **Settings → Actions → General → Workflow permissions → "Read and write permissions" → Save**.
5. Fai la prima esecuzione:
   **Actions →** (se richiesto, clicca "I understand my workflows, go ahead and enable them") **→ Aggiorna mappa Sputnik → Run workflow → Run workflow**.
   Dopo circa un minuto deve comparire il segno verde ✅. Nella cartella `dati/` trovi `mappa_sputnik.csv`.
6. Apri `dati/mappa_sputnik.csv` su GitHub, clicca il pulsante **Raw** e copia l'indirizzo. Sarà simile a:
   `https://raw.githubusercontent.com/TUO-UTENTE/sputnik-dati/main/dati/mappa_sputnik.csv`
   Questo è l'indirizzo fisso che darai a Datawrapper.

Se l'esecuzione diventa rossa ❌, clicca sull'esecuzione e poi sul passaggio "Run python script/aggiorna.py": il messaggio d'errore spiega cosa è successo.

---

## Parte B: la mappa su Datawrapper (una volta sola per ogni mappa)

Crea un account gratuito su <https://app.datawrapper.de>. Poi, per **la prima mappa (satelliti)**:

1. **Create new → Map → Choropleth map**, scegli **World** e clicca **Proceed**.
2. **Add your data:** nella scheda **Upload** scorri in fondo fino a **Link external dataset**.
   - Incolla l'indirizzo Raw del punto A6.
   - Scegli l'opzione che **serve il file direttamente**, senza copia sul server Datawrapper. Così la mappa legge il CSV aggiornato ogni volta che qualcuno la apre e non devi ripubblicarla. L'altra opzione smette di aggiornarsi dopo 30 giorni.
   - Clicca **Connect**.
3. **Match:** come colonna di collegamento scegli `iso3` e come chiave della mappa **ISO-Code (3 letters)**. Come valore da colorare scegli `sat_esclusi_mega`.
4. **Visualize → Refine:**
   - **Colors:** palette sequenziale blu, **Type: Steps**, **Custom** con soglie `1, 10, 50, 200, 1000`. Colore per i valori zero o mancanti: grigio chiaro.
   - **Legend:** orizzontale, in alto.
   - **Projection:** Equal Earth o Robinson.
   - **Tooltip:** clicca **Customize tooltips** e incolla:
     - Titolo: `{{ paese }}`
     - Testo:
       ```
       🛰️ <b>{{ sat_attivi }}</b> satelliti attivi<br>
       di cui {{ sat_megacostellazioni }} in mega-costellazioni (Starlink, Kuiper…)<br>
       🤖 <b>{{ llm_totale }}</b> LLM dal 2023 ({{ llm_12_mesi }} negli ultimi 12 mesi), {{ ai_totale }} modelli AI in totale<br>
       Ultimo: {{ llm_ultimo_modello }} ({{ llm_ultimo_org }}, {{ llm_ultimo_data }})<br>
       <i>{{ nota_settimana }}</i>
       ```
5. **Annotate:**
   - Titolo: "Chi possiede l'orbita"
   - Descrizione: "Satelliti attivi per nazione, escluse le mega-costellazioni. Passa il dito o il mouse su un Paese."
   - Fonte: "CelesTrak SATCAT, Epoch AI". In fondo puoi aggiungere i dati sovranazionali (ESA, EUMETSAT) che trovi in `dati/sovranazionale.csv`.
6. **Publish & Embed → Publish.**

Per **la seconda mappa (LLM)** apri la prima mappa e usa **Duplicate**. Poi cambia:
- il valore da colorare in `llm_totale`;
- la palette in viola, con soglie `1, 5, 20, 100, 500`;
- il titolo, per esempio "Chi costruisce l'intelligenza".

---

## Parte C: inserire la mappa in Substack

1. In Datawrapper, nella scheda **Publish & Embed**, sotto **Share & Embed** scegli **Visualization only** e copia il link (tipo `https://datawrapper.dwcdn.net/AbCdE/1/`).
2. Nella bozza su Substack, incolla il link su una riga vuota. La mappa interattiva compare da sola.
3. Sul sito e nell'app Substack la mappa è interattiva. **Nella mail diventa un'immagine statica**: aggiungi sotto una riga tipo "👉 Apri la mappa interattiva".

Le mappe restano le stesse per sempre: puoi riusare lo stesso link in ogni puntata, e mostrerà sempre i dati più recenti.

---

## La routine settimanale (2 minuti)

1. Lunedì mattina GitHub aggiorna i numeri da solo. Non devi fare niente.
2. Se vuoi aggiungere un commento: su GitHub apri `dati/note.csv` e clicca la matita ✏️. Scrivi una riga per Paese, per esempio:
   ```
   iso3,nota
   ITA,"Lanciato il primo satellite IRIDE di seconda generazione"
   CHN,"Qianfan supera quota 100 satelliti"
   ```
   Poi clicca **Commit changes**. La modifica rilancia l'aggiornamento e dopo circa un minuto la nota compare nel tooltip.
3. Se esce una notizia importante a metà settimana: **Actions → Aggiorna mappa Sputnik → Run workflow**.

Per "I dati della settimana" ti servono anche questi file:
- `dati/storico.csv`: l'andamento settimana per settimana di ogni Paese.
- La colonna `sat_var_settimana`: quanti satelliti ha guadagnato o perso ogni Paese rispetto alla settimana prima.

## Manutenzione occasionale

A volte l'esecuzione su GitHub mostra un avviso **ATTENZIONE** nel log. Succede quando CelesTrak introduce un nuovo codice proprietario o Epoch scrive un Paese in modo diverso. Per sistemarlo:
- aggiungi una riga in `config/codici_proprietari.csv`, per esempio `NUOVO,ITA,descrizione`;
- oppure aggiungi una riga in `config/paesi_epoch.csv`.

Con `SOVRA` nella colonna `iso3` il valore viene contato a parte come dato sovranazionale invece che assegnato a un Paese.

**Scelte di conteggio da sapere:**
- Gli operatori commerciali sono attribuiti al Paese della sede: Eutelsat → Francia, SES → Lussemburgo, Intelsat → USA, Inmarsat → Regno Unito.
- Hong Kong è attribuito alla Cina.
- I modelli sviluppati da organizzazioni di più Paesi contano per ciascuno di quei Paesi.
- Puoi cambiare tutte queste scelte nei file della cartella `config`.
