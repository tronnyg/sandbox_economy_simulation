import numpy as np

class Resource:
    def __init__(self, name, min_amount, max_amount, respawnable=False, max_gather_fraction=0.02, gather_time=1, value=1, switch_cost=0):
        """
        name: str
        min_amount/max_amount: amount generated per spawn
        respawnable: True/False
        respawn_turns: if respawnable, how many turns it takes to respawn
        respawn_fraction: fraction of missing amount to respawn
        max_gather_fraction: maximum fraction of resource that can be gathered in one turn
        gather_time: time required to gather the resource
        value: value of the resource
        switch_cost: cost of switching resources
        """
        self.name = name
        self.min_amount = min_amount
        self.max_amount = max_amount
        self.current_amount = 0
        self.respawnable = respawnable
        self.turn_counter = 0
        self.max_gather_fraction = max_gather_fraction
        self.gather_time = gather_time
        self.value = value
        self.switch_cost = switch_cost
    
    def generate_initial(self):
        """Generates initial amount as a fraction of max_amount."""
        fraction = np.random.uniform(0.55, 1.0) # Start with a higher fraction to ensure more resources at the beginning
        self.current_amount = int(self.max_amount * fraction)

    def respawn(self, region_modifier=1.0):
        """Continuous respawn based on efficiency and resource value."""
        if not self.respawnable or self.current_amount >= self.max_amount:
            return 0

        # Depletion-adjusted growth
        efficiency = self.get_efficiency()  # less efficiency if heavily depleted

        # Value-adjusted growth: high-value resources grow slower
        value_factor = 1.0 / (1 + self.value)

        # Calculate respawn amount for this turn
        missing = self.max_amount - self.current_amount
        respawn_amount = int(missing * efficiency * value_factor * region_modifier)

        # Minimum deterministic growth so resource never completely stalls
        respawn_amount = max(respawn_amount, 1) if missing > 0 else 0

        self.current_amount += respawn_amount
        return respawn_amount

    def gather(self):
        if self.current_amount <= 0:
            return 0

        # Step 1: max allowed gather
        max_gather = max(1, int(self.current_amount * self.max_gather_fraction))

        # Step 2: base random amount
        base_amount = np.random.randint(1, max_gather + 1)

        # Step 3: apply soft efficiency
        efficiency = self.get_efficiency()
        gathered = int(base_amount * efficiency)

        # Step 4: enforce minimum gather (VERY IMPORTANT)
        gathered = max(1, gathered)

        # Step 5: clamp to available
        gathered = min(gathered, self.current_amount)

        # Step 6: apply depletion
        self.current_amount -= gathered

        return gathered

    def get_efficiency(self):
        if self.max_amount == 0:
            return 0
        
        ratio = self.current_amount / self.max_amount
        
        return ratio ** 0.5