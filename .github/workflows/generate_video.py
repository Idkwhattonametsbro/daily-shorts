import os, sys, json, subprocess
import requests

# Helper: safe print for logs
def log(msg):
    print(f"[LOG] {msg}")

# ------------------------------------------------------------
# 1. GEMINI – get trending topic + script
# ------------------------------------------------------------
log("Calling Gemini API...")

GEMINI_KEY = os.environ['GEMINI_API_KEY']
url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": GEMINI_KEY
}

prompt = (
    "Tell me the #1 trending topic on YouTube Shorts today. "
    "Then write a 30-second vertical video script about it. "
    "Keep it engaging and fast-paced. No captions or text overlays."
)

payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"temperature": 0.9, "maxOutputTokens": 500}
}

try:
    resp = requests.post(url, json=payload, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    script = data['candidates'][0]['content']['parts'][0]['text']
    log(f"Script received: {script[:150]}...")
except Exception as e:
    log(f"ERROR during Gemini call: {e}")
    if 'resp' in locals():
        log(f"Gemini response: {resp.text}")
    sys.exit(1)

# ------------------------------------------------------------
# 2. PEXELS – get a stock video
# ------------------------------------------------------------
log("Fetching stock video from Pexels...")

PEXELS_KEY = os.environ['PEXELS_API_KEY']
headers = {"Authorization": PEXELS_KEY}

search_terms = [script.split('\n')[0][:80], "trending viral", "nature time lapse"]

video_url = None
for query in search_terms:
    resp = requests.get(
        "https://api.pexels.com/videos/search",
        params={"query": query, "per_page": 1, "size": "medium"},
        headers=headers,
        timeout=20
    )
    resp.raise_for_status()
    videos = resp.json().get('videos', [])
    if videos:
        video_url = videos[0]['video_files'][0]['link']
        break

if not video_url:
    log("ERROR: No stock video found")
    sys.exit(1)

log(f"Using video: {video_url[:100]}...")

r = requests.get(video_url, timeout=60)
with open("stock.mp4", "wb") as f:
    f.write(r.content)

# ------------------------------------------------------------
# 3. TTS via edge-tts
# ------------------------------------------------------------
log("Generating voiceover...")
subprocess.run([
    "edge-tts", "--text", script,
    "--voice", "en-US-JennyNeural",
    "--write-media", "audio.mp3"
], check=True)

# ------------------------------------------------------------
# 4. FFmpeg combine
# ------------------------------------------------------------
log("Assembling final video...")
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

log("✅ Video generated successfully!")
