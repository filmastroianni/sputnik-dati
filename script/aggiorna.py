"""
Segnali dallo Sputnik - aggiornamento settimanale della mappa
"LLM rilevanti e satelliti attivi per nazione".

Scarica:
  - CelesTrak SATCAT (satelliti)  -> https://celestrak.org/pub/satcat.csv
  - Epoch AI, tutti i modelli     -> https://epoch.ai/data/all_ai_models.csv
e genera dati/mappa_sputnik.csv, pronto per Datawrapper,
e dati/nuovi_modelli.csv con i modelli usciti negli ultimi 7 giorni
(base per la rubrica "Nuovi modelli della settimana").

Uso:  python script/aggiorna.py
Funziona anche con file locali (per prove):
      python script/aggiorna.py --satcat satcat.csv --epoch notable.csv
"""

import argparse
import csv
import io
import sys
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CONFIG = RADICE / "config"
DATI = RADICE / "dati"
USCITA = DATI / "mappa_sputnik.csv"
STORICO = DATI / "storico.csv"
SOVRANAZIONALE = DATI / "sovranazionale.csv"
NOTE = DATI / "note.csv"
NUOVI = DATI / "nuovi_modelli.csv"

# Finestra della rubrica "Nuovi modelli della settimana"
GIORNI_NUOVI = 7

URL_SATCAT = "https://celestrak.org/pub/satcat.csv"
URL_EPOCH = "https://epoch.ai/data/all_ai_models.csv"   # tutti i modelli del database Epoch

# Da quando contare gli LLM (colonna llm_totale)
LLM_DAL = date(2023, 1, 1)

# Stati operativi CelesTrak considerati "attivi":
# + operativo, P parzialmente operativo, B backup/standby, S riserva, X missione estesa
STATI_ATTIVI = {"+", "P", "B", "S", "X"}

# Nomi che identificano le mega-costellazioni (inizio del nome dell'oggetto)
MEGA_COSTELLAZIONI = ("STARLINK", "ONEWEB", "KUIPER", "QIANFAN", "GUOWANG", "HULIANWANG", "SATNET")

COLONNE = [
    "iso3", "paese", "blocco", "ue",
    "llm_totale", "llm_12_mesi", "ai_totale", "llm_ultimo_modello", "llm_ultimo_org", "llm_ultimo_data",
    "sat_attivi", "sat_megacostellazioni", "sat_esclusi_mega", "sat_var_settimana",
    "nota_settimana", "aggiornato_al",
]


# ---------------------------------------------------------------- utilità

