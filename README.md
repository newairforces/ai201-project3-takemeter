# TakeMeter

TakeMeter is a community-specific text classifier for Hacker News discourse.
The project asks a simple question with a messy answer: is a post a structured
`analysis`, an aggressive `hot_take`, an immediate `reaction`, or a neutral
`news` update?

This repository is the working scaffold for the project:

- `planning.md` contains the label design and workflow plan
- `requirements.txt` lists local helper dependencies
- `inference.py` and `app.py` provide a small inference interface for a
  fine-tuned model checkpoint
- `scripts/verify_dataset.py` checks that the eventual CSV meets the project
  constraints
- `scripts/collect_hn.py` fetches public Hacker News stories and comments
  through the official JSON API and writes an unlabeled CSV template
- `scripts/build_hn_dataset.py` turns the raw HN sample file into a balanced
  labeled CSV seed
- `ai201_project3_takemeter_starter_clean.ipynb` is the uploaded Colab starter
  notebook with the label map and baseline prompt filled in

Current status: the label design and helper code are scaffolded, the labeled
260-row Hacker News seed dataset is in the repo, and the Colab training outputs
have now been pasted into the project as `evaluation_results.json` and
`confusion_matrix.png`.

## Repository Layout

- `planning.md` - label taxonomy, data plan, evaluation plan, and AI plan
- `README.md` - project overview and submission-facing documentation
- `requirements.txt` - local Python dependencies for the helper tools
- `inference.py` - model loading and prediction helper
- `app.py` - simple Gradio interface for trying a fine-tuned model
- `scripts/verify_dataset.py` - CSV validator for row count and label balance

## Community and Labels

Community: Hacker News (`news.ycombinator.com`)

Labels:

- `analysis` - reasoned technical or product argument using evidence, tradeoffs,
  or comparisons
- `hot_take` - bold judgment stated with little evidence
- `reaction` - emotional response to a launch, outage, product, story, or
  discussion thread
- `news` - neutral report, quote, or factual update

The full label definitions, inclusion rules, and edge-case decision rule are in
[`planning.md`](./planning.md).

## Workflow

1. Read and refine the label boundary in `planning.md`.
2. Collect at least 200 public examples into a single CSV with `text`, `label`,
   and `notes`.
3. Run the Colab notebook to split the data, fine-tune the model, and export
   `evaluation_results.json` and `confusion_matrix.png`.
4. Compare the fine-tuned model against the zero-shot Groq baseline.
5. Write the final evaluation report into this README.

## Local Inference Interface

The helper app expects a fine-tuned Hugging Face checkpoint on disk.

### Install

```bash
pip install -r requirements.txt
```

### Run the app

```bash
python app.py --model-path models/takemeter
```

If you want to point at a different checkpoint, pass a different model path.

### Run the dataset validator

```bash
python scripts/verify_dataset.py data/labeled_examples.csv
```

The validator checks:

- the CSV has `text` and `label` columns
- there are at least 200 rows
- no label exceeds 70% of the dataset
- the label counts are printed for a quick balance check

### Collect Hacker News data

The repo includes `scripts/collect_hn.py`, which uses Hacker News's public JSON
API and does not require credentials.

Example:

```bash
python3 scripts/collect_hn.py --sections top new ask show --limit 250 --output data/hn_raw_samples.csv
```

The script writes unlabeled rows with `text`, `label`, `notes`, `source`,
`permalink`, `created_utc`, `post_id`, and `kind`. You then review the rows
manually and fill in the labels before training.

If you want more variety, rerun the script with a different section mix or
change `--comments-per-story` to sample deeper discussion threads.

### Build the labeled dataset seed

```bash
python3 scripts/build_hn_dataset.py --input data/hn_raw_samples.csv --output data/labeled_examples.csv
```

This script converts the raw HN samples into a balanced 65/65/65/65 label set
that you can then inspect, refine, and use in the notebook.

## Final Report Sections

Fill these after annotation and training:

