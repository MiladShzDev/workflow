"""Safe orchestration for inspected GGUF metadata and advisory resource planning."""

from dataclasses import dataclass

from agent.inference.gguf_parser import GGUFMetadata, GGUFMetadataParser, GGUFParseError
from agent.inference.inspector import ModelInspector
from agent.inference.models import ModelFormat, ModelInspection, ResourceEstimate, SystemProfile
from agent.inference.planner import ResourcePlanner


@dataclass(frozen=True, slots=True)
class GGUFPlanningResult:
    inspection: ModelInspection
    metadata: GGUFMetadata
    estimate: ResourceEstimate


class GGUFPlanningService:
    """Enforce approved-root inspection before parsing untrusted GGUF metadata."""

    def __init__(
        self,
        inspector: ModelInspector,
        parser: GGUFMetadataParser | None = None,
        planner: ResourcePlanner | None = None,
    ):
        self._inspector = inspector
        self._parser = parser or GGUFMetadataParser()
        self._planner = planner or ResourcePlanner()

    def inspect_and_estimate(
        self, path: str, profile: SystemProfile
    ) -> GGUFPlanningResult:
        inspection = self._inspector.inspect_model(path)
        if not inspection.runnable_candidate or inspection.format is not ModelFormat.GGUF:
            raise GGUFParseError(
                f"Model inspection rejected metadata parsing: {inspection.reason_code}"
            )

        # Only the canonical resolved path returned by the approved-root inspector
        # is passed to the parser; arbitrary caller paths never reach the parser.
        metadata = self._parser.parse(inspection.path)
        estimate = self._planner.estimate_resources(inspection, profile, metadata)
        return GGUFPlanningResult(inspection, metadata, estimate)
