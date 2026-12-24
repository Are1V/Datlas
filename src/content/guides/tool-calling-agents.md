---
title: 'Tool-calling agents, from scratch'
description: 'An agent is a language model in a loop: it chooses a tool call or a final answer, your code runs the tool, and the result goes back into the conversation. Building the loop yourself shows where agents fail and how to make them safe and measurable.'
phase: 41
topicId: '41-react-loop'
prerequisites: []
resources: ['anthropic-agents', 'mcp', 'hf-agents']
project: 'tool-agent'
estimatedHours: 4
---

## What is it?

A tool-calling agent gives a language model a list of tools, each with a name, a description, and a schema for its arguments. At every step the model either requests a tool call or gives a final answer. Your code validates and runs the call, appends the result to the conversation, and asks the model again, until it answers or a limit is reached.

## Why does it matter?

The same loop drives research assistants, data-analysis agents, and coding agents. Knowing it well tells you where to add limits, validation, logging, and evaluation, which is where most of the real engineering in agents happens.

## Intuition

Goal → choose an action → observe the result → choose again. The model is the decision maker; the tools are its hands; the conversation history is its working memory. Every observation the model reads is untrusted input, and every tool it can call is a capability it might misuse.

## Mathematics

Treat the run as a trajectory. With history $h_t$, the model chooses $a_t\sim\pi(a\mid h_t)$, a tool call or an answer. A tool call produces an observation $o_t$, and the history grows to $h_{t+1}=h_t\oplus(a_t,o_t)$. The run stops at an answer or when $t$ reaches a step limit $T_{\max}$.

Agents are judged on a set of $n$ tasks. With $k$ successes the success rate is $\hat p=k/n$, with standard error $\sqrt{\hat p(1-\hat p)/n}$, and an approximate 95% interval is

$$\hat p\pm1.96\sqrt{\frac{\hat p(1-\hat p)}{n}}$$

## Example

An agent solves 34 of 50 test tasks, so $\hat p=0.68$. The standard error is $\sqrt{0.68\times0.32/50}\approx0.066$, giving an interval of roughly $0.55$ to $0.81$. A change that lifts the score to 38 of 50 sits inside that range, so it is not yet evidence of improvement; you need more tasks or repeated runs.

## Python · from scratch

```python
import ast
import operator

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.USub: operator.neg}

def calculator(expression: str) -> float:
    """Evaluate + - * / arithmetic safely, without eval()."""
    def ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.operand))
        raise ValueError("unsupported expression")
    return ev(ast.parse(expression, mode="eval").body)

TOOLS = {"calculator": {"fn": calculator, "args": {"expression": str}}}

def run_agent(model, task, max_steps=5):
    messages = [{"role": "user", "content": task}]
    for _ in range(max_steps):
        reply = model(messages)
        if reply["type"] == "answer":
            return reply["text"], messages
        tool = TOOLS.get(reply["name"])
        args = reply.get("arguments", {})
        if tool is None:
            result = f"error: unknown tool {reply['name']!r}"
        elif set(args) != set(tool["args"]) or not all(
                isinstance(args[k], t) for k, t in tool["args"].items()):
            result = "error: invalid arguments"
        else:
            try:
                result = str(tool["fn"](**args))
            except Exception as error:  # the model sees the error and can recover
                result = f"error: {error}"
        messages.append({"role": "assistant", "tool_call": reply})
        messages.append({"role": "tool", "content": result})
    return None, messages  # step limit reached

def scripted_model(messages):  # stands in for a real model
    last = messages[-1]
    if last["role"] == "user":
        return {"type": "tool_call", "name": "calculator",
                "arguments": {"expression": "17 * 23"}}
    return {"type": "answer", "text": f"17 x 23 = {last['content']}"}

answer, transcript = run_agent(scripted_model, "What is 17 times 23?")
assert answer == "17 x 23 = 391"
assert len(transcript) == 3

always_calls = lambda m: {"type": "tool_call", "name": "calculator",
                          "arguments": {"expression": "2 ** 999999"}}
answer, transcript = run_agent(always_calls, "Loop forever", max_steps=3)
assert answer is None                                   # the limit stopped it
assert transcript[-1]["content"] == "error: unsupported expression"
```

## Using a library

The Model Context Protocol lets you publish the same tool once for any MCP-capable application. With version 2 of the official Python SDK (`pip install mcp`), a server is a few lines. Version 1 called the same class `FastMCP`, a name you will still see in many tutorials.

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("calculator")

@mcp.tool()
def calculate(expression: str) -> str:
    """Evaluate + - * / arithmetic and return the result."""
    return str(calculator(expression))  # the safe function from above

if __name__ == "__main__":
    mcp.run()  # serves over stdio; register the script in your MCP client
```

## Common mistakes

- Vague tool descriptions: the model chooses tools from their names and descriptions, so say when to use each one and what it returns.
- No step limit or budget, so a confused agent loops until it runs out of money.
- Running model-supplied arguments directly through `eval`, a shell, or SQL without validation.
- Treating tool output or retrieved pages as instructions, which opens the door to prompt injection.
- Declaring an improvement from a handful of test tasks, when the interval above is wider than the change.

## Interview questions

1. How does a model decide which tool to call, and how can you influence that choice?
2. How would you stop an agent from looping forever or overspending?
3. An agent succeeds on 34 of 50 tasks. Is 38 of 50 after a change a real improvement?
4. What is the difference between a fixed workflow and an agent, and when would you choose each?

## Exercises

1. Add a search tool that returns canned documents, and make the scripted model use search and then the calculator.
2. Make the scripted model send a misspelled tool name first and check that it can recover from the error message.
3. Compute 95% intervals for 34 of 50 and for 340 of 500 successes and compare their widths.
