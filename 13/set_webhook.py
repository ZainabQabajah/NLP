# Only for ngrok: tells Telegram where the bot is now. On Render the app does it by itself.
# Usage: python set_webhook.py https://your-address.ngrok-free.dev
import sys

from app import set_webhook

print(set_webhook(sys.argv[1]))
