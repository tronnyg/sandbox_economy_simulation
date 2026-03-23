import pandas as pd
import numpy as np
from mesa import Agent as MesaAgent
from mesa import Model as MesaModel
from mesa.datacollection import DataCollector
from mesa.time import RandomActivation


class ResourceGatheringAgent(MesaAgent):
    """Mesa agent that gathers resources using OFT/MVT-inspired decision logic."""

    def __init__(self, unique_id, model, region):
        super().__init__(model)
        self.agent_id = unique_id
        self.region = region
        self.inventory = {}
        self.current_resource = None
        self.turns_until_next_gather = 0

        if self.region.resources:
            self.current_resource = self.random.choice(list(self.region.resources.values()))
            self.region.update_agent_position(self.agent_id, self.current_resource.name)

        self.last_action = "idle"
        self.last_resource_name = None
        self.last_amount = 0

    @property
    def total_inventory(self):
        return sum(self.inventory.values())

    def evaluate_resource(self, resource):
        efficiency = resource.get_efficiency()
        competition = self.region.agent_counts.get(resource.name, 0)
        inventory_factor = 1 / (1 + self.total_inventory)
        noise = np.random.normal(0, 0.1)

        effective_reward = (resource.value * efficiency / (1 + competition)) * inventory_factor + noise

        handling_time = resource.gather_time
        switch_time = 0 if resource == self.current_resource else resource.switch_cost
        total_time = max(1, handling_time + switch_time)

        return effective_reward / total_time

    def choose_resource(self, candidate_resources):
        if not candidate_resources:
            return None

        resource_profits = [(res, self.evaluate_resource(res)) for res in candidate_resources]
        resource_profits.sort(key=lambda x: x[1], reverse=True)
        best_resource, _ = resource_profits[0]

        if self.current_resource is not None:
            current_profit = self.evaluate_resource(self.current_resource)
        else:
            current_profit = float("-inf")

        avg_profit = float(np.mean([p for _, p in resource_profits]))
        return best_resource if current_profit < avg_profit else self.current_resource

    def switch_resource(self, new_resource):
        if new_resource is None:
            self.current_resource = None
            return

        if new_resource != self.current_resource:
            self.current_resource = new_resource
            self.turns_until_next_gather = new_resource.switch_cost
            self.region.update_agent_position(self.agent_id, new_resource.name)

    def add_resource(self, resource_name, amount):
        if resource_name not in self.inventory:
            self.inventory[resource_name] = 0
        self.inventory[resource_name] += amount

    def gather(self):
        if self.current_resource is None:
            return 0

        gathered = self.current_resource.gather()
        self.add_resource(self.current_resource.name, gathered)
        self.turns_until_next_gather = self.current_resource.gather_time
        return gathered

    def step(self):
        self.last_action = "idle"
        self.last_resource_name = None
        self.last_amount = 0

        if self.turns_until_next_gather > 0:
            self.turns_until_next_gather -= 1
            if self.current_resource is not None:
                self.last_action = "wait"
                self.last_resource_name = self.current_resource.name
            return

        best_resource = self.choose_resource(list(self.region.resources.values()))
        if best_resource != self.current_resource:
            self.switch_resource(best_resource)

        gathered = self.gather()
        if self.current_resource is None:
            self.last_action = "idle"
            self.last_resource_name = None
        else:
            self.last_action = "gather" if gathered > 0 else "wait"
            self.last_resource_name = self.current_resource.name

        self.last_amount = int(gathered)


class ResourceSimulationModel(MesaModel):
    """Mesa model that manages scheduling, resource updates, and per-turn logging."""

    def __init__(self, region, num_agents=10):
        super().__init__()
        self.region = region
        self.schedule = RandomActivation(self)
        self.turn = 0
        self.resource_data = []
        self.agent_data = []
        self._last_turn_gathered = {name: 0 for name in self.region.resources.keys()}
        self._last_turn_respawned = {name: 0 for name in self.region.resources.keys()}

        self.datacollector = DataCollector(
            model_reporters={
                "Turn": lambda m: m.turn,
                "TotalBalance": lambda m: sum(r.current_amount for r in m.region.resources.values()),
                "TotalGathered": lambda m: sum(m._last_turn_gathered.values()),
                "TotalRespawned": lambda m: sum(m._last_turn_respawned.values()),
                "ActivePatches": lambda m: sum(1 for c in m.region.agent_counts.values() if c > 0),
            },
            agent_reporters={
                "Turn": lambda a: a.model.turn,
                "Action": "last_action",
                "Resource": "last_resource_name",
                "Amount": "last_amount",
                "InventoryTotal": lambda a: a.total_inventory,
                "CurrentPatch": lambda a: a.current_resource.name if a.current_resource is not None else None,
                "Cooldown": "turns_until_next_gather",
            },
        )

        for agent_id in range(num_agents):
            agent = ResourceGatheringAgent(agent_id, self, self.region)
            self.schedule.add(agent)

    def step(self):
        self.turn += 1
        turn_gathered = {name: 0 for name in self.region.resources.keys()}
        turn_respawned = {name: 0 for name in self.region.resources.keys()}

        self.schedule.step()

        for agent in self.schedule.agents:
            if agent.last_resource_name is not None:
                turn_gathered[agent.last_resource_name] += agent.last_amount

            self.agent_data.append(
                {
                    "Turn": self.turn,
                    "Agent": agent.agent_id,
                    "Action": agent.last_action,
                    "Resource": agent.last_resource_name,
                    "Amount": agent.last_amount,
                }
            )

        respawned_amounts = self.region.respawn()
        for resource_name, respawned in respawned_amounts.items():
            turn_respawned[resource_name] += respawned

        self._last_turn_gathered = turn_gathered
        self._last_turn_respawned = turn_respawned

        # Collect Mesa-native model/agent traces for experiment workflows.
        self.datacollector.collect(self)

        for name, resource in self.region.resources.items():
            self.resource_data.append(
                {
                    "Turn": self.turn,
                    "Resource": name,
                    "Gathered": turn_gathered[name],
                    "Respawned": turn_respawned[name],
                    "Balance": resource.current_amount,
                }
            )


class Simulation:
    def __init__(self, region, num_agents=10, turns=100):
        self.region = region
        self.turns = turns
        self.model = ResourceSimulationModel(region=region, num_agents=num_agents)
        self.agents = self.model.schedule.agents

        self.resource_data = []
        self.agent_data = []
        self.df_resources = None
        self.df_agents = None
        self.df_mesa_model = None
        self.df_mesa_agents = None

    def run(self):
        for _ in range(self.turns):
            self.model.step()

        self.resource_data = self.model.resource_data
        self.agent_data = self.model.agent_data
        self.df_resources = pd.DataFrame(self.resource_data)
        self.df_agents = pd.DataFrame(self.agent_data)
        self.df_mesa_model = self.model.datacollector.get_model_vars_dataframe().reset_index(drop=True)
        self.df_mesa_agents = self.model.datacollector.get_agent_vars_dataframe().reset_index()

        # Normalize Mesa collector index naming for stable downstream analysis.
        if "Step" in self.df_mesa_agents.columns:
            self.df_mesa_agents = self.df_mesa_agents.rename(columns={"Step": "MesaStep"})
        if "AgentID" in self.df_mesa_agents.columns:
            self.df_mesa_agents = self.df_mesa_agents.rename(columns={"AgentID": "Agent"})