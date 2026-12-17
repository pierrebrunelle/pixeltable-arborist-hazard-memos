"""Arborist hazard memos: voice memos -> WhisperX transcripts -> Excel label sheet -> re-import -> version diff.

Tables are declared here; `pxt schema update app.py arbor` creates them. `run.py` drives the round trip.
"""

from typing import Literal

import pydantic

import pixeltable as pxt
import pixeltable.functions as pxtf
from udfs import suggest_defects

TableModel = pxt.model_base()

RISKS = ('low', 'moderate', 'high')
ACTIONS = ('none', 'monitor', 'prune', 'remove')


class TreeLabel(pydantic.BaseModel):
    """One reviewer's label for a tree, as typed Json on the memo row."""

    species: str
    defects: list[str]
    risk: Literal['low', 'moderate', 'high']
    action: Literal['none', 'monitor', 'prune', 'remove']
    reviewer: str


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


class LabelRows(TableModel, name='label_rows'):
    """Every row of every label sheet that came back, as loaded from the .xlsx file (one row per memo per round)."""

    round = pxt.Column(type=pxt.Int, primary_key=True)
    memo_id = pxt.Column(type=pxt.String, primary_key=True)
    tree_tag: pxt.String
    species: pxt.String | None
    defects: pxt.String | None
    risk: pxt.String | None
    action: pxt.String | None
    reviewer: pxt.String | None


@pxt.query
def unlabeled():
    """Memos the reviewers have not labeled yet."""
    return Memos.where(Memos.label == None).select(Memos.memo_id, Memos.tree_tag, Memos.text).order_by(Memos.memo_id)


@pxt.query
def work_orders():
    """Labeled trees that need crew work (moderate or high risk, action other than none), highest risk first."""
    return (
        Memos.where(Memos.risk.isin(['moderate', 'high']) & (Memos.action != 'none'))
        .select(Memos.tree_tag, Memos.street, Memos.risk, Memos.action, species=Memos.label.species)
        .order_by(Memos.risk, Memos.tree_tag)
    )


@pxt.query
def trees_at_risk(risk: str):
    """Trees whose current label has the given risk level."""
    return Memos.where(Memos.risk == risk).select(Memos.tree_tag, Memos.street, Memos.action).order_by(Memos.tree_tag)
