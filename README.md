# Bioinformatics Final Project

**Taxonomer** is a lightweight search engine for taxonomic data. It lets you query scientific names using three match modes (starts with, contains, ends with), with optional filters for rank and kingdom. Built as a final project for the bioinformatics course.

---

## Stack

- **FastAPI** (REST backend)
- **SQLModel** on SQLite (data layer)
- **Dash** (interactive frontend)
- **dash-bootstrap-components** (UI styling)

---

## Project structure

```
Bioinformatics-Final-Project/
├── README.md
├── requirements.txt
├── run.sh                     Convenience runner (seeds + launches both services)
├── app/                       FastAPI backend
│   ├── __init__.py
│   ├── main.py                Endpoints: /search, /taxon/{id}, /stats, /ranks
│   ├── models.py              SQLModel Taxon definition
│   ├── database.py            Engine + session setup
│   └── seed.py                Load CSV into the DB
├── dashboard/                 Dash frontend
│   ├── __init__.py
│   └── app.py
└── data/
    └── taxa_seed.csv          ~100 taxa spanning all kingdoms and ranks
```

---

## Setup

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate         # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the database
python -m app.seed
```

You should see `Loaded N taxa into the database.` A `taxa.db` SQLite file will appear in the project root.

---

## Run

**One command:**
```bash
bash run.sh
```

This seeds the DB, starts the API on port 8000, and launches the dashboard on port 8050. Ctrl+C stops both.

**Or run services separately:**
```bash
# Terminal 1
uvicorn app.main:app --reload

# Terminal 2
python dashboard/app.py
```

Then open:
- Dashboard: http://localhost:8050
- API docs (Swagger UI): http://localhost:8000/docs

---

## API reference

### `GET /search`
Case-insensitive search on scientific name.

| Param     | Type     | Required | Default   | Description                                    |
|-----------|----------|----------|-----------|------------------------------------------------|
| `q`       | string   | yes      | -         | Search term                                    |
| `mode`    | string   | no       | `contains`| One of `startswith`, `contains`, `endswith`    |
| `rank`    | string   | no       | -         | Filter by rank (kingdom, phylum, ... species)  |
| `kingdom` | string   | no       | -         | Filter by kingdom name                         |
| `limit`   | int      | no       | `50`      | Max results (1 to 500)                         |

### `GET /taxon/{id}`
Fetch a single taxon by database ID.

### `GET /stats`
Returns total count, count by rank, and count by kingdom.

### `GET /ranks`
Returns the distinct list of ranks in the database.

---

## Example queries

Via the dashboard or direct API calls:

```bash
# All species containing "sapiens"
curl "http://localhost:8000/search?q=sapiens&mode=contains"

# Genera starting with "Sac"
curl "http://localhost:8000/search?q=Sac&mode=startswith&rank=genus"

# Species ending with "coli"
curl "http://localhost:8000/search?q=coli&mode=endswith&rank=species"

# All fungi
curl "http://localhost:8000/search?q=a&mode=contains&kingdom=Fungi&limit=100"

# Database overview
curl "http://localhost:8000/stats"
```

---

## Data model

Each row in the `taxon` table represents a single taxonomic entry:

| Column            | Description                                    |
|-------------------|------------------------------------------------|
| `id`              | Primary key                                    |
| `scientific_name` | Binomial or taxon name (indexed)               |
| `common_name`     | Everyday name, if available                    |
| `rank`            | kingdom, phylum, class, order, family, genus, species |
| `kingdom`         | Kingdom this taxon belongs to (indexed)        |
| `phylum`          | Phylum                                         |
| `parent_name`     | Parent taxon name for quick context            |
| `ncbi_taxid`      | NCBI taxonomy ID if known                      |

The seed CSV (`data/taxa_seed.csv`) is the easiest place to add more taxa. After editing, re-run `python -m app.seed`.

---

## Extending the dataset

The seed file deliberately keeps things small (~100 entries) so the project runs fast out of the box. To load the full NCBI taxonomy or a larger subset:

1. Download `taxdump.tar.gz` from NCBI: https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/
2. Parse `names.dmp` and `nodes.dmp` into the same columns as `taxa_seed.csv`
3. Append to the CSV and re-seed, or write a custom loader against `app/models.py`

---

## Notes

- The SQLite file (`taxa.db`) is recreated on every seed run. If you want to preserve a modified database, remove the `drop_all` call in `app/seed.py`.
- CORS is wide open (`allow_origins=["*"]`). Fine for a class project running locally. Tighten it if you ever deploy publicly.
- `check_same_thread=False` is set on the SQLite connection because the API's request handlers may run on different threads.

---

## License

MIT
