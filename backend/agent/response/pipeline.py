from agent.actions.models import ActionRequest
from agent.actions.extractor import ActionExtractor
from agent.response.parser import ResponseParser
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter
from agent.actions.protocol import ActionProtocol


class ResponsePipeline:

    def __init__(self):
        self.parser = ResponseParser()
        self.extractor = ActionExtractor()
        self.semantic_analyzer = SemanticAnalyzer()
        self.intent_converter = IntentConverter()
        self.action_mapper = ActionMapper()

    def process(self, raw_response):
        structured_response = self.parser.parse(
            raw_response
        )

        explicit_actions = self._extract_explicit_actions(
            raw_response,
            structured_response,
        )

        if explicit_actions:
            actions = explicit_actions
            actions_are_normalized = False

            semantic_intent = self.semantic_analyzer.analyze(
                structured_response.explanation
            )

            structured_intent = self.intent_converter.convert(
                semantic_intent
            )
        else:
            semantic_intent = self.semantic_analyzer.analyze(
                structured_response.explanation
            )

            structured_intent = self.intent_converter.convert(
                semantic_intent
            )

            actions = self.action_mapper.map(
                structured_intent
            )
            actions_are_normalized = True

            if not actions:
                actions = self._extract_command_actions(
                    structured_response
                )
                actions_are_normalized = True

        if not actions_are_normalized:
            actions = ActionProtocol.normalize_many(
                actions
            )

        return {
            "response": structured_response,
            "actions": actions,
            "intent": structured_intent,
        }

    def _extract_explicit_actions(
        self,
        raw_response,
        structured_response,
    ) -> list[ActionRequest]:

        actions = []

        for action in structured_response.actions:
            if not isinstance(action.name, str):
                continue

            name = action.name.strip()

            if not name:
                continue

            parameters = action.parameters

            if not isinstance(parameters, dict):
                parameters = {}

            actions.append(
                ActionRequest(
                    name=name,
                    parameters=dict(parameters),
                )
            )

        if actions:
            return actions

        for action in self.extractor.extract(
            raw_response
        ):
            if isinstance(action, ActionRequest):
                actions.append(action)

        return actions

    def _extract_command_actions(
        self,
        structured_response,
    ) -> list[ActionRequest]:

        return [
            ActionRequest(
                name="command",
                parameters={
                    "command": command,
                },
            )
            for command in structured_response.commands
            if isinstance(command, str)
            and command.strip()
        ]


    def _normalize_actions(
            self,
            actions,
    ) -> list[ActionRequest]:

        return ActionProtocol.normalize_many(
            actions
        )


    def _freeze_parameters(
        self,
        parameters,
    ):

        return tuple(
            sorted(
                (
                    str(key),
                    self._freeze_value(value),
                )
                for key, value in parameters.items()
            )
        )

    def _freeze_value(
        self,
        value,
    ):

        if isinstance(value, dict):
            return self._freeze_parameters(
                value
            )

        if isinstance(
            value,
            (list, tuple),
        ):
            return tuple(
                self._freeze_value(item)
                for item in value
            )

        if isinstance(value, set):
            return tuple(
                sorted(
                    self._freeze_value(item)
                    for item in value
                )
            )

        return value
