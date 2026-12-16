import asyncio
import websockets


REQUEST_ID = "ac97896d-e1e1-403d-ae33-ad46a9a127c8"


async def main():

    url = (
        f"ws://127.0.0.1:8765/api/v1/events/{REQUEST_ID}"
    )

    async with websockets.connect(url) as ws:

        print("CONNECTED")

        while True:

            message = await ws.recv()

            print(
                message
            )


asyncio.run(main())