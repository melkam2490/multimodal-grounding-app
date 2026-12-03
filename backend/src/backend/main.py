
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from PIL import Image
from io import BytesIO
import asyncio
import base64
import json
import os
from openai import OpenAI


app = FastAPI(title="Multimodal Grounding API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


MAX_IMAGE_SIZE = 15 * 1024 * 1024
MAX_AUDIO_SIZE = 25 * 1024 * 1024

ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png"]

ALLOWED_AUDIO_TYPES = [
    "audio/webm",
    "audio/wav",
    "audio/mpeg",
    "audio/mp4",
    "audio/ogg",
    "audio/x-wav",
]


@app.get("/health")
def health():
    return {"status": "healthy"}


def process_image(image_bytes):
    """Resize an image while preserving its aspect ratio."""

    image = Image.open(BytesIO(image_bytes))
    image.thumbnail((2048, 2048))

    if image.mode != "RGB":
        image = image.convert("RGB")

    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=85)

    return buffer.getvalue(), image.size


def validate_box(box):
    """Check that a bounding box has valid normalized coordinates."""

    if not isinstance(box, dict):
        return False

    coordinates = box.get("box_2d")

    if not isinstance(coordinates, list) or len(coordinates) != 4:
        return False

    if not all(
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and 0 <= value <= 1000
        for value in coordinates
    ):
        return False

    ymin, xmin, ymax, xmax = coordinates

    return ymin <= ymax and xmin <= xmax


def prepare_audio(audio_bytes, filename, content_type):
    """Prepare uploaded audio for the transcription API."""

    if not audio_bytes:
        raise ValueError("Audio recording is empty.")

    return (
        filename or "recording.webm",
        BytesIO(audio_bytes),
        content_type,
    )


def format_sse_event(event, data):
    """Format one Server-Sent Event."""

    return (
        f"event: {event}\n"
        f"data: {json.dumps(data)}\n\n"
    )


@app.post("/analyze")
async def analyze(
    image: UploadFile = File(...),
    query: str = Form(
        "Describe important objects and possible damage."
    )
):
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Upload a JPG or PNG image."
        )

    raw = await image.read()

    if len(raw) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image must be smaller than 15 MB."
        )

    try:
        image_bytes, dimensions = await asyncio.to_thread(
            process_image, raw
        )
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file."
        )

    async def event_stream():
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            yield format_sse_event(
                "error",
                {"message": "OPENAI_API_KEY is not configured."}
            )
            return

        encoded = base64.b64encode(image_bytes).decode("utf-8")
        client = OpenAI(api_key=api_key)

        prompt = (
            "Analyze this image for the user's request: " + query +
            ". Return JSON only with keys explanation and boxes. "
            "Identify the main visible objects and provide a bounding box "
            "for each important object. "
            "Each box must have label, "
            "box_2d [ymin,xmin,ymax,xmax] normalized from 0 to 1000, "
            "and severity LOW, MED, or HIGH. "
            "Do not invent objects or damage. "
            "Return an empty boxes list only if no objects are visible."
        )

        try:
            response = await asyncio.to_thread(
                client.chat.completions.create,
                model="gpt-4o",
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{encoded}"
                            }
                        }
                    ]
                }],
                response_format={"type": "json_object"}
            )

            message = response.choices[0].message

            if not message.content:
                raise ValueError("OpenAI returned no content.")

            result = json.loads(message.content)

            explanation = result.get(
                "explanation",
                "Image analysis completed."
            )

            yield format_sse_event(
                "text",
                {"text": explanation}
            )

            boxes = result.get("boxes", [])

            if not isinstance(boxes, list):
                raise ValueError("Invalid boxes response.")

            for box in boxes:
                if validate_box(box):
                    yield format_sse_event("box", box)

            yield format_sse_event(
                "done",
                {
                    "width": dimensions[0],
                    "height": dimensions[1]
                }
            )

        except Exception:
            yield format_sse_event(
                "error",
                {"message": "Image analysis failed. Please try again."}
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


@app.post("/transcribe")
async def transcribe(audio: UploadFile = File(...)):
    if audio.content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Please upload a supported audio recording."
        )

    audio_bytes = await audio.read()

    if not audio_bytes:
        raise HTTPException(
            status_code=400,
            detail="Audio recording is empty."
        )

    if len(audio_bytes) > MAX_AUDIO_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Audio must be smaller than 25 MB."
        )

    try:
        audio_file = prepare_audio(
            audio_bytes,
            audio.filename,
            audio.content_type
        )

        client = OpenAI()

        result = await asyncio.to_thread(
            client.audio.transcriptions.create,
            model="whisper-1",
            file=audio_file,
        )

        return {"transcription": result.text}

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Audio transcription failed. Please try again."
        )
