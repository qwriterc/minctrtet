"""Speech generation with Chatterbox, cached by content.

Nothing here imports torch at module load: the heavy import happens inside
synthesise() so the validator and tests run on a machine without a GPU.

Cache key = sha256(model revision + text + voice profile + seed). A wav is
reused whenever the key matches, because a seed alone does not reproduce the
same bytes across GPU types.
"""

import hashlib
import json
import os

MAX_CHUNK = 200


def split_text(text, limit=MAX_CHUNK):
    """Split at sentence boundaries, never mid-sentence unless a sentence is huge."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return [text]
    chunks, current = [], ""
    for sentence in _sentences(text):
        if len(sentence) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_hard_split(sentence, limit))
            continue
        if len(current) + len(sentence) + 1 <= limit:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            current = sentence
    if current:
        chunks.append(current)
    return chunks


def _sentences(text):
    out, buf = [], ""
    for ch in text:
        buf += ch
        if ch in ".!?؟۔…":
            out.append(buf.strip())
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    return out


def _hard_split(text, limit):
    words, chunks, current = text.split(), [], ""
    for word in words:
        if len(current) + len(word) + 1 > limit:
            chunks.append(current.strip())
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        chunks.append(current.strip())
    return chunks


def voice_profile(name, exaggeration=0.5, cfg_weight=0.5, temperature=0.8, seed=42, pitch=0.0):
    return {
        "name": name,
        "exaggeration": float(exaggeration),
        "cfg_weight": float(cfg_weight),
        "temperature": float(temperature),
        "seed": int(seed),
        "pitch": float(pitch),
    }


def cache_key(model_revision, text, profile):
    payload = json.dumps(
        {"rev": model_revision, "text": text, "profile": profile}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def wav_path(cache_dir, key):
    return os.path.join(cache_dir, key[:2], f"{key}.wav")


def synthesise(text, profile, model_revision, cache_dir, model=None):
    """Return the path of a cached or freshly generated wav. Needs a GPU machine."""
    key = cache_key(model_revision, text, profile)
    target = wav_path(cache_dir, key)
    if os.path.exists(target):
        return target
    os.makedirs(os.path.dirname(target), exist_ok=True)

    if model is None:
        from chatterbox.tts import ChatterboxTTS  # imported here, not at module load

        model = ChatterboxTTS.from_pretrained(device="cuda")

    import torch

    torch.manual_seed(profile["seed"])
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(profile["seed"])

    wav = model.generate(
        text,
        exaggeration=profile["exaggeration"],
        cfg_weight=profile["cfg_weight"],
        temperature=profile["temperature"],
    )
    import torchaudio

    torchaudio.save(target, wav, model.sr)
    return target


def synthesise_scene(lines, profiles, model_revision, cache_dir, model=None):
    """Generate every line, returning {line_id: wav path}."""
    out = {}
    for line in lines:
        profile = profiles[line["character"]]
        pieces = split_text(line["text"])
        paths = [synthesise(p, profile, model_revision, cache_dir, model) for p in pieces]
        out[line["id"]] = paths[0] if len(paths) == 1 else paths
    return out
