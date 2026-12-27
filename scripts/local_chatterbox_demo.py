"""Optional local Chatterbox TTS adapter for post-hackathon Rs 0 Vihang Club deployment.

Intended for an NVIDIA RTX 3050 (6 GB VRAM, fp16) after installing `chatterbox-tts` in a
separate local environment. Reuses Avinya's Roman-numeral & G2P compound-word SpeechLexicon
(`storage/speech_lexicon.json`) while leaving the default Sarvam AI production path untouched.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from avinya.sarvam.tts import normalize_for_speech


def synthesize_local_chatterbox(
    text: str,
    output_wav: Path,
    language_code: str = "en-IN",
    audio_prompt_path: str | None = None,
) -> Path:
    """Normalize text with Avinya's RSI lexicon and synthesize locally via Chatterbox."""
    normalized = normalize_for_speech(text, language_code=language_code)
    print(f"[Avinya Normalizer] {normalized}")

    try:
        import torch
        import torchaudio
        from chatterbox.tts import ChatterboxTTS
    except ImportError as exc:
        raise RuntimeError(
            "Chatterbox is not installed in this environment. Install it on a drive with >=10 GB free:\n"
            "  pip install chatterbox-tts torch torchaudio"
        ) from exc

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[Chatterbox] Loading model on {device}...")
    model = ChatterboxTTS.from_pretrained(device=device)
    kwargs = {"audio_prompt_path": audio_prompt_path} if audio_prompt_path else {}
    wav = model.generate(normalized, **kwargs)
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    torchaudio.save(str(output_wav), wav, model.sr)
    print(f"[Chatterbox] Saved local audio -> {output_wav}")
    return output_wav


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Chatterbox TTS runner for Avinya.")
    parser.add_argument("--text", required=True, help="Text to speak (normalized via Avinya RSI lexicon).")
    parser.add_argument("--out", default="storage/audio_cache/chatterbox_out.wav", help="Output WAV path.")
    parser.add_argument("--lang", default="en-IN", help="Language code (default: en-IN).")
    parser.add_argument("--prompt-wav", default=None, help="Optional 10s voice-clone reference WAV.")
    args = parser.parse_args()
    synthesize_local_chatterbox(args.text, Path(args.out), language_code=args.lang, audio_prompt_path=args.prompt_wav)


if __name__ == "__main__":
    main()
