import asyncio
from typing import Any, Callable, Dict, DefaultDict
from collections import defaultdict
from app.core.events import Topic


class EventBus:
	def __init__(self) -> None:
		self._topics: DefaultDict[str, asyncio.Queue] = defaultdict(asyncio.Queue)

	async def publish(self, topic: Topic, payload: Any) -> None:
		await self._topics[str(topic)].put(payload)

	def get_queue(self, topic: Topic) -> asyncio.Queue:
		return self._topics[str(topic)]

	async def subscribe(self, topic: Topic):
		queue = self.get_queue(topic)
		while True:
			payload = await queue.get()
			yield payload
