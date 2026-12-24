---
title: 'Q-learning & the Bellman equation'
description: 'Q-learning estimates how much long-term reward each action earns in each state, learning only from experience. Its update moves every estimate toward the reward received plus the discounted value of the best next action.'
phase: 40
topicId: '40-q-learning'
prerequisites: []
resources: ['sutton-barto', 'hf-deep-rl']
project: 'rl-agent'
estimatedHours: 4
---

## What is it?

Q-learning is a reinforcement learning algorithm that learns an action-value function $Q(s,a)$: the expected discounted return from taking action $a$ in state $s$ and acting well afterwards. It needs no model of the environment, only transitions of the form state, action, reward, next state.

## Why does it matter?

Q-learning is the clearest example of learning from trial and error, and its update rule, temporal-difference learning toward a Bellman target, reappears in deep Q-networks and in the critics of actor-critic methods.

## Intuition

Act, observe the reward, then ask "how good does the next state look?" The estimate for the action you just took moves part of the way toward reward now plus discounted value later. Values spread backwards from the goal one step at a time, like a rumor travelling down a line.

## Mathematics

The return is $G_t=\sum_{k=0}^{\infty}\gamma^k r_{t+k+1}$ with discount $0\le\gamma<1$. The optimal action values satisfy the Bellman optimality equation

$$Q^*(s,a)=\mathbb E\left[\,r+\gamma\max_{a'}Q^*(s',a')\ \middle|\ s,a\right]$$

Q-learning turns it into an update with step size $\alpha$:

$$Q(s,a)\leftarrow Q(s,a)+\alpha\left[r+\gamma\max_{a'}Q(s',a')-Q(s,a)\right]$$

At a terminal state the target is just $r$. The update learns the greedy policy's values while the agent behaves differently, for example $\epsilon$-greedily, which makes Q-learning off-policy. In the tabular case it converges to $Q^*$ if every state-action pair keeps being visited and the step sizes shrink appropriately.

## Example

A corridor has states 0 to 4. The agent starts at 0, can step left or right, and receives a reward of 1 on reaching state 4, which ends the episode. With $\gamma=0.9$, moving right from state 3 is worth $1$, from state 2 it is worth $0.9$, from state 1 $0.81$, and from state 0 $0.729$: each step back multiplies the value by $\gamma$.

## Python · from scratch

```python
import numpy as np

n_states, goal, gamma = 5, 4, 0.9
LEFT, RIGHT = 0, 1

def step(s, a):
    s_next = max(s - 1, 0) if a == LEFT else s + 1
    reward = 1.0 if s_next == goal else 0.0
    return s_next, reward, s_next == goal

rng = np.random.default_rng(0)
Q = np.zeros((n_states, 2))
alpha, epsilon = 0.5, 0.2
for episode in range(500):
    s, done = 0, False
    while not done:
        greedy = rng.choice(np.flatnonzero(Q[s] == Q[s].max()))  # break ties at random
        a = rng.integers(2) if rng.random() < epsilon else greedy
        s_next, r, done = step(s, a)
        target = r if done else r + gamma * Q[s_next].max()
        Q[s, a] += alpha * (target - Q[s, a])
        s = s_next

assert np.allclose(Q[:goal, RIGHT], [0.729, 0.81, 0.9, 1.0], atol=1e-3)
assert (Q[:goal].argmax(axis=1) == RIGHT).all()
```

## Using a library

```python
import gymnasium as gym
import numpy as np

env = gym.make("FrozenLake-v1", is_slippery=False)
env.action_space.seed(0)
rng = np.random.default_rng(0)
Q = np.zeros((env.observation_space.n, env.action_space.n))
alpha, gamma, epsilon = 0.8, 0.95, 0.1

for episode in range(2000):
    s, _ = env.reset(seed=episode)
    done = False
    while not done:
        explore = rng.random() < epsilon or not Q[s].any()
        a = env.action_space.sample() if explore else int(Q[s].argmax())
        s_next, r, terminated, truncated, _ = env.step(a)
        target = r if terminated else r + gamma * Q[s_next].max()  # truncation still bootstraps
        Q[s, a] += alpha * (target - Q[s, a])
        s, done = s_next, terminated or truncated

wins = 0
for episode in range(100):
    s, _ = env.reset(seed=10_000 + episode)
    done = False
    while not done:
        s, r, terminated, truncated, _ = env.step(int(Q[s].argmax()))
        done = terminated or truncated
    wins += r
assert wins == 100  # the greedy policy reaches the goal every time
```

## Common mistakes

- Bootstrapping from a terminal state, or treating a time-limit truncation as if the episode had really ended.
- Exploring too little: with zero-initialized values and no exploration, the agent may never find the reward.
- Reporting one random seed; run several and show the spread.
- Using a table for continuous or very large state spaces; discretize carefully or move to function approximation such as DQN.

## Interview questions

1. Why is Q-learning called off-policy?
2. What is the difference between `terminated` and `truncated` in Gymnasium, and why does it change the target?
3. What does the discount factor control, and what goes wrong with $\gamma=1$ in a task that never ends?
4. Why does a deep Q-network use a separate target network?

## Exercises

1. Use the Bellman equation to show by hand that $Q^*(0,\text{right})=0.729$ in the corridor.
2. Make the corridor slippery, so a move goes the intended way with probability 0.8, and see how the learned values change.
3. Replace Q-learning with SARSA, keep $\epsilon=0.2$ throughout training, and compare the learned values.
