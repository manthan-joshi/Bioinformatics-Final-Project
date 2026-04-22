"""
Taxonomer API.

FastAPI service exposing taxonomic search with three query modes
(startswith, contains, endswith), optional rank filter, and detail lookup.
"""
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlmodel import Session, select

from app.database import engine, get_session, init_db
from app.models import Taxon, TaxonRead

app = FastAPI(
    title="Taxonomer API",
    description="A search engine for taxonomic data. Query by starts with, contains, or ends with.",
    version="1.0.0",
)

# CORS is wide open here because this is meant for a local Dash front-end and
# occasional scripted access. Tighten allow_origins if you ever deploy publicly.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/", tags=["meta"])
def root():
    """Service manifest. Hit /docs for full interactive docs."""
    return {
        "service": "Taxonomer API",
        "version": app.version,
        "endpoints": ["/search", "/taxon/{id}", "/stats", "/ranks", "/docs"],
    }


@app.get("/search", response_model=List[TaxonRead], tags=["search"])
def search(
    q: str = Query(..., min_length=1, description="Search term"),
    mode: str = Query(
        "contains",
        pattern="^(startswith|contains|endswith)$",
        description="Match mode: startswith, contains, or endswith",
    ),
    rank: Optional[str] = Query(None, description="Filter by taxonomic rank"),
    kingdom: Optional[str] = Query(None, description="Filter by kingdom"),
    limit: int = Query(50, ge=1, le=500, description="Max results"),
    session: Session = Depends(get_session),
):
    """
    Case-insensitive search on `scientific_name`.

    Examples
    --------
    - /search?q=sapiens&mode=contains            -> matches "Homo sapiens"
    - /search?q=Sac&mode=startswith              -> matches "Saccharomyces ..."
    - /search?q=coli&mode=endswith               -> matches "Escherichia coli"
    - /search?q=a&mode=contains&rank=species     -> all species with 'a' in the name
    """
    q_lower = q.lower()
    if mode == "startswith":
        pattern = f"{q_lower}%"
    elif mode == "endswith":
        pattern = f"%{q_lower}"
    else:  # contains
        pattern = f"%{q_lower}%"

    statement = select(Taxon).where(func.lower(Taxon.scientific_name).like(pattern))
    if rank:
        statement = statement.where(Taxon.rank == rank.lower())
    if kingdom:
        statement = statement.where(func.lower(Taxon.kingdom) == kingdom.lower())

    statement = statement.order_by(Taxon.scientific_name).limit(limit)
    return session.exec(statement).all()


@app.get("/taxon/{taxon_id}", response_model=TaxonRead, tags=["search"])
def get_taxon(taxon_id: int, session: Session = Depends(get_session)):
    taxon = session.get(Taxon, taxon_id)
    if not taxon:
        raise HTTPException(status_code=404, detail=f"No taxon with id {taxon_id}")
    return taxon


@app.get("/stats", tags=["meta"])
def stats(session: Session = Depends(get_session)):
    """Database counts overall and broken down by rank and kingdom."""
    total = session.exec(select(func.count(Taxon.id))).one()

    by_rank = dict(
        session.exec(
            select(Taxon.rank, func.count(Taxon.id)).group_by(Taxon.rank)
        ).all()
    )
    by_kingdom = dict(
        session.exec(
            select(Taxon.kingdom, func.count(Taxon.id))
            .where(Taxon.kingdom.is_not(None))
            .group_by(Taxon.kingdom)
        ).all()
    )
    return {"total": total, "by_rank": by_rank, "by_kingdom": by_kingdom}


@app.get("/ranks", tags=["meta"])
def list_ranks(session: Session = Depends(get_session)):
    """Distinct ranks present in the DB. Useful for populating UI filters."""
    rows = session.exec(select(Taxon.rank).distinct()).all()
    return sorted(r for r in rows if r)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
