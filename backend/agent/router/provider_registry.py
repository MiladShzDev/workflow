from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.perplexity_web import PerplexityWebProvider


class ProviderRegistry:

    def __init__(self):

        self.providers = {

            "chatgpt_web": ChatGPTWebProvider(),

            "claude_web": ClaudeWebProvider(),

            "gemini_web": GeminiWebProvider(),

            "copilot_web": CopilotWebProvider(),

            "perplexity_web": PerplexityWebProvider(),

        }


    def get(
        self,
        name: str,
    ):

        return self.providers.get(
            name
        )


    def all(
        self,
    ):

        return list(
            self.providers.values()
        )


    def by_capability(
        self,
        capability: str,
    ):

        result = []

        for provider in self.providers.values():

            if capability in provider.capabilities():

                result.append(
                    provider
                )


        return result


_registry = ProviderRegistry()



def get_provider(
    name: str,
):

    return _registry.get(
        name
    )



def get_all_providers():

    return _registry.all()



def get_providers_for_capability(
    capability: str,
):

    return _registry.by_capability(
        capability
    )
