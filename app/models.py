"""
Data model for a single taxonomic entry.

Kept intentionally flat (no self-referential parent tree) because the
search use case is name lookup, not tree traversal. A `parent_name` field
gives enough context for the UI without a join.
"""
from typing import Optional
from sqlmodel import SQLModel, Field


class TaxonBase(SQLModel):
    scientific_name: str = Field(index=True, description="Binomial or taxon name")
    common_name: Optional[str] = Field(default=None, description="Everyday name, if any")
    rank: str = Field(index=True, description="kingdom, phylum, class, order, family, genus, or species")
    kingdom: Optional[str] = Field(default=None, index=True)
    phylum: Optional[str] = Field(default=None)
    parent_name: Optional[str] = Field(default=None, description="Parent taxon name for context")
    ncbi_taxid: Optional[int] = Field(default=None, index=True, description="NCBI taxonomy ID if known")


class Taxon(TaxonBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


class TaxonRead(TaxonBase):
    """Serialized taxon for API responses."""
    id: int
