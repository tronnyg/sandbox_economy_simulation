import json
from pathlib import Path

from models.Region import Region
from models.Resource import Resource


class WorldLoader:
	"""Loads world definitions and builds Region/Resource model instances."""

	def __init__(self, world_dir="world"):
		self.world_dir = Path(world_dir)
		self.resources_file = self.world_dir / "resources" / "resource_definitions.json"
		self.regions_dir = self.world_dir / "regions"
		self.resource_definitions = self._load_resource_definitions()

	def _load_json_file(self, file_path):
		with file_path.open("r", encoding="utf-8") as file_handle:
			return json.load(file_handle)

	def _load_resource_definitions(self):
		if not self.resources_file.exists():
			raise FileNotFoundError(f"Missing resource definitions file: {self.resources_file}")

		data = self._load_json_file(self.resources_file)
		if not isinstance(data, dict) or not data:
			raise ValueError("resource_definitions.json must be a non-empty JSON object")

		return data

	def list_available_regions(self):
		if not self.regions_dir.exists():
			return []

		return sorted(path.stem for path in self.regions_dir.glob("*.json"))

	def _build_resource_from_patch(self, patch):
		resource_type = patch.get("resource_type")
		if not resource_type:
			raise ValueError("Each patch must define 'resource_type'")

		template = self.resource_definitions.get(resource_type)
		if template is None:
			raise ValueError(f"Unknown resource_type '{resource_type}' in patch")

		patch_id = patch.get("patch_id")
		if not patch_id:
			raise ValueError("Each patch must define unique 'patch_id'")

		merged = dict(template)
		merged.update(patch)

		resource_name = merged.get("name", patch_id)
		resource = Resource(
			name=resource_name,
			min_amount=merged["min_amount"],
			max_amount=merged["max_amount"],
			respawnable=merged.get("respawnable", False),
			max_gather_fraction=merged.get("max_gather_fraction", 0.02),
			gather_time=merged.get("gather_time", 1),
			value=merged.get("value", 1),
			switch_cost=merged.get("switch_cost", 0),
		)

		if "current_amount" in merged:
			current_amount = int(merged["current_amount"])
			resource.current_amount = max(0, min(current_amount, resource.max_amount))
			resource._has_preset_current_amount = True

		return resource

	def load_region(self, region_id):
		region_file = self.regions_dir / f"{region_id}.json"
		if not region_file.exists():
			raise FileNotFoundError(f"Region file not found: {region_file}")

		region_data = self._load_json_file(region_file)

		region_name = region_data["name"]
		max_players = region_data.get("max_players", 100)
		patches = region_data.get("patches", [])
		if not patches:
			raise ValueError(f"Region '{region_id}' must define at least one patch")

		resources = []
		region_modifiers = {}

		for patch in patches:
			resource = self._build_resource_from_patch(patch)
			if resource.name in region_modifiers:
				raise ValueError(
					f"Duplicate patch/resource name '{resource.name}' in region '{region_id}'"
				)

			resources.append(resource)
			region_modifiers[resource.name] = float(patch.get("region_modifier", 1.0))

		return Region(
			name=region_name,
			max_players=max_players,
			resources=resources,
			region_modifiers=region_modifiers,
		)
