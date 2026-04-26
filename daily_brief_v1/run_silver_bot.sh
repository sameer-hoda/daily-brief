#!/bin/bash
# Wrapper script to run the Silver News Bot
# Add this to crontab: 0 8 * * * /path/to/daily_brief/public/daily_brief_v1/run_silver_bot.sh

# Navigate to project directory (adjust this path to your clone location)
cd "$(dirname "$0")"

# Activate virtual environment
source .venv/bin/activate

# Run the bot
echo "Running Silver News Bot at $(date)"
python3 silver_news_bot.py >> silver_bot.log 2>&1
