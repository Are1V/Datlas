---
title: 'Attention & transformers'
description: 'Self-attention lets every token build its representation from a weighted mix of the other tokens. Stacking attention with feed-forward layers, residual connections, and normalization gives the transformer behind modern language models.'
phase: 37
topicId: '37-self-attention'
prerequisites: ['vectors', 'matrices', 'neural-networks']
resources: ['huggingface', 'd2l']
project: 'lora-finetune'
estimatedHours: 5
---

## What is it?

Attention computes, for every position in a sequence, a weighted average of value vectors from all the positions it may look at. The weights come from how well that position's query matches each position's key. A transformer stacks attention layers with position-wise feed-forward networks, residual connections, and normalization.

## Why does it matter?

Transformers power large language models and many vision and speech models. Attention explains why long prompts cost more, why the KV cache exists, why models need positional information, and what the context window limits.

## Intuition

Each token asks a question with its query, advertises what it contains with its key, and offers information through its value. In "The animal didn't cross the street because it was tired", the token "it" should place most of its weight on "animal". Several heads run in parallel, so one head can track grammar while another tracks which noun a pronoun refers to.

## Mathematics

For token representations $X\in\mathbb R^{n\times d}$, learned matrices give queries, keys, and values: $Q=XW_Q$, $K=XW_K$, $V=XW_V$. Scaled dot-product attention is

$$\operatorname{Attention}(Q,K,V)=\operatorname{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$$

The softmax is taken over each row, so every token's weights sum to one. Dividing by $\sqrt{d_k}$ keeps the variance of the scores from growing with the head size; without it the softmax saturates and its gradients become tiny. In a decoder, a causal mask sets the score of every future position $j>i$ to $-\infty$ before the softmax, so token $i$ only sees positions up to $i$.

Multi-head attention splits $d$ into $h$ heads of size $d_k=d/h$, runs attention in each, concatenates the results, and projects them with $W_O$. A pre-norm transformer block is

$$h=x+\operatorname{MHA}(\operatorname{LN}(x)),\qquad y=h+\operatorname{FFN}(\operatorname{LN}(h))$$

Computing $QK^\top$ costs $O(n^2d_k)$ time and $O(n^2)$ memory per head, which is why doubling the context length roughly quadruples the attention work.

## Example

Take one query $q=(1,0)$, keys $k_1=(1,0)$ and $k_2=(0,1)$, and values $v_1=(1,2)$ and $v_2=(3,4)$. The scores are $1/\sqrt2\approx0.707$ and $0$. The softmax gives weights $0.670$ and $0.330$, so the output is $0.670\,v_1+0.330\,v_2\approx(1.660,\ 2.660)$: mostly the first value, because the query matches the first key.

## Python · from scratch

```python
import numpy as np

def softmax(x, axis=-1):
    x = x - x.max(axis=axis, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)

def attention(Q, K, V, causal=False):
    d_k = Q.shape[-1]
    scores = Q @ K.T / np.sqrt(d_k)
    if causal:
        future = np.triu(np.ones(scores.shape, dtype=bool), k=1)
        scores = np.where(future, -np.inf, scores)
    weights = softmax(scores)
    return weights @ V, weights

Q = np.array([[1.0, 0.0]])
K = np.array([[1.0, 0.0], [0.0, 1.0]])
V = np.array([[1.0, 2.0], [3.0, 4.0]])
out, w = attention(Q, K, V)
assert np.allclose(w, [[0.6698, 0.3302]], atol=1e-4)
assert np.allclose(out, [[1.6605, 2.6605]], atol=1e-4)

rng = np.random.default_rng(0)
X = rng.normal(size=(4, 8))
_, w = attention(X, X, X, causal=True)
assert np.allclose(np.triu(w, k=1), 0)      # no token looks ahead
assert np.allclose(w.sum(axis=1), 1)        # each row is a distribution
```

## Using a library

```python
import torch
import torch.nn.functional as F

q = torch.randn(1, 4, 16, 32)  # batch, heads, tokens, head size
k = torch.randn(1, 4, 16, 32)
v = torch.randn(1, 4, 16, 32)
out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
assert out.shape == (1, 4, 16, 32)

# The first token can only attend to itself, so its output is its own value.
assert torch.allclose(out[:, :, 0], v[:, :, 0], atol=1e-6)
```

## Common mistakes

- Forgetting the causal mask when training a decoder lets tokens see the future, so the training loss looks excellent and generation fails.
- Dropping the $\sqrt{d_k}$ scaling makes the softmax saturate as heads get wider.
- Reading attention weights as explanations: they show where information was mixed, not why the model produced its answer.
- Leaving out positional information: attention alone treats the input as a set, so word order needs positional encodings or rotary embeddings.

## Interview questions

1. Why are the scores divided by $\sqrt{d_k}$?
2. How do the time and memory of self-attention grow with sequence length, and what does that mean for long contexts?
3. What does a causal mask do, and which models do not use one?
4. Why does a transformer need positional information?

## Exercises

1. Change the query in the example to $(0,1)$ and predict the output before computing it.
2. Implement multi-head attention by splitting $d$ into $h$ heads, and check that one head of size $d$ gives the same result as your single-head function.
3. Time your attention function for $n$ = 256, 512, 1024, and 2048 tokens and plot how the run time grows.
