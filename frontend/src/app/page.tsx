
"use client";

import { useRef, useState } from "react";

type Box = {
  label: string;
  box_2d: [number, number, number, number];
  severity: string;
};

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [query, setQuery] = useState(
    "Identify all visible objects and draw a bounding box around each one."
  );
  const [explanation, setExplanation] = useState("");
  const [boxes, setBoxes] = useState<Box[]>([]);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [dimensions, setDimensions] = useState({
    width: 0,
    height: 0,
  });

  const [isRecording, setIsRecording] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [transcription, setTranscription] = useState("");
  const [audioStatus, setAudioStatus] = useState("");

  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);

  function chooseImage(selected: File | null) {
    if (!selected) return;

    setFile(selected);
    setPreview(URL.createObjectURL(selected));
    setBoxes([]);
    setExplanation("");
    setStatus("");
    setDimensions({ width: 0, height: 0 });
  }

  async function analyzeImage() {
    if (!file) {
      setStatus("Please select an image first.");
      return;
    }

    setLoading(true);
    setBoxes([]);
    setExplanation("");
    setStatus("Analyzing image...");

    const form = new FormData();
    form.append("image", file);
    form.append("query", query);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/analyze",
        {
          method: "POST",
          body: form,
        }
      );

      if (!response.ok || !response.body) {
        throw new Error("Could not connect to the backend.");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const event of events) {
          const lines = event.split("\n");

          const eventName = lines
            .find((line) => line.startsWith("event:"))
            ?.slice(6)
            .trim();

          const dataLine = lines
            .find((line) => line.startsWith("data:"))
            ?.slice(5)
            .trim();

          if (!eventName || !dataLine) continue;

          const data = JSON.parse(dataLine);

          if (eventName === "text") {
            setExplanation(data.text);
          } else if (eventName === "box") {
            setBoxes((previous) => [...previous, data]);
          } else if (eventName === "done") {
            setDimensions({
              width: data.width,
              height: data.height,
            });
            setStatus("Analysis complete!");
          } else if (eventName === "error") {
            throw new Error(data.message);
          }
        }
      }
    } catch (error) {
      setStatus(
        error instanceof Error
          ? error.message
          : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }

  async function startRecording() {
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Audio recording is not supported in this browser.");
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });

      chunksRef.current = [];

      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());

        const audioBlob = new Blob(chunksRef.current, {
          type: "audio/webm",
        });

        if (!audioBlob.size) {
          setAudioStatus("No audio was recorded.");
          return;
        }

        const form = new FormData();
        form.append("audio", audioBlob, "recording.webm");

        setAudioLoading(true);
        setAudioStatus("Transcribing audio...");

        try {
          const response = await fetch(
            "http://127.0.0.1:8000/transcribe",
            {
              method: "POST",
              body: form,
            }
          );

          const data = await response.json();

          if (!response.ok) {
            throw new Error(data.detail || "Transcription failed.");
          }

          setTranscription(data.transcription);
          setAudioStatus("Transcription complete!");
        } catch (error) {
          setAudioStatus(
            error instanceof Error
              ? error.message
              : "Could not transcribe audio."
          );
        } finally {
          setAudioLoading(false);
        }
      };

      recorder.start();
      setIsRecording(true);
      setTranscription("");
      setAudioStatus("Recording... Speak now.");
    } catch (error) {
      setAudioStatus(
        error instanceof Error
          ? error.message
          : "Could not start recording."
      );
    }
  }

  function stopRecording() {
    if (recorderRef.current?.state === "recording") {
      recorderRef.current.stop();
      setIsRecording(false);
      setAudioStatus("Recording stopped. Preparing transcription...");
    }
  }

  return (
    <main className="min-h-screen bg-slate-100 p-6 text-slate-900">
      <div className="mx-auto max-w-4xl">
        <h1 className="mb-2 text-3xl font-bold">
          AI Visual Grounding Assistant
        </h1>

        <p className="mb-6 text-slate-600">
          Upload an image or record audio to use AI.
        </p>

        <section className="rounded-xl bg-white p-6 shadow">
          <h2 className="mb-4 text-xl font-bold">Image Analysis</h2>

          <label className="mb-2 block font-semibold">
            Choose an image
          </label>

          <input
            type="file"
            accept="image/png,image/jpeg"
            onChange={(e) =>
              chooseImage(e.target.files?.[0] || null)
            }
            className="mb-5 block w-full"
          />

          <label className="mb-2 block font-semibold">
            Your question
          </label>

          <textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="mb-4 w-full rounded-lg border p-3"
            rows={3}
          />

          <button
            onClick={analyzeImage}
            disabled={loading || !file}
            className="rounded-lg bg-blue-600 px-6 py-3 font-semibold text-white disabled:opacity-50"
          >
            {loading ? "Analyzing..." : "Analyze Image"}
          </button>

          <p className="mt-3 text-sm text-slate-600">{status}</p>
        </section>

        {preview && (
          <section className="mt-6 rounded-xl bg-white p-6 shadow">
            <h2 className="mb-4 text-xl font-bold">
              Image and detected objects
            </h2>

            <div className="relative inline-block max-w-full">
              <img
                src={preview}
                alt="Uploaded image"
                className="block max-h-[600px] max-w-full"
                onLoad={(e) =>
                  setDimensions({
                    width: e.currentTarget.naturalWidth,
                    height: e.currentTarget.naturalHeight,
                  })
                }
              />

              {dimensions.width > 0 && (
                <svg
                  viewBox={`0 0 ${dimensions.width} ${dimensions.height}`}
                  className="absolute inset-0 h-full w-full"
                >
                  {boxes.map((box, index) => {
                    const [ymin, xmin, ymax, xmax] = box.box_2d;

                    const x = (xmin / 1000) * dimensions.width;
                    const y = (ymin / 1000) * dimensions.height;
                    const width =
                      ((xmax - xmin) / 1000) * dimensions.width;
                    const height =
                      ((ymax - ymin) / 1000) * dimensions.height;

                    return (
                      <g key={index}>
                        <rect
                          x={x}
                          y={y}
                          width={width}
                          height={height}
                          fill="none"
                          stroke="red"
                          strokeWidth={Math.max(
                            dimensions.width / 300,
                            3
                          )}
                        />
                        <text
                          x={x}
                          y={Math.max(y - 5, 20)}
                          fill="red"
                          fontSize={Math.max(
                            dimensions.width / 35,
                            16
                          )}
                        >
                          {box.label}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              )}
            </div>

            {explanation && (
              <div className="mt-5 rounded-lg bg-slate-50 p-4">
                <h3 className="mb-2 font-bold">AI Explanation</h3>
                <p>{explanation}</p>
              </div>
            )}

            {boxes.length > 0 && (
              <div className="mt-4">
                <h3 className="mb-2 font-bold">Detected objects</h3>
                {boxes.map((box, index) => (
                  <p key={index} className="mb-1">
                    {box.label} — Severity: {box.severity}
                  </p>
                ))}
              </div>
            )}
          </section>
        )}

        <section className="mt-6 rounded-xl bg-white p-6 shadow">
          <h2 className="mb-4 text-xl font-bold">
            Audio Recording and Transcription
          </h2>

          <p className="mb-4 text-slate-600">
            Record your voice and let AI convert it into text.
          </p>

          <div className="flex flex-wrap gap-3">
            <button
              onClick={startRecording}
              disabled={isRecording || audioLoading}
              className="rounded-lg bg-green-600 px-6 py-3 font-semibold text-white disabled:opacity-50"
            >
              Start Recording
            </button>

            <button
              onClick={stopRecording}
              disabled={!isRecording}
              className="rounded-lg bg-red-600 px-6 py-3 font-semibold text-white disabled:opacity-50"
            >
              Stop Recording
            </button>
          </div>

          <p className="mt-3 text-sm text-slate-600">
            {audioStatus}
          </p>

          {transcription && (
            <div className="mt-4 rounded-lg bg-slate-50 p-4">
              <h3 className="mb-2 font-bold">AI Transcription</h3>
              <p>{transcription}</p>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
