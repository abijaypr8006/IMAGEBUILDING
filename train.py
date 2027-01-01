"""Fit smoothed log-lift weights from short captions to long-caption cue labels."""
from collections import Counter
import csv
import hashlib
import json
import math
import io
import sys

from scene import MODEL, PHOTO_MODEL, ANCHORS, PHOTO_ANCHORS, tokens, suggest
from setup_model import DATA, PHOTOS, fetch


def video_rows():
    with fetch(*DATA).open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            yield row['short_caption'], row['long_caption']


def image_rows():
    try:
        import pyarrow as pa
    except ImportError:
        raise SystemExit('Image retraining only requires pyarrow. Run python -m pip install pyarrow')
    with io.BufferedReader(pa.input_stream(str(fetch(*PHOTOS)),compression='zstd')) as f:
        for line in f:
            row = json.loads(line)
            yield row.get('title') or '', ' '.join(row.get('keywords') or [])


def train(photo=False):
    anchors = PHOTO_ANCHORS if photo else ANCHORS
    path = PHOTO_MODEL if photo else MODEL
    counts, labels = Counter(), Counter()
    joint = {tag:Counter() for tag in anchors}
    seen, holdout = set(), []
    rows = n = 0
    for brief, description in (image_rows() if photo else video_rows()):
        rows += 1
        short = brief.strip().lower()
        if not short or short in seen or not description.strip():
            continue
        seen.add(short)
        target = tokens(description)
        active = {tag for tag, terms in anchors.items() if terms & target}
        if hashlib.sha256(short.encode()).digest()[0] < 13:
            holdout.append((short,active))
            continue
        n += 1
        words = tokens(short)
        counts.update(words)
        labels.update(active)
        for tag in active:
            joint[tag].update(words)
    model = {}
    for tag in anchors:
        prior = (labels[tag]+1)/(n+2)
        model[tag] = {}
        for term,num in joint[tag].items():
            score = math.log((num+32*prior)/(counts[term]+32)/prior)
            if num>=12 and counts[term]>=24 and score>.55:
                model[tag][term] = round(score,3)
    metrics = dict(source_rows=rows,train=n,validation=len(holdout))
    for name,params in [('anchors',{k:{} for k in anchors}),('combined',model)]:
        tp = guesses = gold = 0
        for short,active in holdout:
            pred = set(suggest(short,params,photo))
            tp += len(pred & active)
            guesses += len(pred)
            gold += len(active)
        metrics[name] = dict(precision=round(tp/max(1,guesses),4),
                             recall=round(tp/max(1,gold),4),micro_f1=round(2*tp/max(1,guesses+gold),4))
    print(metrics)
    path.write_text(json.dumps(dict(metrics=metrics,weights=model),sort_keys=True,indent=2)+'\n',encoding='utf8')


if __name__ == '__main__':
    train('--image' in sys.argv)
