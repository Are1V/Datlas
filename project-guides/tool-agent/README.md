# Research agent with tools

Answer multi-hop questions by letting a model search, read, and calculate, and show that the tools actually help.

## Project brief

- **Dataset:** [HotpotQA](https://huggingface.co/datasets/hotpotqa/hotpot_qa)
- **Prerequisites:** Chapter 02, Chapter 37, Chapter 41
- **Deliverable:** An agent with logged trajectories and an evaluation against a no-tools baseline.

## Objectives

- Design tool schemas
- Build an agent loop
- Evaluate trajectories

## Evaluation

Exact match and F1 on 200 questions, plus steps, tokens, and cost per answer; read 20 failed trajectories and group the causes.

## Suggested repository structure

```text
data/README.md
src/tools.py
src/agent.py
src/evaluate.py
tests/
reports/trajectories/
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
