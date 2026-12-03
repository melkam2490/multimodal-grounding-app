# AI Visual Grounding Assistant

## Project Overview

AI Visual Grounding Assistant is a full-stack multimodal application that helps users understand images using artificial intelligence.

Users can upload an image, ask a question, and receive an AI-generated explanation with visual bounding boxes. Users can also record audio and convert speech into text.

## Features

- Upload JPG and PNG images.
- Ask questions about uploaded images.
- Analyze images using OpenAI GPT-4o.
- Display visual bounding boxes around detected objects.
- Stream analysis results from the backend using Server-Sent Events (SSE).
- Record audio using the browser microphone.
- Convert recorded audio to text using OpenAI Whisper.
- Responsive web interface.

## Technologies

**Frontend**

- Next.js
- React
- TypeScript
- CSS
- MediaRecorder API

**Backend**

- Python
- FastAPI
- OpenAI API
- Pillow
- Server-Sent Events (SSE)

**Testing**

- Pytest
- FastAPI TestClient

## Project Structure

```text
multimodal-grounding-app/
├── backend/
│   ├── src/backend/
│   │   ├── main.py
│   │   └── __init__.py
│   ├── tests/
│   │   └── test_main.py
│   ├── .env
│   └── pyproject.toml
├── frontend/
│   └── src/app/
│       ├── page.tsx
│       ├── layout.tsx
│       └── globals.css
├── README.md
```
