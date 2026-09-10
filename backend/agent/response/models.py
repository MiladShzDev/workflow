from dataclasses import dataclass, field
from typing import Any


@dataclass
class CodeBlock:

    language: str = ""
    content: str = ""


@dataclass
class FileOperation:

    operation: str
    path: str
    content: str = ""


@dataclass
class ProviderAction:

    name: str
    parameters: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class StructuredProviderResponse:

    explanation: str = ""

    code_blocks: list[CodeBlock] = field(
        default_factory=list
    )

    commands: list[str] = field(
        default_factory=list
    )

    file_operations: list[FileOperation] = field(
        default_factory=list
    )

    actions: list[ProviderAction] = field(
        default_factory=list
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    raw: Any = None


    def to_dict(self) -> dict:

        return {
            "explanation": self.explanation,

            "code_blocks": [
                {
                    "language": item.language,
                    "content": item.content,
                }
                for item in self.code_blocks
            ],

            "commands": self.commands,

            "file_operations": [
                {
                    "operation": item.operation,
                    "path": item.path,
                    "content": item.content,
                }
                for item in self.file_operations
            ],

            "actions": [
                {
                    "name": item.name,
                    "parameters": item.parameters,
                }
                for item in self.actions
            ],

            "metadata": self.metadata,

            "raw": self.raw,
        }