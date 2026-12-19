import io
from datetime import datetime
from zoneinfo import ZoneInfo
import duckdb
import pandas as pd
import requests

URLS = {
    "civieres": "https://www.msss.gouv.qc.ca/professionnels/statistiques/documents/urgences/Releve_horaire_urgences_7jours.csv",
    "personnes": "https://www.msss.gouv.qc.ca/professionnels/statistiques/documents/urgences/Releve_horaire_urgences_7jours_nbpers.csv",
}

DB_PATH = "data/urgences.duckdb"


def fetch_csv(url: str) -> pd.DataFrame:
    headers = {"User-Agent": "Mozilla/5.0 (UrgencesQuebecPortfolioBot/1.0)"}
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()

    # Le MSSS utilise souvent l'encodage latin-1 ou utf-8 et le séparateur ';' ou ','
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            text = resp.content.decode(encoding)
            df = pd.read_csv(io.StringIO(text), sep=None, engine="python")
            if df.shape[1] > 1:
                return df
        except Exception:
            continue
    raise ValueError(f"Impossible de parser le CSV depuis {url}")


def main():
    os.makedirs("data", exist_ok=True)
    con = duckdb.connect(DB_PATH)
    now_qc = datetime.now(ZoneInfo("America/Toronto")).replace(
        minute=0, second=0, microsecond=0
    )

    for table_name, url in URLS.items():
        df = fetch_csv(url)
        # Nettoyage des noms de colonnes
        df.columns = [c.strip() for c in df.columns]
        df["heure_collecte_qc"] = now_qc.isoformat()

        # Création de la table si inexistante, sinon ajout des nouvelles lignes
        con.execute(
            f"CREATE TABLE IF NOT EXISTS {table_name} AS SELECT * FROM df LIMIT 0"
        )
        con.execute(f"INSERT INTO {table_name} SELECT * FROM df")

        total = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        print(f"[{now_qc}] {table_name} : +{len(df)} lignes (Total : {total})")

    con.close()


if __name__ == "__main__":
    import os

    main()
