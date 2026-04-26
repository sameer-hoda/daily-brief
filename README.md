# Daily Brief

An automated bot that fetches the latest silver commodity news from YouTube, summarizes the content using Google's Gemini AI, and delivers concise daily briefings via Telegram.

## Features

- **YouTube Search**: Automatically finds relevant silver commodity videos uploaded within the last 2 days
- **AI Summarization**: Uses Gemini 3 Flash to generate TL;DR summaries and extract key themes with timestamps
- **Telegram Delivery**: Sends formatted messages directly to your Telegram chat with clickable timestamps
- **English Filtering**: Prefers English-language content for consistent summaries
- **Automated Scheduling**: Easy cron job integration for daily briefings

## Tech Stack

- **Python 3.12**
- **Google Gemini API** for video summarization
- **Telegram Bot API** for message delivery
- **yt-dlp** for YouTube video search and metadata extraction

## Project Structure

```
daily_brief_v1/
├── silver_news_bot.py    # Main bot logic
├── run_silver_bot.sh     # Cron wrapper script
└── .env                  # Environment variables (not committed)
```

## Quick Start

### 1. Clone the repository
```bash
git clone <your-repo-url>.git
cd daily_brief
```

### 2. Set up environment variables
```bash
cp .env.example .env
# Edit .env and add your API keys
```

### 3. Create a virtual environment and install dependencies
```bash
cd daily_brief_v1
python3 -m venv .venv
source .venv/bin/activate
pip install python-dotenv google-genai requests yt-dlp
```

### 4. Run the bot
```bash
python3 silver_news_bot.py
```

### 5. (Optional) Set up a daily cron job
```bash
# Edit your crontab
crontab -e

# Add this line for 8:00 AM daily
0 8 * * * /path/to/daily_brief/public/daily_brief_v1/run_silver_bot.sh
```

## Security Note

**Never commit your `.env` file to Git.** The `.env.example` file shows which variables are required, but you must create your own `.env` with real values. Keep your API keys private.

## Requirements

- Python 3.10+
- A Gemini API key
- A Telegram Bot Token (create one with [@BotFather](https://t.me/botfather))
- Your Telegram Chat ID

## License

MIT