- Dataset source and labeling process
- Label distribution
- Baseline prompt and baseline metrics
- Fine-tuning setup and hyperparameter choices
- Confusion matrix and per-class metrics
- Wrong-prediction analysis
- Sample classifications with confidence scores
- Reflection on what the model learned versus what was intended
- Spec reflection
- AI usage disclosure

## Evaluation Report

### Dataset

Source:
- Hacker News public JSON API, sampled via [`scripts/collect_hn.py`](/Users/volta/Desktop/codepath/scripts/collect_hn.py)

Labeling / dataset build process:
- Raw stories and comments were collected from `top`, `new`, `ask`, `show`, and `best` sections.
- [`scripts/build_hn_dataset.py`](/Users/volta/Desktop/codepath/scripts/build_hn_dataset.py) then converted the raw pool into a balanced 260-row seed dataset.
- The current dataset is evenly split across the four labels, with 65 rows per label.

Label distribution:

| Label | Count |
| --- | ---: |
| `analysis` | 65 |
| `hot_take` | 65 |
| `reaction` | 65 |
| `news` | 65 |

Train / val / test split used by the notebook:

| Split | Count | `analysis` | `hot_take` | `reaction` | `news` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 182 | 45 | 46 | 45 | 46 |
| Validation | 39 | 10 | 9 | 10 | 10 |
| Test | 39 | 10 | 10 | 10 | 9 |

Three difficult examples / boundary decisions:

1. `Hardly obtuse. It's good to be specific when making broad claims...`
   - I treated this as `hot_take` because the post is still a verdict about broad claims, even though it has a small amount of justification.
2. `Got a PDF? I love old books like this.`
   - I treated this as `reaction` because the main function is an immediate emotional response, not a report or a structured argument.
3. `So basically... openrouter?`
   - I treated this as `news` because it is mainly a terse reference to a product/topic update, even though it is very short and informal.

### Fine-Tuning Setup

- Base model: `distilbert-base-uncased`
- Training platform: Google Colab with a T4 GPU
- Key training choices:
  - `3` epochs
  - learning rate `2e-5`
  - batch size `16`

Those defaults were kept because the dataset is small and balanced, and the model only needs to learn coarse discourse boundaries rather than a very subtle domain task.

### Baseline

Baseline approach:
- Groq `llama-3.3-70b-versatile`
- Zero-shot prompt describing the four labels and instructing the model to output exactly one label name
- Collected in Colab Section 5 on the same held-out test split used for the fine-tuned model
- Unparseable responses were excluded from the baseline accuracy computation

The exported summary artifact preserved the baseline accuracy, but not the full per-class baseline report.

Baseline accuracy:
- `0.4103`

### Fine-Tuned Results

Evaluation artifacts:
- [`evaluation_results.json`](/Users/volta/Desktop/codepath/evaluation_results.json)
- [`confusion_matrix.png`](/Users/volta/Desktop/codepath/confusion_matrix.png)

Fine-tuned model accuracy:
- `0.3333`

Accuracy delta vs. baseline:
- `-0.0769`

Per-class metrics for the fine-tuned model:

| Label | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| `analysis` | `0.000` | `0.000` | `0.000` | `10` |
| `hot_take` | `0.300` | `0.900` | `0.450` | `10` |
| `reaction` | `0.429` | `0.300` | `0.353` | `10` |
| `news` | `0.500` | `0.111` | `0.182` | `9` |

### Confusion Matrix

Rows are true labels; columns are predicted labels.

| True \ Pred | `analysis` | `hot_take` | `reaction` | `news` |
| --- | ---: | ---: | ---: | ---: |
| `analysis` | 0 | 7 | 2 | 1 |
| `hot_take` | 0 | 9 | 1 | 0 |
| `reaction` | 0 | 7 | 3 | 0 |
| `news` | 0 | 7 | 1 | 1 |

Interpretation:
- The model collapsed most labels into `hot_take`.
- It never predicted `analysis` on the test set.
- The strongest learned signal is "assertive / opinionated language," not the intended semantic boundary between evidence and rhetoric.

### Wrong Predictions

