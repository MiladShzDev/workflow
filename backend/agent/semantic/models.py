from dataclasses import dataclass, field
from typing import Any


@dataclass
class Operation:

    type: str

    parameters: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class ProviderIntent:

    intent: str

    requires_execution: bool

    operations: list[Operation] = field(
        default_factory=list
    )

    commands: list[str] = field(
        default_factory=list
    )

    explanation: str = ""

    metadata: dict[str, Any] = field(
        default_factory=dict
    )


    def to_dict(self) -> dict:

        return {
            "intent": self.intent,
            "requires_execution": self.requires_execution,
            "operations": [
                {
                    "type": operation.type,
                    "parameters": operation.parameters,
                }
                for operation in self.operations
            ],
            "commands": self.commands,
            "explanation": self.explanation,
            "metadata": self.metadata,
        }


@dataclass
class SemanticOperation:

    name: str

    parameters: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class StructuredIntent:

    intent: str

    requires_execution: bool

    operations: list[SemanticOperation] = field(
        default_factory=list
    )

    explanation: str = ""

    metadata: dict[str, Any] = field(
        default_factory=dict
    )


    def to_dict(self) -> dict:

        return {
            "intent": self.intent,
            "requires_execution": self.requires_execution,
            "operations": [
                {
                    "name": operation.name,
                    "parameters": operation.parameters,
                }
                for operation in self.operations
            ],
            "explanation": self.explanation,
            "metadata": self.metadata,
        }