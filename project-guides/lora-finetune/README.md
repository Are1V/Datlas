# Instruction-tune a small language model

Teach a small open model to follow instructions better with parameter-efficient fine-tuning on a public instruction dataset.

## Project brief

- **Dataset:** [Databricks Dolly 15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k)
- **Prerequisites:** Chapter 23, Chapter 24, Chapter 37
- **Deliverable:** A LoRA adapter, a report comparing the base and tuned models, and a model card.

## Objectives

- Format instruction data
- Train LoRA adapters
- Evaluate open-ended answers

## Evaluation

Hold out 200 prompts; compare base and tuned answers with blind pairwise ratings or an LLM judge you have checked against your own labels; report training time and cost.

## Suggested repository structure

```text
data/README.md
notebooks/01-data.ipynb
src/format.py
src/train_lora.py
src/evaluate.py
reports/
MODEL_CARD.md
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
