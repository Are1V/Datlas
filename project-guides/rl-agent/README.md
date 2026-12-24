# Land a lunar module with reinforcement learning

Train an agent that lands Gymnasium's Lunar Lander safely, and compare a value-based method with a policy-gradient method.

## Project brief

- **Dataset:** [Gymnasium Lunar Lander](https://gymnasium.farama.org/environments/box2d/lunar_lander/)
- **Prerequisites:** Chapter 23, Chapter 40
- **Deliverable:** Trained agents, learning curves over several seeds, and recorded landings.

## Objectives

- Train DQN and PPO
- Compare results across seeds
- Spot reward hacking

## Evaluation

Mean and spread of the return over 100 evaluation episodes for at least three seeds; the environment counts 200 points as solved.

## Suggested repository structure

```text
src/train_dqn.py
src/train_ppo.py
src/evaluate.py
configs/
reports/curves/
videos/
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
