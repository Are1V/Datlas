# Generate clothing images with diffusion

Train a small diffusion model that generates new Fashion-MNIST images, optionally conditioned on the clothing class.

## Project brief

- **Dataset:** [Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist)
- **Prerequisites:** Chapter 23, Chapter 25, Chapter 38
- **Deliverable:** A trained model, sample grids, and a notebook that explains the noise schedule and the sampler.

## Objectives

- Implement a noise schedule
- Train a denoising network
- Evaluate quality and diversity

## Evaluation

Compare sample grids across checkpoints, measure class adherence with a separately trained classifier, and search the training set for near-copies of generated images.

## Suggested repository structure

```text
data/README.md
notebooks/01-noise-schedule.ipynb
src/model.py
src/train.py
src/sample.py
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
