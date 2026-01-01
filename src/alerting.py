import os
import requests
import json

class SlackNotifier:
    def __init__(self):
        self.webhook_url = os.getenv("SLACK_WEBHOOK_URL")

    def send_alert(self, alerts):
        """
        Formats a list of alerts into a Slack block message and sends it.
        """
        if not self.webhook_url:
            print("⚠️ No SLACK_WEBHOOK_URL found. Skipping notification.")
            return

        if not alerts:
            return

        # 1. Build the Message Payload (Slack Block Kit format)
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🚨 Data Anomalies Detected",
                    "emoji": True
                }
            },
            {"type": "divider"}
        ]

        for alert in alerts:
            # Choose an icon based on alert type
            icon = "⏳" if "FRESHNESS" in alert['type'] else "📉"
            
            section = {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{icon} {alert['type']}*\n*Table:* `{alert['table']}`\n*Issue:* {alert['message']}"
                }
            }
            blocks.append(section)

        payload = {"blocks": blocks}

        # 2. Send the Request
        try:
            response = requests.post(
                self.webhook_url, 
                data=json.dumps(payload),
                headers={'Content-Type': 'application/json'}
            )
            if response.status_code == 200:
                print("✅ Slack alert sent successfully.")
            else:
                print(f"❌ Failed to send Slack alert: {response.text}")
        except Exception as e:
            print(f"❌ Error sending Slack alert: {e}")