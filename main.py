import os, random, time, json
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip
import google.generativeai as genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

# ---------------- CONFIG ----------------
WIDTH, HEIGHT = 1080, 1920
DURATION = 7
USED_QUOTES = "content/used_quotes.txt"
IMAGES_DIR = "assets/images"

# ---------------- TEXT ----------------
def load_used():
    if not os.path.exists(USED_QUOTES):
        return set()
    return set(open(USED_QUOTES, encoding="utf-8").read().splitlines())

def save_used(text):
    with open(USED_QUOTES, "a", encoding="utf-8") as f:
        f.write(text + "\n")

def generate_quote():
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model = genai.GenerativeModel("gemini-pro")

    prompt = """
Generate ONE short English sentence.

STRICT RULES:
- 3 to 7 words only
- Calm but brutal truth
- Dark, mature, realistic
- No motivation clichés
- No metaphors
- No punctuation at the end
- No emojis
- No explanation

STYLE:
Quiet confidence
Cold honesty
Pain-forged mindset

Examples (do not repeat):
Nobody is coming
Silence is earned
Pain taught me everything
Strength grows alone
Trust breaks quietly
"""

    used = load_used()

    for _ in range(6):
        text = model.generate_content(prompt).text.strip()
        if text and text not in used:
            save_used(text)
            return text

    raise RuntimeError("Failed to generate unique quote")

# ---------------- IMAGE ----------------
def render_image(text):
    img_name = random.choice(os.listdir(IMAGES_DIR))
    img = Image.open(f"{IMAGES_DIR}/{img_name}").resize((WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72
        )
    except:
        font = ImageFont.load_default()

    w, h = draw.textbbox((0, 0), text, font=font)[2:]
    x = (WIDTH - w) // 2
    y = int(HEIGHT * 0.15)  # upper third

    # subtle shadow
    draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0))
    draw.text((x, y), text, font=font, fill="white")

    temp = "frame.png"
    img.save(temp)
    return temp

# ---------------- VIDEO ----------------
def create_video(text):
    os.makedirs("output/videos", exist_ok=True)
    frame = render_image(text)

    clip = ImageClip(frame, duration=DURATION)
    out = f"output/videos/reel_{int(time.time())}.mp4"

    clip.write_videofile(
        out,
        fps=24,
        codec="libx264",
        audio=False,
        verbose=False,
        logger=None
    )
    return out

# ---------------- YOUTUBE ----------------
def youtube_service():
    token = json.loads(os.getenv("YOUTUBE_TOKEN_JSON"))

    creds = Credentials(
        token=token["token"],
        refresh_token=token["refresh_token"],
        token_uri=token["token_uri"],
        client_id=token["client_id"],
        client_secret=token["client_secret"],
        scopes=token["scopes"],
    )

    if creds.expired:
        creds.refresh(Request())

    return build("youtube", "v3", credentials=creds)

def upload(video, title):
    yt = youtube_service()

    body = {
        "snippet": {
            "title": title,
            "description": title,
            "tags": ["dark wisdom", "mindset", "life truths", "silence"],
            "categoryId": "22"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }

    yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(video)
    ).execute()

# ---------------- MAIN ----------------
def main():
    quote = generate_quote()
    video = create_video(quote)
    upload(video, quote)

if __name__ == "__main__":
    main()
