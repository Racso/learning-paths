// Voice answers: record in the browser, transcribe on the server, fill the answer box.
// The only script of our own; everything else is HTMX attributes.
let recorder = null;

document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-voice]");
  if (!button) return;
  const form = button.closest("form");
  const status = form.querySelector("[data-voice-status]");
  const say = (text) => { status.textContent = text; };

  if (recorder && recorder.state === "recording") {
    recorder.stop();
    return;
  }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    say("Microphone not available. You can type, or use your keyboard's dictation.");
    return;
  }
  const chunks = [];
  recorder = new MediaRecorder(stream);
  recorder.ondataavailable = (e) => chunks.push(e.data);
  recorder.onstop = async () => {
    stream.getTracks().forEach((track) => track.stop());
    button.classList.remove("is-recording");
    say("Transcribing…");
    const body = new FormData();
    body.append("audio", new Blob(chunks, { type: recorder.mimeType }), "answer.webm");
    try {
      const response = await fetch("/api/transcribe", { method: "POST", body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Transcription failed.");
      const box = form.querySelector("textarea");
      box.value = [box.value.trim(), data.text].filter(Boolean).join(" ");
      say("Transcribed. Check it, then press Check.");
    } catch (error) {
      say(`${error.message} You can type your answer instead.`);
    }
  };
  recorder.start();
  button.classList.add("is-recording");
  say("Recording… tap the mic again to stop.");
});
