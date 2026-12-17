<!-- pixeltable-example-app: 20261217-arborist-hazard-memos -->
# arborist hazard memos labeling round-trip built with Pixeltable

![arborist hazard memos labeling round-trip built with Pixeltable](.github/social-preview.png)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/pierrebrunelle/pixeltable-arborist-hazard-memos?quickstart=1)
[![Built with Pixeltable](https://img.shields.io/badge/built%20with-Pixeltable-5b4bff)](https://pixeltable.com)
[![PyPI - pixeltable](https://img.shields.io/pypi/v/pixeltable?label=pixeltable)](https://pypi.org/project/pixeltable/)
[![GitHub stars](https://img.shields.io/github/stars/pixeltable/pixeltable?style=social)](https://github.com/pixeltable/pixeltable)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

An arborist walks a street and records one short voice memo per tree. Pixeltable stores each memo as an Audio column and transcribes it with WhisperX in a computed column; the memo text is joined from the transcript segments with string.join, and a small UDF suggests the defects the memo mentions (cavity, dead limb, crack, lean, ...). run.py exports the memos to an .xlsx label sheet, a reviewer fills in species, defects, risk and action in Excel, and the edited sheet comes back two ways: pxt.io.import_excel keeps each returned sheet as its own table with inferred types, and insert(path, source_format='excel', usecols=...) loads the label columns into a declared label_rows table. Each answered row is validated with the TreeLabel Pydantic model (a typo like 'lowish' is rejected with the model's message) and written onto the memo as a typed pxt.Json[TreeLabel] column with batch_update; risk, action and the defect count are computed columns on that Json. A second review round changes one tree, and run.py diff walks the memo table's versions (history() and memos:N) to show exactly which labels each round changed. The same app.py and run.py run against a local database and a Pixeltable Cloud database.

[Pixeltable](https://pixeltable.com) is open-source, Python-native **multimodal AI data infrastructure**: tables, incremental computed columns, UDFs, indexes and serving in one library, running locally or on Pixeltable Cloud.

> ⭐ **Like this example?** Star [pixeltable/pixeltable](https://github.com/pixeltable/pixeltable) on GitHub. It helps other developers find it.

## What this example shows

- **Incremental computed columns** powered by plain Python UDFs (`@pxt.udf`)
- **Multimodal media columns** with configurable media destinations
- **Versioning**: table history, snapshots and revert for an auditable trail
- **Importable UDF module**: UDFs live in `udfs.py`; tables and queries live in `app.py` (Pixeltable resolves UDFs by module path)
- **`pixeltable.toml`** declares a local database and a **Pixeltable Cloud** database, so the same code deploys with `pxt db update`



## What's inside

| File | What it is |
|------|------------|
| `.devcontainer/devcontainer.json` | GitHub Codespaces / Dev Container config: Python 3.12, installs `requirements.txt` |
| `.github/social-preview.png` | Social preview image (1280x640) |
| `CITATION.cff` | Citation metadata (authors, license, release date, keywords) |
| `app.py` | Tables declared as Python classes and `@pxt.query` functions |
| `data/memos/T-1042.mp3` | Sample data |
| `data/memos/T-1043.mp3` | Sample data |
| `data/memos/T-1051.mp3` | Sample data |
| `data/memos/T-1052.mp3` | Sample data |
| `data/walk.csv` | Sample data |
| `make_audio.py` | Generate the demo voice memos once (OpenAI TTS, 4 calls; skipped when the files exist) |
| `pixeltable.toml` | Project config: the local database plus a Pixeltable Cloud database (sizing, deploy excludes) |
| `run.py` | Arborist hazard memos: the label round trip |
| `udfs.py` | Pixeltable UDFs (`@pxt.udf`) in their own importable module, imported by `app.py` |
| `requirements.txt` / `pyproject.toml` | Dependencies (`pixeltable>=0.7.27`) |

**Tables**

| Table | Stored columns | Computed columns |
|-------|---------|------------------|
| `TreeLabel` | `species`, `defects`, `risk`, `action`, `reviewer` | - |
| `memos` | `memo_id`, `tree_tag`, `street`, `recorded_at`, `audio`, `label`, `label_round` | `transcript`, `text`, `suggested_defects`, `defect_count` |
| `label_rows` | `round`, `memo_id`, `tree_tag`, `species`, `defects`, `risk`, `action`, `reviewer` | - |

## Run in your browser (GitHub Codespaces)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/pierrebrunelle/pixeltable-arborist-hazard-memos?quickstart=1)

1. Click **Open in GitHub Codespaces** above (or [this link](https://codespaces.new/pierrebrunelle/pixeltable-arborist-hazard-memos?quickstart=1)). The dev container installs Python 3.12 and `pixeltable>=0.7.27` from `requirements.txt`.
2. In the codespace terminal, create the tables, seed them and run the app:

   ```bash
   pxt schema update app.py arbor
   python make_audio.py                    # optional: the four demo memos are already in data/ (regenerating needs OPENAI_API_KEY)
   python run.py seed                      # insert the memos; WhisperX transcripts and suggested defects are computed on insert
   python run.py export --round 1          # labels/round-1.xlsx for the reviewer
   python run.py review --round 1          # stand-in for the reviewer editing the sheet in Excel
   python run.py import --round 1          # import_excel + insert(source_format='excel'), Pydantic validation, labels written
   python run.py export --round 2 && python run.py review --round 2 && python run.py import --round 2   # a second opinion
   python run.py diff                      # which labels each round changed, from the table versions
   python run.py report                    # work orders, high-risk trees, unlabeled memos
   pxt history arbor/memos                 # the version timeline
   ```


## Quickstart

Requires Python 3.11+ and `pixeltable>=0.7.27`.

```bash
git clone https://github.com/pierrebrunelle/pixeltable-arborist-hazard-memos.git
cd pixeltable-arborist-hazard-memos
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Create the tables in a local catalog directory named `arbor`
pxt schema update app.py arbor

python make_audio.py                    # optional: the four demo memos are already in data/ (regenerating needs OPENAI_API_KEY)
python run.py seed                      # insert the memos; WhisperX transcripts and suggested defects are computed on insert
python run.py export --round 1          # labels/round-1.xlsx for the reviewer
python run.py review --round 1          # stand-in for the reviewer editing the sheet in Excel
python run.py import --round 1          # import_excel + insert(source_format='excel'), Pydantic validation, labels written
python run.py export --round 2 && python run.py review --round 2 && python run.py import --round 2   # a second opinion
python run.py diff                      # which labels each round changed, from the table versions
python run.py report                    # work orders, high-risk trees, unlabeled memos
pxt history arbor/memos                 # the version timeline
```

## Deploy to Pixeltable Cloud

The same `app.py` runs on [Pixeltable Cloud](https://pixeltable.com). Sign in (or get a free trial database with `pxt new`), point the second database entry in `pixeltable.toml` at your own database, then deploy:

```bash
pxt login                       # or: export PIXELTABLE_API_KEY=<your-api-key>
# edit pixeltable.toml: name = 'pxt://<your-org>:<your-db>'
pxt db update pxt://<your-org>:<your-db>                 # build the image and upload the project
pxt schema update app.py pxt://<your-org>:<your-db>       # create the tables at the database root (no per-app folder)
```

Keep keys in environment variables or `pxt secret set`, never in code.

## Code walkthrough

**1. Business logic is plain Python, in `udfs.py`.** A `@pxt.udf` function can be used as a column expression. Pixeltable records UDFs by module path (`udfs.suggest_defects`), so they live in their own importable module rather than inline in the app: the daemon, serving workers and Pixeltable Cloud import it again by that path.

```python
# udfs.py
@pxt.udf
def suggest_defects(text: str) -> list[str]:
    """Pre-label for the reviewer: the defect words the memo mentions (negations like 'no visible decay' skipped)."""
    low = text.lower()
    found = []
    for name, pat in DEFECT_PATTERNS.items():
        m = re.search(pat, low)
        if m and not re.search(r'\bno (visible )?$', low[max(0, m.start() - 12) : m.start()]):
            found.append(name)
    return found
```

**2. Tables are Python classes (`app.py`).** Annotated attributes are stored columns; attributes assigned an expression are **computed columns** (`transcript`, `text`, `suggested_defects`, `defect_count`), evaluated incrementally on every insert or update and recomputed when their inputs change.

```python
# app.py
class Memos(TableModel, name='memos'):
    """One voice memo per tree from the street walk; the label comes back from the Excel sheet."""

    memo_id = pxt.Column(type=pxt.String, primary_key=True)
    tree_tag: pxt.String
    street: pxt.String
    recorded_at: pxt.Timestamp
    audio: pxt.Audio
    transcript = pxtf.whisperx.transcribe(audio, model='tiny.en', compute_type='int8')
    text = pxtf.string.strip(pxtf.string.join(' ', transcript.segments['*'].text))
    suggested_defects = suggest_defects(text)
    label: pxt.Json[TreeLabel] | None
    label_round: pxt.Int | None
    risk = label.risk
    action = label.action
    defect_count = label.defects.len()
```

**3. Queries are functions (`app.py`).** `@pxt.query` wraps a Pixeltable query so it can be called from Python or exposed as a route:

```python
# app.py
@pxt.query
def unlabeled():
    """Memos the reviewers have not labeled yet."""
    return Memos.where(Memos.label == None).select(Memos.memo_id, Memos.tree_tag, Memos.text).order_by(Memos.memo_id)
```

## Learn more

- 🌐 Website: https://pixeltable.com
- 📚 Docs: https://docs.pixeltable.com
- 💻 Source: https://github.com/pixeltable/pixeltable (⭐ star it if Pixeltable is useful to you)
- 📦 PyPI: https://pypi.org/project/pixeltable/
- 🧩 More example apps: https://pierrebrunelle.github.io/awesome-pixeltable-apps/

**[More Pixeltable example apps →](https://pierrebrunelle.github.io/awesome-pixeltable-apps/)**

---

<sub>Built as part of a daily series of Pixeltable example apps · Pixeltable 0.7.27 · Python, incremental computed columns · Licensed under Apache-2.0.</sub>
