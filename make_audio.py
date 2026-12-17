"""Generate the demo voice memos once (OpenAI TTS, 4 calls; skipped when the files exist).

    python make_audio.py

An arborist walks a street and records one short memo per tree. The memos go to data/memos/*.mp3
and the walk sheet (tag, street, time) to data/walk.csv.
"""
import csv
import os
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / 'data' / 'memos'

MEMOS = [
    ('T-1042', 'Alder Street', '2026-12-17T08:05:00-08:00', 'onyx',
     'Tree ten forty two, big leaf maple. There is a cavity at the base on the street side, '
     'and a dead limb hanging over the sidewalk. Recommend removing the limb this week.'),
    ('T-1043', 'Alder Street', '2026-12-17T08:12:00-08:00', 'nova',
     'Ten forty three, Douglas fir. Healthy crown, no visible decay. Some lifting of the sidewalk from roots. '
     'Monitor only.'),
    ('T-1051', 'Birch Lane', '2026-12-17T08:31:00-08:00', 'echo',
     'Ten fifty one, Lombardy poplar. Included bark at the main fork and a long crack running down the trunk. '
     'This one leans toward the house. High risk, schedule a removal.'),
    ('T-1052', 'Birch Lane', '2026-12-17T08:40:00-08:00', 'shimmer',
     'Ten fifty two, red oak. Minor deadwood in the upper crown, nothing over the road. '
     'Crown clean next season.'),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(HERE / 'data' / 'walk.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['memo_id', 'tree_tag', 'street', 'recorded_at', 'audio'])
        for i, (tag, street, at, _, _) in enumerate(MEMOS, 1):
            w.writerow([f'M{i:03d}', tag, street, at, f'data/memos/{tag}.mp3'])
    todo = [m for m in MEMOS if not (OUT / f'{m[0]}.mp3').exists()]
    if not todo:
        print('memos already present')
        return
    from openai import OpenAI

    client = OpenAI()  # reads OPENAI_API_KEY
    for tag, _, _, voice, text in todo:
        with client.audio.speech.with_streaming_response.create(
            model='gpt-4o-mini-tts', voice=voice, input=text, response_format='mp3'
        ) as r:
            r.stream_to_file(OUT / f'{tag}.mp3')
        print('wrote', tag)


if __name__ == '__main__':
    main()
