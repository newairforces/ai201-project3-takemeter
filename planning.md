# TakeMeter Planning Doc

## Project Goal

Build a classifier that predicts the discourse style of Hacker News posts and
comments. The goal is not to judge whether a take is "correct" in tech terms,
but to learn what kind of argument a post is making and how it is framed.

## Community

Chosen community: Hacker News (`news.ycombinator.com`).

Why this community works:

- Hacker News discussion is text-heavy and high-volume, especially in story
  threads, Ask HN threads, launch announcements, and comment replies.
- The same topic can be discussed in very different ways: a post can be a
  careful technical argument, a loud opinion about a product or language, a raw
  reaction to a launch or outage, or a plain factual headline.
- The community already recognizes these distinctions, which makes the labels
  meaningful rather than arbitrary.

I will start by reading roughly 30 to 40 recent stories and comments from `top`
and `ask` threads before collecting the full dataset. That first pass is for
stress-testing the labels, not for training.

## Label Taxonomy

I am using four mutually exclusive labels:

The example posts below are illustrative placeholders for boundary design. After
reading real Hacker News posts and comments, I will replace them with actual
collected examples in the final dataset and keep the same decision rules.

| Label | Definition | Inclusion rule | Exclusion rule | Example 1 | Example 2 |
| --- | --- | --- | --- | --- | --- |
| `analysis` | The post makes a reasoned technical, product, or startup argument using evidence, tradeoffs, benchmarks, architecture, or historical comparison. | If the claim can be defended by evidence the post actually names, label it `analysis`. | If the post is mostly outrage, celebration, or a verdict with no reasoning, do not use this label. | "The latency problem is likely caused by cache invalidation, not the language runtime." | "This architecture scales better because the expensive work happens off the request path." |
| `hot_take` | The post makes a bold, confident, usually provocative judgment with little real evidence. | If the post is mainly a verdict or ranking and the evidence is decorative, label it `hot_take`. | If the post actually builds an argument with specific support, use `analysis` instead. | "React is the reason most frontend apps are broken." | "This startup is already dead and everyone is pretending otherwise." |
| `reaction` | The post is an immediate emotional response to a launch, outage, announcement, or discussion thread. | If the main purpose is to express feeling in the moment, label it `reaction`. | If the post is trying to persuade or argue beyond the moment, use `analysis` or `hot_take`. | "I cannot believe they shipped that." | "That outage was brutal and I am exhausted." |
| `news` | The post primarily relays a quote, report, headline, or factual update without much argument or emotion. | If the text is mainly reporting what happened or what someone said, label it `news`. | If the post adds a meaningful argument or an overt verdict, use `analysis` or `hot_take`. | "YC has opened applications for the next batch." | "OpenAI released a new model today." |

### Hard Edge Case

The hardest boundary is `analysis` vs. `hot_take` when a post contains one
benchmark, one anecdote, or one architecture detail.

Decision rule:

- If the evidence is doing real explanatory work, label it `analysis`.
- If the evidence is only there to decorate a predetermined verdict, label it
  `hot_take`.

Example ambiguous post:

"This framework is overrated, and the benchmark proves it because the latency
improvement is only visible on a tiny synthetic workload."

If the post stops at the accusation and uses one benchmark as rhetorical
garnish, I will label it `hot_take`. If the post explains workload, sample
size, and why the metric matters, I will label it `analysis`.

The second boundary is `news` vs. `reaction` for launch or outage headlines.
If the text is mostly relaying the event, it is `news`; if the text is
primarily expressing how it felt in the moment, it is `reaction`.

## Data Collection Plan

Target size: at least 240 labeled examples so the final split still leaves at
least 200 usable rows after any cleanup.

Planned source mix:

- Ask HN threads and technical debates for `analysis`
- Product launches, framework opinions, and startup debates for `hot_take`
- Launch threads, outages, and announcement threads for `reaction`
- Headline-style story submissions for `news`

Collection process:

- Copy public stories/comments into a single CSV with columns `text`, `label`,
  and `notes`.
- Record the permalink or thread title in `notes` when the example is
  difficult, borderline, or useful for later error analysis.
- Keep the dataset balanced as I go instead of collecting one label at a time.

Target distribution:

- `analysis`: about 60 examples
- `hot_take`: about 60 examples
- `reaction`: about 60 examples
- `news`: about 60 examples

If one label is underrepresented after 200 rows, I will keep sampling from the
thread types that naturally produce that label instead of forcing the dataset to
be "done."

Current status: the Hacker News seed corpus has been collected and written to
`data/labeled_examples.csv` as a balanced first pass. The labels should still
be spot-checked and refined during the notebook run if any boundary looks
off.

## Ambiguous / Difficult Examples

I am expecting at least three recurring difficult cases:

1. Short sarcastic posts that look like reactions but are really exaggerated
   judgments.
2. One-benchmark hot takes that cite a number without doing any reasoning.
3. Emotion-heavy posts that also contain an argument about architecture,
   tooling, or product fit.

When I hit one of those cases during annotation, I will decide by the primary
function of the post, not by whether it contains a single fact.

## Evaluation Metrics

Accuracy alone is not enough because the labels are not equally easy and the
dataset may still end up slightly imbalanced.

I will report:

- Overall accuracy for the baseline and fine-tuned model
- Per-class precision, recall, and F1
- Macro-F1 as the main summary metric
- A confusion matrix to see which labels collapse into one another

Why these metrics:

- Accuracy shows the overall win rate.
- Per-class metrics show whether one label is being ignored.
- Macro-F1 matters because I care about all four discourse styles, not just the
  majority class.
- The confusion matrix is necessary to understand the specific boundary the
  model has or has not learned.

## Definition of Success

I will consider the classifier good enough for a real community demo if:

- Test accuracy is at least 0.70
- Macro-F1 is at least 0.65
- No class has F1 below 0.55
- The fine-tuned model beats the zero-shot baseline by at least 10 percentage
  points in accuracy or a clearly comparable macro-F1 gain

That threshold is intentionally practical: the model does not need to be
perfect, but it should be clearly better than a generic LLM prompt and useful as
a first-pass discourse filter.

## AI Tool Plan

### Label stress-testing

Before finalizing annotation rules, I will ask an AI tool to generate 5 to 10
borderline Hacker News comments for the `analysis` / `hot_take` boundary and
the `reaction` / `news` boundary. If I cannot classify those examples cleanly,
I will tighten the definitions before collecting the full dataset.

### Annotation assistance

I do not plan to use AI pre-labeling for the final dataset. If I use it during
pilot sampling, I will treat those labels as suggestions only, review every
example manually, and record any pre-labeled rows in `notes` so the process is
fully disclosed later.

### Failure analysis

After evaluation, I will feed the model's wrong predictions into an AI tool to
see whether there are systematic error patterns, such as:

- short posts being confused with reactions
- sarcastic hot takes being confused with analysis
- one label consistently absorbing the others

I will verify any pattern manually by rereading the same examples before I write
it up in the final report.

## Working Notes

- Base model: `distilbert-base-uncased`
- Zero-shot baseline: Groq `llama-3.3-70b-versatile`
- Notebook handles the train / validation / test split
- Final dataset will live in a single CSV with at least `text` and `label`
  columns
- I will update this document again if I need to revise the label boundary
  after reading the first batch of real examples
