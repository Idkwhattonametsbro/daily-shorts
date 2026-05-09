import os, json, subprocess
import requests

# 1. Get a trending topic + script from Gemini
prompt = "Tell me the #1 trending topic on YouTube Shorts today. Then write a 30-second vertical video script about it. Keep it engaging and fast-paced. Do not include any text overlays or captions instructions."
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateText"
headers = {"Authorization": f"Bearer {os.environ['GEMINI_API_KEY']}"}
resp = requests.post(url, json={"prompt": {"text": prompt}}, headers=headers)
script = resp.json()['candidates'][0]['output']
print("Script:", script)

# 2. Fetch a stock video based on topic keywords
topic = script.split('\n')[0]  # use first line as search keyword
pexels_url = "https://api.pexels.com/videos/search"
headers = {"Authorization": os.environ['PEXELS_API_KEY']}
resp = requests.get(pexels_url, params={"query": topic, "per_page": 1}, headers=headers)
video_url = resp.json()['videos'][0]['video_files'][0]['link']

# Download the stock video
r = requests.get(video_url)
with open("stock.mp4", "wb") as f:
    f.write(r.content)

# 3. Generate TTS audio using Edge-TTS (free, no API key)
subprocess.run(["edge-tts", "--text", script, "--voice", "en-US-JennyNeural", "--write-media", "audio.mp3"])

# 4. Combine video + audio with FFmpeg (already on GitHub runner)
# Resize to 9:16, loop video, add audio, trim to audio length
subprocess.run([
    "ffmpeg", "-y",
    "-stream_loop", "-1", "-i", "stock.mp4",
    "-i", "audio.mp3",
    "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
    "-t", "30",           # fixed 30-second output (matches script)
    "-shortest",
    "-c:v", "libx264", "-preset", "ultrafast",
    "-c:a", "aac",
    "output.mp4"
])
