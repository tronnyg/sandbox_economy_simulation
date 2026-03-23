from dashboard import SimulationDashboard
from simulation.simulation import Simulation
from world.world_loader import WorldLoader

def main():
    world_loader = WorldLoader(world_dir="world")
    region = world_loader.load_region("starter_region")

    # ---------- Simulation ----------
    sim = Simulation(region=region, num_agents=50, turns=1000)
    sim.run()

    # ---------- Dashboard ----------
    dashboard = SimulationDashboard(sim)
    dashboard.render()
if __name__ == "__main__":
    main()