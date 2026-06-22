# Data Folder

Put the labeled CSV for the project in this folder once you have annotated at
least 200 public examples.

Recommended filename:

- `labeled_examples.csv`

Minimum columns:

- `text`
- `label`
- `notes`

Optional helpful columns:

- `source`
- `permalink`
- `created_utc`
- `post_id`
- `split` if you create your own split outside the notebook

## Collection Workflow

Use `scripts/collect_hn.py` to fetch public stories and comments from Hacker
News through its public JSON API, then use `scripts/build_hn_dataset.py` to
turn the raw samples into a balanced labeled CSV seed.

Example:

```bash
python3 scripts/collect_hn.py --sections top new ask show --limit 250 --output data/hn_raw_samples.csv
python3 scripts/build_hn_dataset.py --input data/hn_raw_samples.csv --output data/labeled_examples.csv
```

The collector writes unlabeled rows with a blank `label` column. The dataset
builder then assigns a balanced first-pass label set so you have a training
file to inspect and refine.

The output includes both story titles and comment text, which gives you a mix of
headline-style `news` examples and opinion-heavy comment threads.