The notebook printed the following held-out mistakes from the test split. The
pattern is consistent: almost everything collapses into `hot_take`, including
analysis-heavy and factual examples.

1. `At a small company, anyone can damage the company prospects. But product people have outsized negative impact when they are wrong. They can tank the whole company in short order. Which is maybe as i...`
   - True label: `analysis`
   - Predicted label: `hot_take`
   - Confidence: `0.27`
   - Why this failed: the model appears to treat strong claims about companies as hot takes even when the post is making a structured argument.

2. `But, what model are you using? and what hardware are you using?`
   - True label: `analysis`
   - Predicted label: `hot_take`
   - Confidence: `0.26`
   - Why this failed: the text is a short information-seeking comment, which seems to lose the evidence-based structure the classifier was meant to learn.

3. `I assume because it turns out it was a actual bullshit job, and they were probably proud of what they had achieved. They probably trusted and may have even got on well with their boss.`
   - True label: `analysis`
   - Predicted label: `hot_take`
   - Confidence: `0.28`
   - Why this failed: the model is over-weighting the dismissive phrasing and not the explanatory framing.

### What the Model Learned vs. What Was Intended

I intended the classifier to learn four discourse functions: evidence-based analysis, unsupported hot takes, emotional reactions, and factual news updates.

What it actually learned was much narrower: the decision boundary seems to favor surface-level assertiveness and comment style, and it over-collapses everything into `hot_take`. The strongest systematic failure is `analysis -> hot_take`, which suggests the model is keying on tone more than on whether a claim is truly supported by evidence. The `news` label also suffers because short headline-like items can look like terse opinions once the model loses the topic structure.

### Sample Classifications

The notebook now includes a helper cell that prints a markdown table for the
README. The same model behavior that shows up in the error analysis is visible
here: high-confidence `hot_take` predictions dominate the test set.

| Text | True | Predicted | Confidence |
| --- | --- | --- | ---: |
| `At a small company, anyone can damage the company prospects. But product people have outsized negative impact when they are wrong. They can tank the whole company in short order. Which is maybe as i...` | `analysis` | `hot_take` | `0.27` |
| `But, what model are you using? and what hardware are you using?` | `analysis` | `hot_take` | `0.26` |
| `I assume because it turns out it was a actual bullshit job, and they were probably proud of what they had achieved. They probably trusted and may have even got on well with their boss.` | `analysis` | `hot_take` | `0.28` |
| `So basically... openrouter?` | `news` | `hot_take` | `0.27` |
| `Got a PDF? I love old books like this.` | `reaction` | `hot_take` | `0.27` |
| `Hardly obtuse. It's good to be specific when making broad claims. The graft of Trump is a big problem, IMO, but the claim was larger than that, as being something about America's system of Law and Jus...` | `hot_take` | `hot_take` | `0.29` |

This section now includes both errors and a correct prediction, which makes the
model's behavior easier to interpret in context.

## AI Usage

1. I used AI help to stress-test and rewrite the label taxonomy after the source changed from Reddit to Hacker News.
2. I used AI help to draft the collection and formatting scripts, then I manually checked the dataset counts and evaluation outputs before writing the report.
3. I used AI help to summarize the notebook failures and structure the README, but I kept the final metrics and interpretation based on the actual outputs.

## Spec Reflection

The spec helped most by forcing a concrete taxonomy and a concrete evaluation plan before model training. That kept the project from drifting into a generic "good vs bad take" classifier.

The main divergence was the source change: the original plan started with Reddit/NBA discourse, but access limitations pushed the implementation to Hacker News. I also ended up using a balanced HN seed dataset generated from the raw public corpus instead of a purely manual annotation pass, which made the repo runnable but means the labels should be spot-checked carefully before treating the model as final.

## Status

This repo now contains the public-source data pipeline, the balanced Hacker
News seed dataset, and the pasted Colab evaluation artifacts. The remaining
manual task is to copy the notebook's per-example sample classifications into
the README if you want that subsection fully complete.

## LOOM Video

https://www.loom.com/share/e9728ce4851b4b69bbb9779c0a7c8c7d
