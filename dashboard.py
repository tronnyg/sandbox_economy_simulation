import pandas as pd
import plotly.express as px
import streamlit as st


class SimulationDashboard:
    """Reusable Streamlit dashboard for analyzing a completed simulation run."""

    def __init__(self, simulation):
        if simulation.df_resources is None or simulation.df_agents is None:
            raise ValueError("Simulation must be executed before creating the dashboard")

        self.simulation = simulation
        self.df_resources = simulation.df_resources.copy()
        self.df_agents = simulation.df_agents.copy()

        # Internal state set by sidebar/filter steps.
        self.selected_resources = []
        self.selected_agents = []
        self.turn_range = (0, 0)
        self.filtered_resources = self.df_resources.copy()
        self.filtered_agents = self.df_agents.copy()

    def render(self):
        """Main entry point for rendering the full dashboard."""
        self._set_page_config()

        st.title("Simulation Analytics Dashboard")
        st.caption("Reusable analytics for any completed simulation run")

        self._render_sidebar()
        self._filter_data()

        overview_tab, behavior_tab, inventory_tab, metrics_tab, raw_tab = st.tabs(
            ["Overview", "Agent Behavior", "Inventory", "Metrics", "Raw Data"]
        )

        with overview_tab:
            self._render_overview()

        with behavior_tab:
            self._render_agent_behavior()

        with inventory_tab:
            self._render_inventory()

        with metrics_tab:
            self._render_metrics()

        with raw_tab:
            self._render_raw_data()

    def _set_page_config(self):
        # Streamlit only allows set_page_config once per app.
        try:
            st.set_page_config(page_title="Simulation Dashboard", layout="wide")
        except Exception:
            pass

    def _render_sidebar(self):
        st.sidebar.header("Global Filters")

        all_resources = sorted(self.df_resources["Resource"].dropna().unique().tolist())
        all_agents = sorted(self.df_agents["Agent"].dropna().unique().tolist())

        self.selected_resources = st.sidebar.multiselect(
            "Resources",
            options=all_resources,
            default=all_resources,
        )

        self.selected_agents = st.sidebar.multiselect(
            "Agents",
            options=all_agents,
            default=all_agents,
        )

        min_turn = int(min(self.df_resources["Turn"].min(), self.df_agents["Turn"].min()))
        max_turn = int(max(self.df_resources["Turn"].max(), self.df_agents["Turn"].max()))

        st.sidebar.markdown("**Turn Range**")
        turn_col_start, turn_col_end = st.sidebar.columns(2)

        start_turn = turn_col_start.number_input(
            "Start Turn",
            min_value=min_turn,
            max_value=max_turn,
            value=min_turn,
            step=1,
        )
        end_turn = turn_col_end.number_input(
            "End Turn",
            min_value=min_turn,
            max_value=max_turn,
            value=max_turn,
            step=1,
        )

        start_turn = int(start_turn)
        end_turn = int(end_turn)
        if start_turn > end_turn:
            start_turn, end_turn = end_turn, start_turn

        self.turn_range = (start_turn, end_turn)

    def _filter_data(self):
        start_turn, end_turn = self.turn_range

        resources = self.df_resources[
            (self.df_resources["Turn"] >= start_turn)
            & (self.df_resources["Turn"] <= end_turn)
            & (self.df_resources["Resource"].isin(self.selected_resources))
        ]

        agents = self.df_agents[
            (self.df_agents["Turn"] >= start_turn)
            & (self.df_agents["Turn"] <= end_turn)
            & (self.df_agents["Agent"].isin(self.selected_agents))
        ]

        # Keep records that reference selected resources plus idle rows with no resource.
        agents = agents[
            agents["Resource"].isin(self.selected_resources) | agents["Resource"].isna()
        ]

        self.filtered_resources = resources
        self.filtered_agents = agents

    def _render_overview(self):
        st.subheader("Resource Trends")

        if self.filtered_resources.empty:
            st.info("No resource records available for current filters.")
            return

        balance = (
            self.filtered_resources.groupby(["Turn", "Resource"], as_index=False)["Balance"].sum()
        )
        gathered = (
            self.filtered_resources.groupby(["Turn", "Resource"], as_index=False)["Gathered"].sum()
        )
        respawned = (
            self.filtered_resources.groupby(["Turn", "Resource"], as_index=False)["Respawned"].sum()
        )

        fig_balance = px.line(
            balance,
            x="Turn",
            y="Balance",
            color="Resource",
            title="Resource Balance Over Time",
        )
        st.plotly_chart(fig_balance, use_container_width=True)

        fig_gathered = px.line(
            gathered,
            x="Turn",
            y="Gathered",
            color="Resource",
            title="Gathered Per Turn",
        )
        st.plotly_chart(fig_gathered, use_container_width=True)

        fig_respawned = px.line(
            respawned,
            x="Turn",
            y="Respawned",
            color="Resource",
            title="Respawned Per Turn",
        )
        st.plotly_chart(fig_respawned, use_container_width=True)

    def _render_agent_behavior(self):
        st.subheader("Agent Behavior")

        if self.filtered_agents.empty:
            st.info("No agent records available for current filters.")
            return

        action_counts = (
            self.filtered_agents.groupby(["Turn", "Action"], as_index=False)
            .size()
            .rename(columns={"size": "Count"})
        )

        fig_actions = px.line(
            action_counts,
            x="Turn",
            y="Count",
            color="Action",
            markers=True,
            title="Agent Actions Over Time",
        )
        st.plotly_chart(fig_actions, use_container_width=True)

        st.markdown("### Filtered Agent Events")
        st.dataframe(self.filtered_agents, use_container_width=True)

    def _render_inventory(self):
        st.subheader("Final Inventory by Agent")

        gathered_events = self.filtered_agents[
            (self.filtered_agents["Action"] == "gather")
            & (self.filtered_agents["Amount"] > 0)
            & (self.filtered_agents["Resource"].notna())
        ]

        if gathered_events.empty:
            st.info("No gathered inventory in current filter window.")
            return

        inventory_df = gathered_events.pivot_table(
            index="Agent",
            columns="Resource",
            values="Amount",
            aggfunc="sum",
            fill_value=0,
        )

        inventory_df = inventory_df.reset_index()

        st.dataframe(inventory_df, use_container_width=True)

        melted = inventory_df.melt(id_vars=["Agent"], var_name="Resource", value_name="Amount")
        fig_inventory = px.bar(
            melted,
            x="Agent",
            y="Amount",
            color="Resource",
            title="Inventory Composition by Agent",
            barmode="stack",
        )
        st.plotly_chart(fig_inventory, use_container_width=True)

    def _render_metrics(self):
        st.subheader("High-Level Metrics")

        if self.filtered_resources.empty and self.filtered_agents.empty:
            st.info("No records available for current filters.")
            return

        total_gathered = float(self.filtered_resources["Gathered"].sum()) if not self.filtered_resources.empty else 0.0
        total_respawned = float(self.filtered_resources["Respawned"].sum()) if not self.filtered_resources.empty else 0.0
        avg_balance = float(self.filtered_resources["Balance"].mean()) if not self.filtered_resources.empty else 0.0

        turns = self.filtered_resources["Turn"].nunique() if not self.filtered_resources.empty else 0
        efficiency = (total_gathered / turns) if turns > 0 else 0.0

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Gathered", f"{total_gathered:,.0f}")
        col2.metric("Total Respawned", f"{total_respawned:,.0f}")
        col3.metric("Average Resource Balance", f"{avg_balance:,.2f}")
        col4.metric("Efficiency (Gathered/Turn)", f"{efficiency:,.2f}")

        metric_col1, metric_col2 = st.columns(2)

        with metric_col1:
            by_resource = (
                self.filtered_resources.groupby("Resource", as_index=False)[["Gathered", "Respawned"]].sum()
                if not self.filtered_resources.empty
                else pd.DataFrame(columns=["Resource", "Gathered", "Respawned"])
            )
            if not by_resource.empty:
                gathered_bar = px.bar(
                    by_resource,
                    x="Resource",
                    y="Gathered",
                    title="Total Gathered per Resource",
                )
                st.plotly_chart(gathered_bar, use_container_width=True)

                respawned_bar = px.bar(
                    by_resource,
                    x="Resource",
                    y="Respawned",
                    title="Total Respawned per Resource",
                )
                st.plotly_chart(respawned_bar, use_container_width=True)
            else:
                st.info("No resource metrics available.")

        with metric_col2:
            actions_per_agent = (
                self.filtered_agents.groupby("Agent", as_index=False)
                .size()
                .rename(columns={"size": "Actions"})
                if not self.filtered_agents.empty
                else pd.DataFrame(columns=["Agent", "Actions"])
            )

            if not actions_per_agent.empty:
                fig_actions_per_agent = px.bar(
                    actions_per_agent,
                    x="Agent",
                    y="Actions",
                    title="Total Actions per Agent",
                )
                st.plotly_chart(fig_actions_per_agent, use_container_width=True)
            else:
                st.info("No agent metrics available.")

    def _render_raw_data(self):
        st.subheader("Raw Data")

        st.markdown("### Resources Data")
        st.dataframe(self.filtered_resources, use_container_width=True)

        st.markdown("### Agent Data")
        st.dataframe(self.filtered_agents, use_container_width=True)


"""
Example Usage:

from simulation import Simulation
from dashboard import SimulationDashboard

sim = Simulation(region, num_agents=50, turns=500)
sim.run()

dashboard = SimulationDashboard(sim)
dashboard.render()
"""
