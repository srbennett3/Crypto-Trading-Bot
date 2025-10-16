import json
import httpx
from typing import Optional


class NotificationService:
	def __init__(self, slack_webhook_url: Optional[str] = None) -> None:
		self.slack_webhook_url = slack_webhook_url

	async def send_slack(self, message: str) -> None:
		if not self.slack_webhook_url:
			return
		async with httpx.AsyncClient(timeout=10) as client:
			await client.post(self.slack_webhook_url, content=json.dumps({'text': message}), headers={'Content-Type': 'application/json'})
