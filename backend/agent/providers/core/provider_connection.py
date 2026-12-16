from datetime import datetime


class ProviderConnection:

    def __init__(
        self,
        provider_name: str,
    ):
        self.provider_name = provider_name

        self.connected = False

        self.controller = None

        self.login_time = None


    def connect(
        self,
        controller,
    ):

        self.controller = controller

        self.connected = True

        self.login_time = datetime.utcnow().isoformat()


    def disconnect(self):

        self.controller = None

        self.connected = False


    def status(self):

        return {
            "provider": self.provider_name,
            "connected": self.connected,
            "login_time": self.login_time,
        }


    def get_controller(self):

        return self.controller