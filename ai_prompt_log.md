# AI Prompt Log

## Project: AI Visual Grounding Assistant

This document records examples of AI prompts used during the development of this project.

### 1. Project Planning

**Prompt:** Help me plan a full-stack multimodal application that supports image understanding, visual grounding, audio transcription, and streaming responses.

**Purpose:** To understand the project requirements and organize the application structure.

### 2. Backend Development

**Prompt:** Help me build a FastAPI backend with an endpoint for image analysis using OpenAI GPT-4o.

**Purpose:** To implement image upload, image analysis, and AI-generated responses.

### 3. Visual Grounding

**Prompt:** Help me return object bounding boxes in normalized coordinates so the frontend can display them over an uploaded image.

**Purpose:** To connect AI analysis results with visual bounding boxes.

### 4. Streaming

**Prompt:** Help me implement Server-Sent Events (SSE) in FastAPI to stream image analysis results to the frontend.

**Purpose:** To provide streaming responses during image analysis.

### 5. Audio Transcription

**Prompt:** Help me implement browser audio recording and a FastAPI endpoint that uses OpenAI Whisper to transcribe uploaded audio.

**Purpose:** To support voice input and speech-to-text transcription.

### 6. Frontend Development

**Prompt:** Help me build a Next.js and TypeScript interface for image uploads, image questions, visual bounding boxes, and audio recording.

**Purpose:** To create the user interface and connect it to the backend.

### 7. Testing

**Prompt:** Help me write pytest tests for the FastAPI health endpoint and required image and audio uploads.

**Purpose:** To test backend endpoint behavior.

### 8. Debugging

**Prompt:** Help me troubleshoot errors in my Python FastAPI backend and Next.js frontend step by step.

**Purpose:** To fix development issues and verify that the application runs.

## AI Usage Reflection

AI tools were used as development assistants for planning, code examples, debugging, and testing. I reviewed and tested the implementation in my local development environment.

The final application supports image analysis with streamed results and browser-based audio recording followed by transcription.
