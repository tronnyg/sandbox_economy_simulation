import numpy as np
from enum import Enum

class Region:

    def __init__(self, name, max_players, resources, region_modifiers=None):
        """
        name: str
        max_players: int
        resources: list of Resource objects
        region_modifiers: dict {Resource.name: base_modifier}
        """
        self.name = name
        self.max_players = max_players
        self.resources = {res.name: res for res in resources}

        # base region modifier (per resource)
        self.region_modifiers = region_modifiers or {res.name: 1.0 for res in resources}

        # Track agent positions {agent_id: resource_name}
        self.agent_positions = {}

        # Count of agents at each resource {resource_name: count}
        self.agent_counts = {res.name: 0 for res in resources}

        # Generate initial stock for all resources
        for res_name, res in self.resources.items():
            if getattr(res, "_has_preset_current_amount", False):
                continue
            res.generate_initial()

    def update_agent_position(self, agent_id, resource_name):
        """
        Update agent position and agent_counts for competition
        """
        # Remove from previous resource
        prev_resource = self.agent_positions.get(agent_id)
        if prev_resource:
            self.agent_counts[prev_resource] -= 1

        # Update position
        self.agent_positions[agent_id] = resource_name
        self.agent_counts[resource_name] += 1

    def get_region_modifier(self, resource_name):
        """
        Returns the modified region modifier for a resource, factoring in competition
        """
        base_modifier = self.region_modifiers.get(resource_name, 1.0)
        competition = self.agent_counts.get(resource_name, 0)
        # Simple competition adjustment: more agents -> lower effective modifier
        effective_modifier = base_modifier / (1 + competition)
        return effective_modifier

    def respawn(self):
        """
        Calls respawn on all resources, using the effective region modifier
        """
        respawned_amounts = {}
        for res_name, res in self.resources.items():
            modifier = self.get_region_modifier(res_name)
            amount = res.respawn(region_modifier=modifier)
            respawned_amounts[res_name] = amount
        return respawned_amounts

    def available_resources(self):
        return {name: res.current_amount for name, res in self.resources.items()}

    def is_full(self, current_players):
        return current_players >= self.max_players

    def get_resource(self, name):
        return self.resources.get(name)

    def print_resources(self):

        print(f"\nRegion: {self.name}")

        for resource in self.resources.values():
            print(f"{resource.name}: {resource.current_amount}")