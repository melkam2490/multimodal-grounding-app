# AI Prompt Log

## Project: AI Visual Grounding Assistant

This document records AI prompts used during development, generated implementation summaries, debugging, and code improvements.

### 1. Initial Project Prompt

**Prompt:** Help me build a full-stack multimodal application with image upload, visual grounding, audio ingestion, and real-time streaming using FastAPI and Next.js.

**Purpose:** To plan the application architecture and understand the project requirements.

**Generated Output Summary:**

- FastAPI backend for image analysis and audio transcription.
- Next.js frontend for image uploads and browser audio recording.
- AI-generated object descriptions and normalized bounding boxes.
- Server-Sent Events (SSE) for sending analysis results.
- Pytest tests for backend functionality.

### 2. Backend Development

**Prompt:** Help me build a FastAPI backend with an endpoint for image analysis using OpenAI GPT-4o.

**Purpose:** To implement image upload, image processing, and AI image analysis.

### 3. Visual Grounding

**Prompt:** Help me return object bounding boxes in normalized coordinates so the frontend can display them over an uploaded image.

**Purpose:** To connect AI analysis results with visual bounding boxes.

### 4. Streaming

**Prompt:** Help me implement Server-Sent Events (SSE) in FastAPI to send image analysis results to the frontend.

**Purpose:** To send text, bounding-box, and completion events to the frontend.

### 5. Audio Transcription

**Prompt:** Help me implement browser audio recording and a FastAPI endpoint that uses OpenAI Whisper to transcribe uploaded audio.

**Purpose:** To support voice input and speech-to-text transcription.

### 6. Frontend Development

**Prompt:** Help me build a Next.js and TypeScript interface for image uploads, image questions, visual bounding boxes, and audio recording.

**Purpose:** To create the user interface and connect it to the backend.

### 7. Testing

**Prompt:** Help me write pytest tests for image resizing, bounding-box validation, audio preparation, and SSE formatting.

**Purpose:** To verify backend functionality and reject invalid input.

### 8. AI Code Audit: Issue 1 — Blocking Image Processing

**Problem identified:**

Image processing was originally called directly inside an asynchronous endpoint. CPU-intensive image processing could block the event loop and delay other requests.

**Before:**

```python
image_bytes, dimensions = process_image(raw)
```

**After:**

```python
image_bytes, dimensions = await asyncio.to_thread(
    process_image, raw
)
```

**Improvement:**

The image processing function now runs in a worker thread instead of blocking the asynchronous event loop.

### 9. AI Code Audit: Issue 2 — Invalid Bounding Boxes

\*\*Problem identified:
