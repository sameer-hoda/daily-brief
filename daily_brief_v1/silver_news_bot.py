import os
import sys
import json
import time
import subprocess
import requests
import html
import re
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def search_youtube_videos(query="Silver commodity", days=2, max_results=25):
    """
    Searches YouTube for videos matching the query uploaded in the last `days` days.
    Returns a list of video objects (title, url, upload_date).
    """
    print(f"Searching YouTube for '{query}' videos from the last {days} days...")
    
    cmd = [
        "yt-dlp",
        f"ytsearch{max_results}:{query}",
        "--dump-json",
        "--dateafter", f"now-{days}days",
        "--match-filter", "original_url!*=/shorts/ & duration > 120", # Filter out shorts and very short videos (<2 mins)
        "--no-playlist",
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        videos = []
        for line in result.stdout.splitlines():
            try:
                data = json.loads(line)
                
                title = data.get('title', '')
                url = data.get('webpage_url', data.get('url', ''))
                
                # Basic ASCII check to prefer English titles
                if not is_mostly_english(title):
                    continue

                videos.append({
                    "title": title,
                    "url": url,
                    "id": data.get('id'),
                    "channel": data.get('uploader', 'Unknown Channel')
                })
            except json.JSONDecodeError:
                continue
        
        print(f"Found {len(videos)} relevant videos.")
        return videos
    except Exception as e:
        print(f"Error searching YouTube: {e}")
        return []

def is_mostly_english(text):
    """
    Simple heuristic to check if text is mostly English (ASCII).
    """
    try:
        text.encode(encoding='utf-8').decode('ascii')
        return True
    except UnicodeDecodeError:
        ascii_chars = sum(1 for c in text if ord(c) < 128)
        return (ascii_chars / len(text)) > 0.8
    return True

def time_to_seconds(time_str):
    """Converts MM:SS or H:MM:SS to seconds."""
    parts = time_str.split(':')
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    elif len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    return 0

def make_timestamps_clickable(text, video_url):
    """
    Finds timestamps like 00:00 or 1:00:00 and replaces them with HTML links.
    """
    def replace_match(match):
        ts = match.group(0)
        seconds = time_to_seconds(ts)
        # YouTube append syntax: &t=123s
        # If url already has params, use &, else ? (yt-dlp usually returns clean urls but let's be safe)
        separator = '&' if '?' in video_url else '?'
        link = f"{video_url}{separator}t={seconds}s"
        return f"<a href='{link}'>{ts}</a>"

    # Regex for H:MM:SS or MM:SS
    # \b to match boundaries so we don't catch inside other numbers if possible
    pattern = r'\b(\d{1,2}:\d{2}(?::\d{2})?)\b'
    return re.sub(pattern, replace_match, text)

def summarize_and_send_videos(videos):
    """
    Summarizes videos and sends them one by one to Telegram.
    """
    if not videos:
        print("No videos found to summarize.")
        return

    if not GEMINI_API_KEY:
        print("Error: GEMINI_API_KEY not found in environment.")
        return

    client = genai.Client(api_key=GEMINI_API_KEY)
    
    print("Generating summaries and sending messages...")
    
    model_id = "models/gemini-3-flash-preview" 

    # Limit to top 5 videos
    max_summary_count = 5
    for i, video in enumerate(videos[:max_summary_count]):
        try:
            print(f"Processing video {i+1}/{min(max_summary_count, len(videos))}: {video['title']}")
            
            response = client.models.generate_content(
                model=model_id,
                contents=types.Content(
                    parts=[
                        types.Part(
                            file_data=types.FileData(
                                file_uri=video['url'],
                                mime_type='video/mp4'
                            )
                        ),
                        types.Part(text="Summarize this video. Provide a 2-3 line TLDR. Then list the top themes discussed with timestamps.")
                    ]
                )
            )
            
            raw_text = response.text.strip()
            
            # Validation: Check for generic failure responses
            if "provide the link" in raw_text.lower() or len(raw_text) < 50:
                 print(f"Skipping {video['title']} due to generic/short failure response.")
                 # Optional: Send a 'Processing failed' notification or just skip? 
                 # User said "the other message looks like a basic prompt", implying they don't want to see that.
                 # Let's skip sending it to Telegram if it's junk.
                 continue

            # Escape strings for HTML *before* adding our own tags (for the content parts)
            # BUT: We want to find timestamps in the raw text and linkify them.
            # Convert special chars first to avoid XSS issues, then linkify.
            safe_text = html.escape(raw_text)
            
            # Make timestamps clickable
            linked_text = make_timestamps_clickable(safe_text, video['url'])
            
            safe_title = html.escape(video['title'])
            safe_channel = html.escape(video['channel'])
            safe_url = html.escape(video['url'])
            
            # Format message
            message = (
                f"📺 <b>{safe_title}</b>\n"
                f"👤 {safe_channel}\n\n"
                f"📝 <b>TLDR</b>:\n{linked_text}\n\n"
                f"🔗 <a href='{safe_url}'>Watch Video</a>"
            )
            
            # Send immediately
            send_telegram_message(message)
            
        except Exception as e:
            print(f"Failed to process {video['title']}: {e}")
            import traceback
            traceback.print_exc()

def send_telegram_message(message):
    """
    Sends the message to the configured Telegram chat.
    """
    if not TELEGRAM_CHAT_ID:
        print("TELEGRAM_CHAT_ID not set. Skipping notification.")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True}
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        print("Telegram message sent successfully.")
    except Exception as e:
        print(f"Error sending Telegram message: {e}")
        try:
            print(f"Response: {response.text}")
        except:
            pass

def get_chat_id_if_missing():
    """
    Attempts to fetch the chat ID from updates if not provided in env.
    """
    global TELEGRAM_CHAT_ID
    if TELEGRAM_CHAT_ID:
        return

    print("TELEGRAM_CHAT_ID not found in env. Checking bot updates...")
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    try:
        response = requests.get(url)
        data = response.json()
        if data['ok'] and data['result']:
            # Get the chat id of the last message
            chat_id = data['result'][-1]['message']['chat']['id']
            TELEGRAM_CHAT_ID = str(chat_id)
            print(f"Found Chat ID: {TELEGRAM_CHAT_ID}")
        else:
            print("No updates found. Please send a message to the bot first.")
    except Exception as e:
        print(f"Error fetching updates: {e}")

def main():
    # 1. Get Chat ID
    get_chat_id_if_missing()
    
    # 2. Search Videos
    videos = search_youtube_videos()
    
    if not videos:
        print("No videos found.")
        return

    # 3. Summarize and Send
    summarize_and_send_videos(videos)

if __name__ == "__main__":
    main()
