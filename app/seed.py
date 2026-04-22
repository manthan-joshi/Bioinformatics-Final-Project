"""
Seed the database from data/taxa_seed.csv.

Idempotent: drops and recreates the Taxon table before loading, so running
it multiple times is safe. Run before starting the API the first time, or
any time you edit the CSV.
"""
import csv
from pathlib import Path
from sqlmodel import Session, SQLModel

from app.database import engine
from app.models import Taxon


SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "taxa_seed.csv"


def _coerce_taxid(raw: str):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _clean(val: str):
    val = (val or "").strip()
    return val or None


def seed() -> int:
    """Rebuild the Taxon table from the CSV. Returns the number of rows loaded."""
    # Drop + recreate keeps things simple for a class project. Don't do this in prod.
    SQLModel.metadata.drop_all(engine, tables=[Taxon.__table__])
    SQLModel.metadata.create_all(engine, tables=[Taxon.__table__])

    if not SEED_PATH.exists():
        raise FileNotFoundError(f"Seed file missing: {SEED_PATH}")

    with SEED_PATH.open() as f, Session(engine) as session:
        reader = csv.DictReader(f)
        loaded = 0
        for row in reader:
            taxon = Taxon(
                scientific_name=row["scientific_name"].strip(),
                common_name=_clean(row.get("common_name", "")),
                rank=row["rank"].strip().lower(),
                kingdom=_clean(row.get("kingdom", "")),
                phylum=_clean(row.get("phylum", "")),
                parent_name=_clean(row.get("parent_name", "")),
                ncbi_taxid=_coerce_taxid(row.get("ncbi_taxid", "")),
            )
            session.add(taxon)
            loaded += 1
        session.commit()
    return loaded


if __name__ == "__main__":
    n = seed()
    print(f"Loaded {n} taxa into the database.")
