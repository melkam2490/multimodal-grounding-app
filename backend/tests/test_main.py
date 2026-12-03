
from io import BytesIO

from PIL import Image
from fastapi.testclient import TestClient

from backend.main import (
    app,
    process_image,
    validate_box,
    prepare_audio,
    format_sse_event,
)

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_analyze_requires_image():
    response = client.post("/analyze")
    assert response.status_code == 422


def test_transcribe_requires_audio():
    response = client.post("/transcribe")
    assert response.status_code == 422


def test_process_image_resizes_and_preserves_aspect_ratio():
    image = Image.new("RGB", (3000, 1500), color="red")

    buffer = BytesIO()
    image.save(buffer, format="PNG")

    processed_bytes, dimensions = process_image(buffer.getvalue())

    assert dimensions == (2048, 1024)

    processed_image = Image.open(BytesIO(processed_bytes))

    assert processed_image.format == "JPEG"
    assert processed_image.size == (2048, 1024)


def test_validate_box_accepts_valid_coordinates():
    box = {
        "label": "car",
        "box_2d": [100, 200, 800, 900]
    }

    assert validate_box(box) is True


def test_validate_box_rejects_coordinates_outside_range():
    box = {
        "label": "car",
        "box_2d": [100, 200, 1100, 900]
    }

    assert validate_box(box) is False


def test_validate_box_rejects_wrong_number_of_coordinates():
    box = {
        "label": "car",
        "box_2d": [100, 200, 800]
    }

    assert validate_box(box) is False


def test_validate_box_rejects_invalid_coordinate_order():
    box = {
        "label": "car",
        "box_2d": [800, 200, 100, 900]
    }

    assert validate_box(box) is False


def test_prepare_audio():
    audio_bytes = b"fake webm audio data"

    filename, audio_file, content_type = prepare_audio(
        audio_bytes,
        "recording.webm",
        "audio/webm"
    )

    assert filename == "recording.webm"
    assert audio_file.read() == audio_bytes
    assert content_type == "audio/webm"


def test_prepare_audio_rejects_empty_audio():
    try:
        prepare_audio(b"", "recording.webm", "audio/webm")
        assert False, "Expected ValueError"
    except ValueError as error:
        assert str(error) == "Audio recording is empty."


def test_format_sse_event():
    result = format_sse_event(
        "text",
        {"text": "Hello world"}
    )

    expected = (
        'event: text\n'
        'data: {"text": "Hello world"}\n\n'
    )

    assert result == expected


def test_format_sse_box_event():
    result = format_sse_event(
        "box",
        {"label": "car", "box_2d": [100, 200, 800, 900]}
    )

    assert result.startswith("event: box\n")
    assert '"label": "car"' in result
    assert result.endswith("\n\n")


def test_format_sse_box_event():
    result = format_sse_event(
        "box",
        {"label": "car", "box_2d": [100, 200, 800, 900]}
    )

    assert result.startswith("event: box\n")
    assert '"label": "car"' in result
    assert result.endswith("\n\n")
