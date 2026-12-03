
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


@app.get("/health")
def health():
    return {"status": "healthy"}


def process_image(image_bytes):
    image = Image.open(BytesIO(image_bytes))
    image.thumbnail((2048, 2048))

    if image.mode != "RGB":
        image = image.convert("RGB")

    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=85)

    return buffer.getvalue(), image.size


@app.post("/analyze")
async def analyze(
    image: UploadFile = File(...),
    query: str = Form(
        "Describe important objects and possible damage."
    )
):
    if image.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="Upload a JPG or PNG image."
        )

    raw = await image.read()

    if len(raw) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Image must be smaller than 15 MB."
        )

    try:
        image_bytes, dimensions = process_image(raw)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file."
        )

    async def event_stream():
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            yield "event: error\ndata: " + json.dumps(
                {"message": "OPENAI_API_KEY is not configured."}
            ) + "\n\n"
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

            yield "event: text\ndata: " + json.dumps(
                {"text": explanation}
            ) + "\n\n"

            for box in result.get("boxes", []):
                yield "event: box\ndata: " + json.dumps(box) + "\n\n"

            yield "event: done\ndata: " + json.dumps(
                {
                    "width": dimensions[0],
                    "height": dimensions[1]
                }
            ) + "\n\n"

        except Exception as exc:
            yield "event: error\ndata: " + json.dumps(
                {"message": str(exc)}
            ) + "\n\n"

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
    allowed_types = [
        "audio/webm",
        "audio/wav",
        "audio/mpeg",
        "audio/mp4",
        "audio/ogg",
        "audio/x-wav",
    ]

    if audio.content_type not in allowed_types:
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

    if len(audio_bytes) > 25 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Audio must be smaller than 25 MB."
        )

    try:
        client = OpenAI()

        result = await asyncio.to_thread(
            client.audio.transcriptions.create,
            model="whisper-1",
            file=(
                audio.filename or "recording.webm",
                BytesIO(audio_bytes),
                audio.content_type,
            ),
        )

        return {"transcription": result.text}

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )
