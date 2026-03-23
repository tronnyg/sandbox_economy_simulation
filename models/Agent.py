import numpy as np

class Agent:
    def __init__(self, agent_id, region):
        self.agent_id = agent_id
        self.region = region

        # Inventory: {resource_name: amount}
        self.inventory = {}
        # Pick a random starting resource if available
        if self.region.resources:
            self.current_resource = np.random.choice(list(self.region.resources.values()))
            # Optional: start with 0 cooldown
            self.turns_until_next_gather = 0

        # Tracking turns for handling time and switching
        self.turns_until_next_gather = 0  # cooldown after gathering or switching

    @property
    def total_inventory(self):
        """Sum of all inventory items"""
        return sum(self.inventory.values())
    
    def act(self):
        """
        Main agent action per turn:
        1. Choose best resource
        2. Switch if necessary
        3. Gather if able
        """
        # If busy, do NOTHING except countdown
        if self.turns_until_next_gather > 0:
            self.turns_until_next_gather -= 1
            return 0
        # Decide which resource to target
        best_resource = self.choose_resource(list(self.region.resources.values()))
        if best_resource != self.current_resource:
            self.switch_resource(best_resource)
            
        # Attempt to gather
        return self.gather()
    
    # ---------- Decision Logic ----------
    def evaluate_resource(self, resource):
        """
        Calculate expected yield per turn for a resource using:
        - Efficiency
        - Competition
        - State-dependent utility
        - FDDM stochastic noise
        - Handling + switch time
        """
        # Step 1: Efficiency
        efficiency = resource.get_efficiency()

        # Step 2: Competition
        competition = self.region.agent_counts.get(resource.name, 0)

        # Step 3: State-dependent utility (diminishing returns)
        inventory_factor = 1 / (1 + self.total_inventory)

        # Step 4: FDDM stochastic noise
        sigma = 0.1  # noise magnitude
        noise = np.random.normal(0, sigma)

        # Step 5: Adjusted reward
        effective_reward = (resource.value * efficiency / (1 + competition)) * inventory_factor + noise

        # Step 6: Time cost
        handling_time = resource.gather_time
        switch_time = 0 if resource == self.current_resource else resource.switch_cost
        total_time = handling_time + switch_time

        # Step 7: Profitability
        profitability = effective_reward / total_time

        return profitability
    
    def choose_resource(self, candidate_resources):
        """
        Select the resource with the highest expected profitability.
        Uses MVT: switch only if current patch yield < average environmental yield.
        """
        # Step 1: Evaluate all resources
        resource_profits = [(res, self.evaluate_resource(res)) for res in candidate_resources]

        # Step 2: Sort by profitability descending
        resource_profits.sort(key=lambda x: x[1], reverse=True)
        best_resource, best_profit = resource_profits[0]

        # Step 3: Compute current patch profitability
        if self.current_resource is not None:
            current_profit = self.evaluate_resource(self.current_resource)
        else:
            current_profit = float('-inf')

        # Step 4: Compute average environmental profitability
        avg_profit = np.mean([p for _, p in resource_profits])

        # Step 5: MVT leaving condition
        if current_profit < avg_profit:
            return best_resource
        else:
            return self.current_resource
    
    def switch_resource(self, new_resource):
        """
        Move to a new resource. Apply switch_cost (idle turns).
        """
        if new_resource != self.current_resource:
            self.current_resource = new_resource
            self.turns_until_next_gather = new_resource.switch_cost
            # Update region tracking
            self.region.update_agent_position(self.agent_id, new_resource.name)

    # ---------- Inventory Management ----------
    def add_resource(self, resource_name, amount):
        """
        Add resource to inventory
        """
        if resource_name not in self.inventory:
            self.inventory[resource_name] = 0
        
        self.inventory[resource_name] += amount

    def remove_resource(self, resource_name, amount):
        """
        Remove resource from inventory (for future trading)
        """
        if resource_name not in self.inventory:
            return 0
        
        removed = min(amount, self.inventory[resource_name])
        self.inventory[resource_name] -= removed

        return removed
    
    def gather(self):
        """
        Attempt to gather from the current resource.
        Respect gather_time and current efficiency.
        """
        if self.turns_until_next_gather > 0:
            self.turns_until_next_gather -= 1
            return 0  # Agent is busy switching or handling previous batch

        if self.current_resource is None:
            return 0

        # Calculate max batch to gather
        gathered = self.current_resource.gather()

        # Add to inventory
        self.add_resource(self.current_resource.name, gathered)

        # Set gather cooldown
        self.turns_until_next_gather = self.current_resource.gather_time

        return gathered