def scarica(url_o_file):
    """Restituisce il testo di un URL o di un file locale."""
    if url_o_file.startswith("http"):
        req = urllib.request.Request(url_o_file, headers={"User-Agent": "sputnik-dati/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read().decode("utf-8-sig")
    return Path(url_o_file).read_text(encoding="utf-8-sig")


def leggi_csv(percorso):
    if not Path(percorso).exists():
        return []
    with open(percorso, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def colonna(riga, *nomi):
    """Legge una colonna tollerando piccole differenze nel nome."""
    for n in nomi:
        if n in riga:
            return (riga[n] or "").strip()
    chiavi = {k.lower().strip(): k for k in riga}
    for n in nomi:
        k = chiavi.get(n.lower())
        if k:
            return (riga[k] or "").strip()
    return ""


def data_iso(testo):
    try:
        return datetime.strptime(testo[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


# ---------------------------------------------------------------- satelliti

def conta_satelliti(testo_satcat):
    codici = {r["codice"]: r["iso3"] for r in leggi_csv(CONFIG / "codici_proprietari.csv")}
    totali, mega = Counter(), Counter()
    sovra = Counter()
    sconosciuti = Counter()

    for r in csv.DictReader(io.StringIO(testo_satcat)):
        if colonna(r, "OBJECT_TYPE") != "PAY":
            continue
        if colonna(r, "DECAY_DATE"):
            continue
        if colonna(r, "OPS_STATUS_CODE") not in STATI_ATTIVI:
            continue
        cod = colonna(r, "OWNER", "SOURCE")
        iso = codici.get(cod)
        if iso is None:
            sconosciuti[cod] += 1
            continue
        if iso == "IGNORA":
            continue
        if iso == "SOVRA":
            sovra[cod] += 1
            continue
        totali[iso] += 1
        if colonna(r, "OBJECT_NAME").upper().startswith(MEGA_COSTELLAZIONI):
            mega[iso] += 1

    if sconosciuti:
        print("ATTENZIONE: codici proprietario CelesTrak non mappati "
              "(aggiungili in config/codici_proprietari.csv):")
        for cod, n in sconosciuti.most_common():
            print(f"   {cod}: {n} satelliti")
    return totali, mega, sovra


# ---------------------------------------------------------------- LLM

def mappa_nomi_paesi():
    """Nome del Paese come scritto da Epoch -> ISO3."""
    nomi = {}
    try:
        import pycountry
        for c in pycountry.countries:
            for attr in ("name", "official_name", "common_name"):
                v = getattr(c, attr, None)
                if v:
                    nomi[v.lower()] = c.alpha_3
    except ImportError:
        print("Nota: pycountry non installato, uso solo config/paesi_epoch.csv")
    for r in leggi_csv(CONFIG / "paesi_epoch.csv"):
        nomi[r["nome_epoch"].strip().lower()] = r["iso3"].strip()
    return nomi


def conta_llm(testo_epoch, oggi):
    nomi = mappa_nomi_paesi()
    totali, ultimi12, ai_tot = Counter(), Counter(), Counter()
    ultimo = {}
    multinazionali = 0
    non_trovati = Counter()
    soglia12 = oggi - timedelta(days=365)

    for r in csv.DictReader(io.StringIO(testo_epoch)):
        linguaggio = "language" in colonna(r, "Domain").lower()
        d = data_iso(colonna(r, "Publication date"))
        if d is None or d < LLM_DAL or d > oggi:
            continue
        paesi = set()
        for nome in colonna(r, "Country (of organization)", "Country").split(","):
            nome = nome.strip()
            if not nome:
                continue
            iso = nomi.get(nome.lower())
            if iso is None:
                non_trovati[nome] += 1
            elif iso == "SOVRA":
                multinazionali += 1
            else:
                paesi.add(iso)
        for iso in paesi:
            ai_tot[iso] += 1
        if not linguaggio:
            continue
        for iso in paesi:
            totali[iso] += 1
            if d >= soglia12:
                ultimi12[iso] += 1
            if iso not in ultimo or d > ultimo[iso][2]:
                ultimo[iso] = (colonna(r, "Model", "System"), colonna(r, "Organization"), d)

    if non_trovati:
        print("ATTENZIONE: Paesi di Epoch non riconosciuti "
              "(aggiungili in config/paesi_epoch.csv):")
        for nome, n in non_trovati.most_common():
            print(f"   {nome}: {n} modelli")
    return totali, ultimi12, ultimo, multinazionali, ai_tot


def parametri_leggibili(testo):
    """95200000000.0 -> '95,2 miliardi'."""
    try:
        n = float(testo)
    except ValueError:
        return testo
    if n >= 1e12:
        return f"{n / 1e12:.1f} mila miliardi".replace(".", ",")
    if n >= 1e9:
        return f"{n / 1e9:.1f} miliardi".replace(".", ",")
    return f"{n / 1e6:.0f} milioni"


def nuovi_modelli(testo_epoch, oggi):
    """Modelli del database Epoch pubblicati negli ultimi GIORNI_NUOVI giorni."""
    dal = oggi - timedelta(days=GIORNI_NUOVI)
    righe = []
    for r in csv.DictReader(io.StringIO(testo_epoch)):
        d = data_iso(colonna(r, "Publication date"))
        if d is None or d < dal or d > oggi:
            continue
        dominio = colonna(r, "Domain")
        link = colonna(r, "Link").split()
        righe.append({
            "data": d.isoformat(),
            "modello": colonna(r, "Model", "System"),
            "organizzazione": colonna(r, "Organization"),
            "paese": colonna(r, "Country (of organization)", "Country"),
            "linguaggio": "sì" if "language" in dominio.lower() else "no",
            "dominio": dominio,
            "accesso": colonna(r, "Model accessibility"),
            "parametri": parametri_leggibili(colonna(r, "Parameters")),
            "modello_base": colonna(r, "Base model"),
            "link_ufficiale": link[0] if link else "",
            "verificato": "",
            "note": "",
        })
    righe.sort(key=lambda x: (x["data"], x["modello"]), reverse=True)
    return righe


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--satcat", default=URL_SATCAT)
    p.add_argument("--epoch", default=URL_EPOCH)
    args = p.parse_args()
    oggi = date.today()

    print("Scarico CelesTrak SATCAT...")
    sat_tot, sat_mega, sovra = conta_satelliti(scarica(args.satcat))
    print("Scarico Epoch AI...")
    testo_epoch = scarica(args.epoch)
    llm_tot, llm_12, llm_ult, llm_multi, ai_tot = conta_llm(testo_epoch, oggi)
    nuovi = nuovi_modelli(testo_epoch, oggi)

    # Controllo di sicurezza: se un download è andato storto non sovrascrivo i dati buoni
    if sum(sat_tot.values()) < 1000 or sum(llm_tot.values()) < 10:
        sys.exit("ERRORE: dati scaricati sospetti (troppo pochi). CSV non aggiornato.")

    # Valori di almeno 6 giorni fa, per la variazione settimanale
    storico = leggi_csv(STORICO)
    date_vecchie = sorted({r["data"] for r in storico
                           if data_iso(r["data"]) and data_iso(r["data"]) <= oggi - timedelta(days=6)})
    precedente = {r["iso3"]: r for r in storico if date_vecchie and r["data"] == date_vecchie[-1]}
    note = {r["iso3"].strip(): r.get("nota", "").strip() for r in leggi_csv(NOTE)}

    righe = []
    for paese in leggi_csv(CONFIG / "paesi.csv"):
        iso = paese["iso3"]
        tot = sat_tot.get(iso, 0)
        mega = sat_mega.get(iso, 0)
        prima = precedente.get(iso, {}).get("sat_attivi", "")
        var = tot - int(prima) if prima.isdigit() else ""
        ult = llm_ult.get(iso)
        righe.append({
            **paese,
            "llm_totale": llm_tot.get(iso, 0),
            "llm_12_mesi": llm_12.get(iso, 0),
            "ai_totale": ai_tot.get(iso, 0),
            "llm_ultimo_modello": ult[0] if ult else "",
            "llm_ultimo_org": ult[1] if ult else "",
            "llm_ultimo_data": ult[2].strftime("%d/%m/%Y") if ult else "",
            "sat_attivi": tot,
            "sat_megacostellazioni": mega,
            "sat_esclusi_mega": tot - mega,
            "sat_var_settimana": var,
            "nota_settimana": note.get(iso, ""),
            "aggiornato_al": oggi.strftime("%d/%m/%Y"),
        })

    DATI.mkdir(exist_ok=True)
    with open(USCITA, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLONNE)
        w.writeheader()
        w.writerows(righe)

    # Storico (utile per i grafici di andamento); se rilancio nello stesso giorno sostituisco
    campi = ["data", "iso3", "sat_attivi", "sat_esclusi_mega", "llm_totale", "llm_12_mesi"]
    with open(STORICO, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(campi)
        for r in storico:
            if r["data"] != oggi.isoformat():
                w.writerow([r[c] for c in campi])
        for r in righe:
            if r["sat_attivi"] or r["llm_totale"]:
                w.writerow([oggi.isoformat(), r["iso3"], r["sat_attivi"], r["sat_esclusi_mega"],
                            r["llm_totale"], r["llm_12_mesi"]])

    # Satelliti di enti sovranazionali (ESA, EUMETSAT, ...) e LLM multinazionali
    with open(SOVRANAZIONALE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["voce", "valore"])
        for cod, n in sovra.most_common():
            w.writerow([f"satelliti {cod}", n])
        w.writerow(["LLM multinazionali", llm_multi])

    # Nuovi modelli della settimana (la colonna "verificato" si compila a mano)
    campi_nuovi = ["data", "modello", "organizzazione", "paese", "linguaggio", "dominio",
                   "accesso", "parametri", "modello_base", "link_ufficiale", "verificato", "note"]
    with open(NUOVI, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campi_nuovi)
        w.writeheader()
        w.writerows(nuovi)

    print(f"\nFatto: {USCITA.relative_to(RADICE)}")
    print(f"Nuovi modelli negli ultimi {GIORNI_NUOVI} giorni: {len(nuovi)} "
          f"(file {NUOVI.relative_to(RADICE)})")
    print(f"Satelliti attivi assegnati a Paesi: {sum(sat_tot.values())} "
          f"(+ {sum(sovra.values())} sovranazionali)")
    print(f"LLM rilevanti dal {LLM_DAL:%d/%m/%Y}: {sum(llm_tot.values())} attribuzioni")
    print("Top 5 satelliti:", ", ".join(f"{k} {v}" for k, v in sat_tot.most_common(5)))
    print("Top 5 LLM:", ", ".join(f"{k} {v}" for k, v in llm_tot.most_common(5)))


if __name__ == "__main__":
    main()
