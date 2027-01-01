# BOOBS model card

## Architecture

BOOBS combines a pretrained vision-language model with two small text classifiers. Qwen3-VL-4B-Instruct uses a Q4_K_M language model and a Q8_0 vision encoder via llama.cpp. The base model is unchanged. The classifiers were trained for this project. Each classifier can suggest up to two topics based on the current written brief. With an image alone, Qwen interprets the image directly.

The video classifier selects physical considerations such as liquid motion, cloth response, reflected light or wheel contact. The photo classifier selects composition and quality checks such as architectural perspective, anatomy or product edges. The generator is instructed to use suggestions only if relevant. The output schema specifies five fields for video and two for images.

## Sources and scope

| Component | Training source | Input and weak label source |
| --- | --- | --- |
| `scene_model.json` | [RealCam-Vid by MuteApo and contributors](https://huggingface.co/datasets/MuteApo/RealCam-Vid) · MIT per dataset card | Short caption → terms found in long caption |
| `photo_model.json` | [PublicDomainPictures metadata by nyuuzyou](https://huggingface.co/datasets/nyuuzyou/publicdomainpictures) · CC0 | Photo title → descriptive keywords |

Only text metadata was used. The training script does not fetch source videos or photographs. No browser history or uploaded references enter training. Dataset revisions and file digests are pinned in `setup_model.py`.

## Training

The script lowercases and trims each brief, excludes empty pairs and retains the first occurrence of each normalized brief. Briefs with the first byte of their SHA-256 digest below 13 are reserved for validation. The rest contribute per-document word counts and word/topic co-occurrences. Topic anchors in `scene.py` provide weak supervision from the target descriptions. Weights measure smoothed log lift over topic prevalence, with a prior strength of 32. Terms need at least 24 training documents and 12 co-occurrences with the topic.

At inference, up to three strong term weights are summed per topic. An explicit anchor adds 10. Topics below 2.2 are omitted. At most two topics remain. All inputs are tokenized as English alphabetic terms at least three letters long. The main generator can process other languages, but these classifiers have limited multilingual coverage.

## Validation

| Dataset | Source rows | Train | Held out | Keyword-only micro F1 | Combined micro F1 | Combined precision | Combined recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Video | 100,459 | 91,229 | 4,796 | 0.5444 | 0.6114 | 0.6946 | 0.5460 |
| Image | 644,412 | 252,511 | 13,552 | 0.4386 | 0.5331 | 0.7922 | 0.4017 |

The baseline uses the same explicit anchors and selection rule with no learned weights. Adding learned associations improves recall but decreases precision. Exact deduplication leaves near-duplicates possible. Keywords can be incomplete, and video captions favor rooms, buildings and outdoor scenes. These results measure topic overlap against automatically derived labels. They do not measure the accuracy of the generated prompts, physical simulation, visual recognition or rendered media.

## Reproduce

From the project folder run the following commands. PyArrow is needed only to retrain the photo classifier.

```powershell
python train.py
python -m pip install pyarrow
python train.py --image
python -m unittest -v
```

Training replaces the respective classifier file. Restart BOOBS to use new weights. Dataset files remain in `.runtime/`. The base model and llama.cpp are fetched separately by Setup.cmd.
