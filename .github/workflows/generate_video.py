import os, json, subprocess, sys
import requests

# 1. Get trending topic + script from Gemini (correct endpoint & response format)
prompt_text = "Tell me the #1 trending topic on YouTube Shorts today. Then write a 30-second vertical video script about it. Keep it engaging and fast-paced. Do not include any text overlays or captions instructions."

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": os.environ['GEMINI_API_KEY']
}
payload = {
    "contents": [{"parts": [{"text": prompt_text}]}],
    "generationConfig": {"temperature": 0.9, "maxOutputTokens": 500}
}

resp = requests.post(url, json=payload, headers=headers)
resp.raise_for_status()
data = resp.json()

# Extract script from Gemini's response
try:
    script = data['candidates'][0]['content']['parts'][0]['text']
except (KeyError, IndexError) as e:
    print("ERROR: Could not parse Gemini response:", json.dumps(data, indent=2))
    sys.exit(1)

print("Script:", script[:200])  # print first 200 chars for log

# 2. Fetch a stock video based on the first line of the script (topic keywords)
topic_line = script.split('\n')[0]  # first line often contains the topic
search_query = topic_line[:100]     # keep it short

pexels_url = "https://api.pexels.com/videos/search"
headers = {"Authorization": os.environ['PEXELS_API_KEY']}
resp = requests.get(pexels_url, params={"query": search_query, "per_page": 1}, headers=headers)
resp.raise_for_status()
videos = resp.json().get('videos', [])
if not videos:
    # Fallback: use a generic search if nothing found
    resp = requests.get(pexels_url, params={"query": "nature time lapse", "per_page": 1}, headers=headers)
    videos = resp.json().get('videos', [])
if not videos:
    print("ERROR: No stock videos found at all")
    sys.exit(1)

video_url = videos[0]['video_files'][0]['link']
print("Using video:", video_url)

# Download stock video
r = requests.get(video_url)
with open("stock.mp4", "wb") as f:
    f.write(r.content)

# 3. Generate TTS audio (Edge-TTS, free)
subprocess.run(["edge-tts", "--text", script, "--voice", "en-US-JennyNeural", "--write-media", "audio.mp3"], check=True)

# 4. Combine with FFmpeg (1080x1920 portrait, loop video, trim to 30s)
subprocess.run([
    "ffmpeg", "-y",
    "-stream_loop", "-1", "-i", "stock.mp4",
    "-i", "audio.mp3",
    "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
    "-t", "30",
    "-shortest",
    "-c:v", "libx264", "-preset", "ultrafast",
    "-c:a", "aac",
    "output.mp4"
], check=True)

print("✅ Video generated successfully: output.mp4")
