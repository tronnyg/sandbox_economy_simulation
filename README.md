# Emergent Economic Systems Simulation

## Overview

This project explores how complex economic behaviour can emerge from simple rules in player-driven virtual environments. The goal is to design and analyze a simulation of economic interactions between autonomous agents in a sandbox-style world.

The long-term vision includes resource gathering, production, trade, and market dynamics. Through repeated experiments, the project investigates how different economic parameters influence stability, resource distribution, and systemic behaviour.

This repository is part of an ongoing research effort in emergent systems and agent-based economic modelling.

## Objectives

The main objectives of this project are:

- Design a modular agent-based simulation of a player-driven economy.
- Model resource generation, exchange behaviour, and eventually full market dynamics.
- Simulate autonomous agents with probabilistic, state-aware decision-making.
- Analyze emergent behaviour with quantitative metrics and visual analytics.
- Run experiments to evaluate how parameter changes affect system balance.

## Key Concepts

The simulation explores concepts from economics, game design, and complex systems:

- Agent-based modelling
- Emergent economic behaviour
- Resource scarcity and renewal
- Competition and patch selection
- Wealth and inventory distribution
- Supply-demand and price formation (roadmap)

## Quick Start

1. Create and activate an environment.
2. Install dependencies.
3. Run the Streamlit app.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run main.py
```

Main runtime entry points:

- [main.py](main.py)
- [dashboard.py](dashboard.py)
- [simulation/simulation.py](simulation/simulation.py)

## What Is Implemented Now

- JSON-driven world configuration with reusable templates and patch overrides.
- Turn-based agent gathering simulation with per-turn tracking.
- Region competition-aware respawn modifiers.
- Streamlit analytics dashboard with filters, tabs, KPIs, charts, and raw tables.

Key implementation files:

- [world/world_loader.py](world/world_loader.py)
- [world/resources/resource_definitions.json](world/resources/resource_definitions.json)
- [world/regions/starter_region.json](world/regions/starter_region.json)
- [models/Agent.py](models/Agent.py)
- [models/Resource.py](models/Resource.py)
- [models/Region.py](models/Region.py)
- [dashboard.py](dashboard.py)

## Architecture At A Glance

| Stage | Purpose | Primary File |
|---|---|---|
| World loading | Build runtime model objects from JSON definitions | [world/world_loader.py](world/world_loader.py) |
| Simulation | Execute turns and generate analytics dataframes | [simulation/simulation.py](simulation/simulation.py) |
| Visualization | Render interactive analytics for any completed run | [dashboard.py](dashboard.py) |
| App orchestration | Wire loader + simulation + dashboard | [main.py](main.py) |

## Simulation Loop (Current)

Each turn currently follows this flow:

1. Each agent chooses a target resource patch and acts.
2. Gathered amounts are recorded per resource.
3. Region applies respawn updates to each patch.
4. Per-turn resource and agent records are appended.
5. Final DataFrames are created for dashboard analysis.

## World Configuration Model

Design goal: fast balancing changes without touching simulation code.

- Templates define shared resource defaults in [world/resources/resource_definitions.json](world/resources/resource_definitions.json).
- Regions define concrete patch instances in [world/regions/starter_region.json](world/regions/starter_region.json).
- Loader merges templates and patch overrides in [world/world_loader.py](world/world_loader.py).

Benefits:

- Reuse one resource type across multiple regions.
- Create multiple patches of the same resource in one region.
- Override only what changes per patch.

## Dashboard Overview

The Streamlit dashboard in [dashboard.py](dashboard.py) is simulation-agnostic and works with any run that produces:

- simulation.df_resources
- simulation.df_agents

Dashboard sections:

- Overview: Balance, gathered, and respawned trends over time
- Agent Behavior: Action patterns over time and filtered event table
- Inventory: Per-agent final inventory table and stacked composition chart
- Metrics: High-level KPIs, resource totals, and actions per agent
- Raw Data: Filtered resource and agent tables

## Relevant Notebooks

Recommended reading order:

1. [notebooks/simulation_setup.ipynb](notebooks/simulation_setup.ipynb): system setup, world schema, and runtime flow.
2. [notebooks/resource_generation_model.ipynb](notebooks/resource_generation_model.ipynb): resource spawn and respawn behaviour.
3. [notebooks/region_model.ipynb](notebooks/region_model.ipynb): region modifiers and patch-level dynamics.
4. [notebooks/agents_model.ipynb](notebooks/agents_model.ipynb): agent decision behaviour.
5. [notebooks/experiments.ipynb](notebooks/experiments.ipynb): comparative experiments and scenario analysis.

## Current Feature Summary

Done now:

- Streamlit dashboard integration end to end.
- World folder based definitions for resources and regions.
- Patch-based region modelling with overrides.
- Per-turn analytics data captured for resources and agents.

Still to come:

- Explicit market pricing and supply-demand feedback loop.
- Agent-to-agent trade transactions.
- Multi-region routing and movement economics.
- Production pipelines and downstream goods.

