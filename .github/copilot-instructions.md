# Copilot instructions for The Forsaken Tenet

Use the same repository context as all other development agents:

- Start with [AGENTS.md](../AGENTS.md) to find the relevant owner documents.
- Follow the [engineering rules](../docs/ENGINEERING_RULES.md) and
  [agent workflow](../docs/AGENT_WORKFLOW.md); do not infer new gameplay rules.
- Preserve [runtime boundaries](../docs/ARCHITECTURE.md), existing public
  contracts, and the [test and CI expectations](../tests/README.md).

Prefer the existing core APIs, normalized Pygame lifecycle, absolute
cross-package imports, and project virtual environment. Use the domain owner
documents for design decisions rather than maintaining duplicate rules here.
