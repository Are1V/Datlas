---
title: 'Diffusion models: from noise to images'
description: 'A diffusion model learns to remove noise. Training adds Gaussian noise to data at a random level and teaches a network to predict it; generation starts from pure noise and removes it step by step until a sample appears.'
phase: 38
topicId: '38-diffusion-models'
prerequisites: ['neural-networks', 'gradient-descent']
resources: ['hf-diffusion', 'mit-diffusion']
project: 'diffusion-images'
estimatedHours: 6
---

## What is it?

A diffusion model defines a forward process that slowly destroys data with Gaussian noise and learns a reverse process that undoes it. Once trained, it turns random noise into new samples that look like the training data. Image, video, and audio generators are built on this idea, usually in a compressed latent space.

## Why does it matter?

Diffusion trains with a plain regression loss, avoids the instability of adversarial training, and covers the variety in the data well. The same framework supports text conditioning, inpainting, and image editing, and it is the basis of flow-matching models.

## Intuition

Noise → slightly less noise → … → a clean sample. Removing all the noise at once is hopeless, but removing a little of it, when you know how much is there, is a learnable regression problem. The network sees a noisy input and the noise level, and predicts the noise that was added.

## Mathematics

With a variance schedule $\beta_1,\dots,\beta_T$, the forward process is

$$q(x_t\mid x_{t-1})=\mathcal N\!\left(x_t;\ \sqrt{1-\beta_t}\,x_{t-1},\ \beta_t I\right)$$

Writing $\alpha_t=1-\beta_t$ and $\bar\alpha_t=\prod_{s=1}^{t}\alpha_s$, any step can be sampled directly from the clean data:

$$x_t=\sqrt{\bar\alpha_t}\,x_0+\sqrt{1-\bar\alpha_t}\,\epsilon,\qquad \epsilon\sim\mathcal N(0,I)$$

Training picks a random $t$ and noise $\epsilon$, and minimizes $\lVert\epsilon-\epsilon_\theta(x_t,t)\rVert^2$. Sampling (DDPM) starts from $x_T\sim\mathcal N(0,I)$ and repeats

$$x_{t-1}=\frac{1}{\sqrt{\alpha_t}}\left(x_t-\frac{\beta_t}{\sqrt{1-\bar\alpha_t}}\,\epsilon_\theta(x_t,t)\right)+\sigma_t z$$

with $z\sim\mathcal N(0,I)$, $\sigma_t^2=\beta_t$, and no added noise on the final step.

## Example

With $T=1000$ and $\beta_t$ rising linearly from $10^{-4}$ to $0.02$, the product $\bar\alpha_T$ is about $4\times10^{-5}$. The signal is scaled by $\sqrt{\bar\alpha_T}\approx0.006$ while the noise is scaled by almost exactly 1, so $x_T$ is effectively pure noise, which is why sampling can start from a standard normal.

## Python · from scratch

```python
import numpy as np

T = 1000
betas = np.linspace(1e-4, 0.02, T)
alphas = 1 - betas
alpha_bar = np.cumprod(alphas)
assert 3e-5 < alpha_bar[-1] < 5e-5  # x_T is effectively pure noise

# Data: the two points -2 and +2. For data this simple the best noise
# predictor has a closed form, so the sampler can be tested without training.
centers = np.array([-2.0, 2.0])

def predict_noise(x, t):
    a, s = np.sqrt(alpha_bar[t]), np.sqrt(1 - alpha_bar[t])
    logits = -((x[:, None] - a * centers) ** 2) / (2 * s**2)
    w = np.exp(logits - logits.max(axis=1, keepdims=True))
    w /= w.sum(axis=1, keepdims=True)
    return (x - a * (w @ centers)) / s

rng = np.random.default_rng(0)
x = rng.normal(size=2000)               # start from pure noise
for t in reversed(range(T)):
    eps = predict_noise(x, t)
    x = (x - betas[t] / np.sqrt(1 - alpha_bar[t]) * eps) / np.sqrt(alphas[t])
    if t > 0:
        x += np.sqrt(betas[t]) * rng.normal(size=x.shape)

assert np.mean(np.abs(np.abs(x) - 2) < 0.1) > 0.95  # samples land on the data
assert 0.4 < np.mean(x > 0) < 0.6                    # and on both points
```

## Using a library

```python
import torch
import torch.nn.functional as F
from diffusers import DDPMScheduler, UNet2DModel

model = UNet2DModel(
    sample_size=28, in_channels=1, out_channels=1,
    block_out_channels=(32, 64, 64),
    down_block_types=("DownBlock2D", "AttnDownBlock2D", "DownBlock2D"),
    up_block_types=("UpBlock2D", "AttnUpBlock2D", "UpBlock2D"),
)
scheduler = DDPMScheduler(num_train_timesteps=1000)
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)

images = torch.rand(8, 1, 28, 28) * 2 - 1  # stand-in for a batch scaled to [-1, 1]
noise = torch.randn_like(images)
t = torch.randint(0, scheduler.config.num_train_timesteps, (images.shape[0],))
noisy = scheduler.add_noise(images, noise, t)
loss = F.mse_loss(model(noisy, t).sample, noise)
loss.backward()
optimizer.step()
```

## Common mistakes

- Feeding images in $[0,255]$ or $[0,1]$: the schedule assumes data on roughly unit scale, usually $[-1,1]$.
- Leaving out the timestep: the denoiser has to know how much noise is present.
- Judging a model from a few hand-picked samples instead of checking diversity and near-copies of training images.
- Comparing samplers at different step counts or guidance scales without saying so.

## Interview questions

1. Why can $x_t$ be sampled directly from $x_0$ without simulating every earlier step?
2. Why is predicting the noise a convenient training target?
3. How does latent diffusion reduce the cost of generating large images?
4. What does a higher classifier-free guidance scale trade away?

## Exercises

1. Apply the one-step forward process twice and show that $x_2=\sqrt{\alpha_1\alpha_2}\,x_0+\sqrt{1-\alpha_1\alpha_2}\,\epsilon$ for a single standard normal $\epsilon$.
2. Replace the linear schedule with a cosine schedule and plot $\bar\alpha_t$ for both.
3. Train the library example on Fashion-MNIST for a few epochs and sample an image grid with `DDPMPipeline`.
