from datetime import datetime

from agent.router.provider_registry import get_provider
from agent.storage.providers.session_store import ProviderSessionStore


class SessionManager:

    def __init__(self):

        self.sessions = {}

        self.store = ProviderSessionStore()


    def get_session(
        self,
        provider_name: str,
    ):

        if provider_name in self.sessions:
            return self.sessions[provider_name]


        provider = get_provider(
            provider_name
        )

        if provider is None:
            return None


        self.sessions[provider_name] = provider

        return provider


    def attach(
        self,
        provider_name: str,
        controller,
    ):

        provider = self.get_session(
            provider_name
        )

        if provider is None:
            return False


        provider.attach(
            controller
        )


        self.store.save(
            provider_name,
            {
                "provider": provider_name,
                "connected": True,
                "login_time": datetime.utcnow().isoformat(),
            }
        )


        return True


    def status(
        self,
        provider_name: str,
    ):

        provider = self.get_session(
            provider_name
        )

        if provider is None:
            return None


        status = provider.status()


        stored = self.store.load(
            provider_name
        )


        if stored:
            status["session"] = stored


        return status
