"""Arborist hazard memos: the label round trip.

    python run.py seed                 # voice memos from data/walk.csv; WhisperX transcripts + suggested defects on insert
    python run.py export --round 1     # write labels/round-1.xlsx for the reviewer (memo text + suggestions)
    python run.py review --round 1     # stand-in for the reviewer: fill the sheet in Excel (here with openpyxl)
    python run.py import --round 1     # load the edited sheet back, validate with TreeLabel, write labels on the memos
    python run.py diff                 # what each label round changed, from the table's versions
    python run.py report               # work orders, high-risk trees, unlabeled memos

Every command takes --dir (default `arbor`), which may also be a hosted path such as `pxt://<your-org>:<your-db>/arbor`.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
from pathlib import Path

import pydantic

import pixeltable as pxt
from app import LabelRows, Memos, TableModel, TreeLabel, trees_at_risk, unlabeled, work_orders

ROOT = Path(__file__).parent
DATA = ROOT / 'data'
LABELS = ROOT / 'labels'
LABEL_COLS = ['round', 'memo_id', 'tree_tag', 'species', 'defects', 'risk', 'action', 'reviewer']
SHEET_COLS = ['round', 'memo_id', 'tree_tag', 'memo_text', 'suggested_defects',
              'species', 'defects', 'risk', 'action', 'reviewer']


def sheet_path(n: int) -> Path:
    return LABELS / f'round-{n}.xlsx'


def cmd_seed(args: argparse.Namespace) -> None:
    with open(DATA / 'walk.csv', newline='') as f:
        rows = [
            {**r, 'recorded_at': dt.datetime.fromisoformat(r['recorded_at']), 'audio': str(ROOT / r['audio'])}
            for r in csv.DictReader(f)
        ]
    s = Memos.insert(rows, if_exists='ignore')
    print(f'memos: inserted {s.row_count_stats.inserted_rows}, skipped {s.row_count_stats.skipped_rows}, '
          f'errors {s.num_excs}')
    for r in Memos.select(Memos.memo_id, Memos.text, Memos.suggested_defects).order_by(Memos.memo_id).collect():
        print(f"  {r['memo_id']}  {r['suggested_defects']}  {r['text'][:90]}")


def cmd_export(args: argparse.Namespace) -> None:
    """Export: one sheet row per memo, prefilled with the current label (round 2+ edits the previous answers)."""
    LABELS.mkdir(exist_ok=True)
    q = Memos.select(
        memo_id=Memos.memo_id, tree_tag=Memos.tree_tag, memo_text=Memos.text,
        suggested=Memos.suggested_defects, label=Memos.label,
    ).order_by(Memos.memo_id)
    df = q.collect().to_pandas()
    df.insert(0, 'round', args.round)
    df['suggested_defects'] = df.pop('suggested').map(', '.join)
    lab = df.pop('label')
    for k in ('species', 'risk', 'action', 'reviewer'):
        df[k] = lab.map(lambda v, k=k: v.get(k) if isinstance(v, dict) else None)
    df['defects'] = lab.map(lambda v: ', '.join(v['defects']) if isinstance(v, dict) else None)
    df[SHEET_COLS].to_excel(sheet_path(args.round), index=False, sheet_name='labels')
    print(f'wrote {sheet_path(args.round).relative_to(ROOT)} ({len(df)} rows)')


# What the reviewer types, per round; in real life this is a person in Excel or Google Sheets.
REVIEW = {
    1: {
        'M001': ('big leaf maple', 'cavity, dead limb', 'moderate', 'prune', 'jr'),
        'M002': ('douglas fir', 'root damage', 'low', 'monitor', 'jr'),
        'M003': ('lombardy poplar', 'included bark, crack, lean', 'high', 'remove', 'jr'),
        'M004': ('red oak', 'dead limb', 'low', 'none', 'jr'),
    },
    2: {
        # second opinion: the maple's cavity is deeper than it sounded, and a typo that TreeLabel rejects
        'M001': ('big leaf maple', 'cavity, dead limb, decay', 'high', 'remove', 'mk'),
        'M004': ('red oak', 'dead limb', 'lowish', 'prune', 'mk'),
    },
}


def cmd_review(args: argparse.Namespace) -> None:
    from openpyxl import load_workbook

    wb = load_workbook(sheet_path(args.round))
    ws = wb['labels']
    head = [c.value for c in ws[1]]
    edits = REVIEW.get(args.round, {})
    for row in ws.iter_rows(min_row=2):
        memo_id = row[head.index('memo_id')].value
        if memo_id in edits:
            for k, v in zip(('species', 'defects', 'risk', 'action', 'reviewer'), edits[memo_id]):
                row[head.index(k)].value = v
    wb.save(sheet_path(args.round))
    print(f'reviewer edited {len(edits)} rows of {sheet_path(args.round).relative_to(ROOT)}')


def cmd_import(args: argparse.Namespace) -> None:
    path = str(sheet_path(args.round))
    # 1) the sheet as it came back, as its own table; column types are inferred from the workbook
    raw_name = f'{args.dir}/sheet_round_{args.round}'
    existing = {p.rsplit('/', 1)[-1] for p in pxt.list_tables(args.dir)}
    if raw_name.rsplit('/', 1)[-1] not in existing:
        raw = pxt.io.import_excel(raw_name, path, primary_key=['round', 'memo_id'], sheet_name='labels')
        print(f'import_excel -> {raw_name}: {raw.count()} rows')
    # 2) the label columns into the declared table; read_excel options pass through insert()
    s = LabelRows.insert(
        path, source_format='excel', sheet_name='labels', usecols=LABEL_COLS, if_exists='ignore'
    )
    print(f'label_rows: inserted {s.row_count_stats.inserted_rows}, skipped {s.row_count_stats.skipped_rows}')
    # 3) validate each answered row with TreeLabel and write the labels that changed onto the memos
    current = {r['memo_id']: r['label'] for r in Memos.select(Memos.memo_id, Memos.label).collect()}
    rows = LabelRows.where((LabelRows.round == args.round) & (LabelRows.risk != None)).collect()
    updates, rejected = [], []
    for r in rows:
        try:
            label = TreeLabel(
                species=r['species'], defects=[d.strip() for d in (r['defects'] or '').split(',') if d.strip()],
                risk=r['risk'], action=r['action'], reviewer=r['reviewer'],
            )
        except pydantic.ValidationError as e:
            err = e.errors()[0]
            rejected.append(f"{r['memo_id']} {err['loc'][0]}={err['input']!r}: {err['msg']}")
            continue
        if label.model_dump() != current.get(r['memo_id']):
            updates.append({'memo_id': r['memo_id'], 'label': label.model_dump(), 'label_round': args.round})
    if updates:
        u = Memos.batch_update(updates)
        print(f'memos: {u.num_rows} labels written from round {args.round}')
    else:
        print(f'memos: no label changes in round {args.round}')
    for msg in rejected:
        print(f'  rejected {msg}')


def cmd_diff(args: argparse.Namespace) -> None:
    t = pxt.get_table(f'{args.dir}/memos')
    hist = t.history()
    print(hist.to_string(index=False) if hasattr(hist, 'to_string') else hist)
    cur = t.get_metadata()['version']
    rounds = sorted({r['label_round'] for r in t.select(t.label_round).collect() if r['label_round']})
    prev = None
    for v in range(cur + 1):
        snap = pxt.get_table(f'{args.dir}/memos:{v}')
        labels = {r['memo_id']: r['label'] for r in snap.select(snap.memo_id, snap.label).collect()}
        if prev is not None and labels != prev:
            for k in sorted(labels):
                a, b = (prev.get(k) or {}), (labels[k] or {})
                if a != b:
                    changed = {f: (a.get(f), b.get(f)) for f in ('risk', 'action', 'defects', 'reviewer') if a.get(f) != b.get(f)}
                    print(f'v{v}: {k} {changed}')
        prev = labels
    print(f'label rounds applied: {rounds}; current version {cur}')


def cmd_report(args: argparse.Namespace) -> None:
    print('work orders:')
    for r in pxt.eval_udf(work_orders):
        print(f"  {r['tree_tag']} {r['street']}: {r['risk']} -> {r['action']} ({r['species']})")
    print('high risk:', [r['tree_tag'] for r in pxt.eval_udf(trees_at_risk, 'high')])
    print('unlabeled:', [r['memo_id'] for r in pxt.eval_udf(unlabeled)])
    labeled = Memos.where(Memos.label != None).select(Memos.label).collect()
    models = [TreeLabel.model_validate(r['label']) for r in labeled]
    print(f'{len(models)} labels validate as TreeLabel; species: {sorted({m.species for m in models})}')


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['seed', 'export', 'review', 'import', 'diff', 'report'])
    ap.add_argument('--dir', default='arbor')
    ap.add_argument('--round', type=int, default=1)
    args = ap.parse_args()
    TableModel.bind_all(args.dir)
    {'seed': cmd_seed, 'export': cmd_export, 'review': cmd_review, 'import': cmd_import,
     'diff': cmd_diff, 'report': cmd_report}[args.cmd](args)


if __name__ == '__main__':
    main()
