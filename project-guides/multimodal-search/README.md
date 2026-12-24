# Text-to-image search with CLIP

Let people find photos by describing them in words, using a shared image-text embedding space.

## Project brief

- **Dataset:** [Flickr8k](https://www.kaggle.com/datasets/adityajn105/flickr8k)
- **Prerequisites:** Chapter 24, Chapter 25, Chapter 39
- **Deliverable:** An embedding index, a small search app, and a retrieval evaluation report.

## Objectives

- Embed images and text
- Build a vector index
- Measure retrieval quality

## Evaluation

Recall at 1, 5, and 10 for held-out captions; review failures by query type such as counting, color, and action.

## Suggested repository structure

```text
data/README.md
src/embed.py
src/index.py
src/app.py
src/evaluate.py
reports/
requirements.txt
README.md
```

## Start here

1. Create the folders shown above.
2. Record the dataset source and license in `data/README.md`.
3. Build the simplest defensible baseline first.
4. Keep validation data separate from model decisions.
5. Report errors, assumptions, and limitations with the final result.

Return to the [Datlas project library](https://are1v.github.io/Datlas/projects/).
