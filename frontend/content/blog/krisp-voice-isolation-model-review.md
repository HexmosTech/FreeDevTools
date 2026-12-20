---
title: "Krisp Voice Isolation Model Review: How It Works, Benchmark and API"
date: 2026-12-20
description: "A technical review of Krisp’s voice isolation model: how it picks the main speaker, the latest benchmark, latency, compute and API code."
tags: [AI, voice agents, voice isolation, speech-to-text, API]
author: "Athreya"
feature_image: "./cover.webp"
slug: "krisp-voice-isolation-model-review"
---

How Krisp’s voice isolator model works, what its latest benchmark shows, and how to test the API.

## TL;DR

[Krisp Voice Isolation (isolator) model](https://krisp.ai/developers/voice-isolation/) keeps the main speaker’s voice in a live audio stream and removes background voices and noise. It runs first in a voice agent’s pipeline, before VAD, turn detection, and speech-to-text or speech-to-speech models. The model picks the main speaker by how close the voice is to the microphone, so it needs no voice sample. In Krisp’s latest benchmark, speech-to-text word error rate was 74.8% lower with voice isolation than on raw audio. It was 41.8% lower than with the next closest model. The model adds about 25 ms algorithmic latency. Start with the self-serve API and test it on your own recordings.

If you’ve built a voice agent, you’ve probably watched this happen. It handles every test call. Then a real caller phones in from a kitchen, with the TV on and someone talking nearby. The agent stops mid-sentence. Or it answers a question the caller never asked.

Speech-to-text engines handle noise well these days. A second voice is a different problem. It’s speech, so the engine transcribes it, and VAD treats it as the caller.

Voice isolation, also called voice focus or speaker focus, targets that gap. This review looks at Krisp Voice Isolation: how the model works, what the numbers show and how to try it. It draws on Krisp’s public benchmark data, its engineering posts, its API docs and two hands-on reviews.

## What is Krisp’s voice isolation model?

Krisp Voice Isolation is a real-time model that keeps only the main speaker’s voice, the one close to the microphone. It removes background voices and noise: a TV, people talking nearby, traffic, keyboards. Voice isolation technology is used for AI agents, as well as in human-to-human communication to remove background speech and noise. For calls between people, it is also known as Background Voice Cancellation (BVC).

In a voice agent, it is the first step after the audio arrives. Everything after it works on the caller’s voice alone: VAD, turn detection, speech-to-text and the LLM.

![A microphone picks up the caller, someone talking nearby, a TV and noise. Voice isolation, for example Krisp, keeps only the caller's voice for VAD, turn detection, speech-to-text, the LLM and text-to-speech, or for a speech-to-speech model.](/freedevtools/public/blog/krisp-voice-isolation-model-review/krisp-voice-isolation-pipeline.webp)

Not every voice agent is a speech-to-text, LLM and text-to-speech chain. In a voice-to-voice agent, voice isolation can sit in front of the speech-to-speech model instead. Krisp customers already use it that way.

Three things make it easy to drop into an existing stack:

- **No voice enrollment.** It needs no sample of the caller’s voice, so it works on a new caller without setup.
- **Any speech-to-text engine.** It cleans the audio signal itself, so there is no per-language setup or tuning per engine.
- **Live audio.** It processes the stream as it arrives, so it fits phone and WebRTC calls.

## How does a voice isolation model pick the main speaker?

Speech-to-text can’t do this job on its own. Noise doesn’t resemble speech, so a model can learn its shape and subtract it. A second voice has the same statistics as the voice you want to keep. Krisp’s [benchmark write-up](https://krisp.ai/blog/voice-isolation-benchmark/) makes the point: separating two voices takes a model built for it.

There are two ways to tell voices apart. One is identity. You enroll a sample of the target voice, and the model extracts only that voice. That fails for a voice agent, because every caller is new. The other is position. Krisp says its model uses [speaker-to-microphone proximity cues](https://krisp.ai/blog/small-voice-isolation-model/) to find the primary speaker.

Physics makes proximity visible in the signal. A voice near the mic is loud and mostly direct sound. A voice across the room arrives weaker, and reflections off walls and furniture smear it. A spectrogram shows the difference. It maps sound energy by time and frequency.

![Three spectrograms. The microphone signal contains the caller's voice, a background voice and noise. Voice isolation keeps the near voice, which has sharp harmonics. It removes the far voice and the noise, which are weaker and smeared by the room. Illustration with synthetic signals.](/freedevtools/public/blog/krisp-voice-isolation-model-review/how-voice-isolation-separates-voices.webp)

In the picture, the caller’s voice forms sharp, bright stripes. The far voice is fainter and blurred. Both sit in one signal, and they overlap in time. A voice isolation model learns to keep the first pattern. It removes the second, along with the noise. It does this on a live stream, one short frame of audio at a time. It can’t wait for the sentence to end.

This is why the model needs no voice sample. It is also why the model is made for near-field audio, such as a phone, a headset or a laptop mic. Krisp’s guidance is approximately 30 cm (1 foot), in standard acoustic conditions. That figure is an averaged observation, not a hard rule.

Under the hood, the model works at a 16 kHz sampling rate. Krisp’s SDK resamples other rates to it. Narrowband phone audio and codecs such as G.711 and Opus are supported.

## Why isn’t noise cancellation enough for a voice agent?

Noise cancellation removes sounds that aren’t speech: fans, traffic, keyboard clicks. Voice isolation also removes other people’s voices. For a voice agent, those voices do most of the damage, in two ways:

1. **Wrong meaning.** A bystander’s words land in the transcript. A few of them can change what the agent understands. Word error rate barely shows this: only a few words are wrong, but the meaning changes.
1. **Broken turn-taking.** VAD takes a bystander’s voice for the caller. The agent stops mid-sentence, or waits for a turn that has already ended. This is often the bigger problem.

A noise suppressor can’t fix either one, because the interference is speech. Krisp’s benchmark shows the gap. Across 265 real recordings, most with background speech, the open-source noise suppressor RNNoise lowered average word error rate from 23.12% to 16.63%. Krisp Voice Isolation lowered it to 5.82%.

## How does a background voice break turn-taking?

A voice agent makes two timing decisions, and VAD drives both. The first is endpointing. When VAD detects silence after the caller speaks, the agent takes its turn and replies. The second is barge-in. When VAD detects speech while the agent is talking, the pipeline cancels the reply and clears its audio buffers.

VAD is built to detect human speech. It can’t tell whose speech it is. So a TV or a nearby conversation trips both decisions:

- **False barge-in.** A voice on TV speaks during the reply. VAD fires, and the agent stops mid-sentence.
- **Late endpointing.** The caller has finished, but someone nearby keeps talking. VAD sees no silence, so the agent keeps waiting.

![Timeline. A TV voice speaks while the agent replies. Without voice isolation, VAD detects speech and the agent stops mid-sentence. With voice isolation, background voices and noise are removed, VAD reacts only to the caller, and the agent finishes the reply.](/freedevtools/public/blog/krisp-voice-isolation-model-review/background-voice-breaks-turn-taking.webp)

Tuning VAD sensitivity doesn’t fix this. A TV can be louder than a quiet caller.

Voice isolation fixes it at the source. It removes background voices and noise before VAD, so the turn detector reacts only to the main speaker. [Krisp’s turn-taking test](https://krisp.ai/blog/improving-turn-taking-of-ai-voice-agents-with-background-voice-cancellation/) ran on the AMI meeting corpus with the open-source Silero VAD. With voice isolation in front, false VAD triggers dropped by 3.5× on average.

## What does Krisp’s benchmark show?

Krisp’s [voice isolation benchmark](https://krisp.ai/benchmarks/voice-isolation-benchmark/) asks one question: how does each model change speech-to-text accuracy? Krisp ran six models on the same audio: its own and five others. Every output then went through 14 speech-to-text setups, built on 10 engines, streaming and batch.

The audio comes from two places:

- **Krisp’s open dataset:** 265 real recordings from offices, homes, call-center floors and cars. Nothing is simulated.
- **Public datasets:** 149 clips from AMI meetings and DiPCo dinner parties, which Krisp didn’t record.

Krisp’s recordings, transcripts and model outputs are [public on Hugging Face](https://huggingface.co/datasets/Krisp-AI/VoiceIsolation-Benchmark-Dataset), so anyone can rerun the test.

On the open dataset, average word error rate fell from 23.12% on raw audio to 5.82% with Krisp Voice Isolation. That is 74.8% lower. All 14 setups scored better than on raw audio.

![Average word error rate across 14 speech-to-text setups on 265 real recordings: raw audio 23.12%, the next closest model 10.00%, Krisp Voice Isolation 5.82%. Krisp's is 74.8% lower than raw audio and 41.8% lower than the next closest model.](/freedevtools/public/blog/krisp-voice-isolation-model-review/voice-isolation-word-error-rate.webp)

The next closest model reached 10.00%. Krisp’s word error rate was 41.8% lower.

### Where does voice isolation help most?

The gain depends on how much background speech a recording has. Work and call-center recordings improved the most.

![Word error rate, raw audio against Krisp Voice Isolation: work recordings 33.07% to 5.78% (82.5% lower), call-center recordings 22.95% to 6.47% (71.8% lower), all 265 recordings 23.12% to 5.82% (74.8% lower).](/freedevtools/public/blog/krisp-voice-isolation-model-review/voice-isolation-word-error-rate-by-scenario.webp)

In the work recordings, people talk nearby in offices and homes. There, word error rate was 82.5% lower with Krisp Voice Isolation. On call-center floors, with other agents on calls nearby, it was 71.8% lower.

### Why can word error rate go above 100%?

On the public datasets, raw audio scored 98.86% word error rate. On the DiPCo dinner-party clips alone, it scored 108.81%. That looks impossible until you read the formula:

`WER = (substitutions + deletions + insertions) / words in the reference`

The reference holds only the main speaker’s words. An insertion is a word in the transcript that the speaker never said. A background voice produces exactly those. At a dinner table, the other people can add more words than the main speaker said. Then the errors outnumber the reference words.

![Worked example. The caller says five words. The raw transcript also contains six words from someone nearby, so word error rate is 6 divided by 5, or 120%. With voice isolation, the transcript matches and word error rate is 0%.](/freedevtools/public/blog/krisp-voice-isolation-model-review/word-error-rate-above-100-percent.webp)

With Krisp Voice Isolation, word error rate on those clips fell from 98.86% to 20.00%. That is 79.8% lower. The next closest model there reached 43.78%.

A note on scoring. Krisp’s write-up says it computes word error rate with the open-source jiwer library, pooled over the whole corpus. Reference and transcript go through the same text normalization first. So “1928” and its spelled-out form count as a match.

## What did other reviews find?

Apidog’s [hands-on Krisp Voice Isolation review](https://apidog.com/blog/krisp-voice-isolation-review/) streamed eight recordings from Krisp’s public dataset through the API. The reviewer transcribed raw and cleaned audio with NVIDIA Parakeet. Pooled word error rate fell from 40.1% to 10.2%. In stretches where only background voices spoke, raw audio put 331 background words into the transcript. With voice isolation, none got through.

Noise Reducer AI scored six of the [best primary speaker isolation APIs](https://noisereducerai.com/blogs/best-primary-speaker-isolation/) on five criteria. The criteria were removing voices, picking the main speaker, live audio, developer access and published results. Krisp ranked first and was the only one to meet all five. The others fell short on at least one: no live audio, no main-speaker pick, or no published results.

## How do you test the voice isolator API on your own audio?

The fastest route is Krisp’s self-serve voice isolator API. Sign up in the [Krisp Developers Portal](https://developers.krisp.ai/products/voice-isolation/overview), create an API key and stream audio over a WebSocket. New accounts get free credits, so a first test costs nothing.

The API takes 16-bit mono PCM at 8 or 16 kHz, in frames of exactly 30 ms. It streams the cleaned audio back as it goes. Convert a recording and set up first:

```bash
ffmpeg -i call.mp3 -ar 16000 -ac 1 -sample_fmt s16 raw.wav
pip install requests "websockets>=14"
export KRISP_API_KEY="your-api-key"
```

This script follows Krisp’s [API quickstart](https://developers-docs.krisp.ai/docs/quickstart-realtime-api). It gets a short-lived session token, streams the file at real-time pace and saves what comes back:

```python
# clean.py: stream a 16 kHz mono WAV through Krisp Voice Isolation API
import asyncio, json, os, sys, wave

import requests
import websockets

WS_URL = "wss://streaming.krisp.ai/voice-isolation"
RATE, FRAME_MS = 16000, 30           # every audio message must be exactly 30 ms
SAMPLES = RATE * FRAME_MS // 1000    # 480 samples = 960 bytes of 16-bit audio

def session_token() -> str:
    r = requests.post(
        "https://api.developers.krisp.ai/v2/sdk/tokens/session",
        json={"usage_type": "viva", "expiration_ttl": 100},
        headers={"Authorization": f"api-key {os.environ['KRISP_API_KEY']}"},
    )
    r.raise_for_status()
    return r.json()["data"]["session_key"]

async def main(src: str, dst: str) -> None:
    headers = {"Authorization": f"api-key {session_token()}"}
    async with websockets.connect(WS_URL, additional_headers=headers) as ws:
        await ws.send(json.dumps(
            {"model": "VIVA-tel", "sample_rate": RATE, "suppression_level": 100}))
        hello = json.loads(await ws.recv())
        if hello["type"] != "ready":
            raise RuntimeError(hello)

        async def send() -> None:
            with wave.open(src, "rb") as wav:
                while chunk := wav.readframes(SAMPLES):
                    await ws.send(chunk.ljust(SAMPLES * 2, b"\x00"))  # pad last frame
                    await asyncio.sleep(FRAME_MS / 1000)              # real-time pace
            await asyncio.sleep(1)                                     # wait for the tail
            await ws.close()

        sender = asyncio.create_task(send())
        with wave.open(dst, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            async for msg in ws:
                if isinstance(msg, bytes):
                    out.writeframes(msg)       # a cleaned 30 ms frame
                else:
                    print("server:", msg)      # errors arrive as text
        await sender

asyncio.run(main(sys.argv[1], sys.argv[2]))
```

Run it with `python clean.py raw.wav cleaned.wav`. A one-minute file takes about a minute, because the API is built for live streams.

Then compare. Transcribe both files with the speech-to-text engine you already use. Write a reference transcript by hand for a few files, and score both transcripts against it:

```python
# score.py: word error rate of each transcript against a reference
import re, sys

import jiwer  # pip install jiwer

def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9' ]+", " ", text.lower()).strip()

ref = norm(open(sys.argv[1]).read())
for path in sys.argv[2:]:
    print(f"{path}: {jiwer.wer(ref, norm(open(path).read())):.1%}")
```

Run `python score.py reference.txt raw.txt cleaned.txt`. Pick recordings that look like your real traffic: a TV in the background, a call-center floor, someone talking in the car. Play both files side by side too. The main speaker stays, and background voices and noise are removed.

### API or SDK?

The API is the quick way in. VIVA SDK runs voice isolation on your own servers instead:

|  | Voice Isolation API | VIVA SDK |
|---|---|---|
| Runs on | Krisp’s cloud | Your own servers, CPU or GPU |
| Access | Self-serve API key | Commercial license, through Krisp sales |
| Audio in | 8 or 16 kHz, 16-bit mono PCM | 8 kHz to 32 kHz, depending on the model |
| Languages | Any with a WebSocket client | Python, Node.js, Go, Rust, C++, C |
| Added latency | Network time comes on top | About 25 ms algorithmic latency |

The SDK also carries Krisp’s Turn-Taking, Interruption Prediction and VAD models. If you build on a framework, you may not need either one directly. Krisp is available as a Pipecat Cloud filter, a LiveKit plugin (`livekit-plugins-krisp`) and Vapi Smart Denoising.

### What other developer products does Krisp provide?

Voice isolation is one part of Krisp’s [voice AI API](https://krisp.ai/developers/) and SDK lineup. These are the other developer products:

- **Voice Translation.** Krisp also provides a [voice translation API](https://krisp.ai/developers/voice-translation-api/) for real-time speech-to-speech translation across 65 languages, with background voice cancellation built in.
- **Turn-Taking.** Krisp’s [turn-taking model](https://krisp.ai/developers/#turn-taking) predicts when a speaker is done, straight from the audio. It runs in VIVA SDK, next to Voice Isolation.
- **Noise Cancellation.** Krisp’s [noise cancellation SDK](https://krisp.ai/developers/#noise-cancellation) is for calls between people. It removes noise on both the microphone and the speaker side.
- **Accent Conversion.** Krisp’s [accent conversion SDK](https://krisp.ai/developers/#accent-conversion) converts a speaker’s accent in real time, on calls between people.

The self-serve API covers Voice Isolation and Voice Translation. The SDKs run in your own environment, on-device or on-server.

Not building anything? Krisp also has a [noise cancellation app](https://krisp.ai/noise-cancellation/) for your own calls and meetings. It cleans your audio in Zoom, Google Meet, Microsoft Teams and other meeting apps.

## How much latency and compute does it add?

Krisp Voice Isolation adds about 25 ms algorithmic latency. That delay is built into the model. A streaming model has to collect a short window of audio before it can decide what to keep. A faster CPU doesn’t shorten it. With the API, network time comes on top.

Compute is a separate budget. In the SDK, audio is cleaned in 20 ms frames, and each frame must finish before the next one arrives. Krisp’s [CPU sizing post](https://krisp.ai/blog/voice-isolation-cpu-optimization/) measures this as a real-time factor: processing time divided by audio time.

![In one 20 ms window on one CPU core, 6 frames fit at 3.00 ms each with 32-bit floats, and 13 fit at 1.48 ms each with FP16. On a 16-vCPU AWS Graviton3 server, the full model goes from 76 to 137 live calls and the lite model from 209 to 358.](/freedevtools/public/blog/krisp-voice-isolation-model-review/voice-isolation-real-time-compute.webp)

On a 16-vCPU AWS Graviton3 server, one frame took 3.00 ms to clean with standard 32-bit floats. With 16-bit floats (FP16), it took 1.48 ms. That is a real-time factor of 0.074, so one stream needs about 7% of real time.

FP16 is one SDK flag, `enableLowPrecisionExecution`, and it explains the jump. Half-size numbers mean half as much data moving through memory. Each CPU instruction also handles twice as many values. Krisp says output quality doesn’t change. Here is what FP16 does to capacity on that server:

- The full model went from 76 to 137 live calls.
- A lighter model, with about a third of the full model’s compute, went from 209 to 358.
- FP16 needs CPU support, such as AWS Graviton3 or Intel Sapphire Rapids.

Krisp counts a server as full at 85% CPU use, a real-time factor of 0.85 or 1% dropped frames, whichever comes first. The model runs on CPU, and it can also run on GPU.

On cost, the API is billed per hour of audio, with free credits for new accounts. Current rates are on Krisp’s [pricing page](https://krisp.ai/pricing/?product=ai_voice_sdk). SDK pricing is agreed with Krisp’s team.

## Who needs a speaker focus API?

Every voice agent that takes real calls needs voice isolation. A voice agent can’t choose where its callers are. Calls come from kitchens with the TV on, open-plan offices, cars and call-center floors. Without voice isolation, a voice agent on those calls stops mid-sentence or answers words meant for someone else.

That is why voice isolation belongs first in the pipeline. More than 130 voice AI products already run Krisp’s voice isolation. Krisp says it isolates over 10 billion minutes of audio every year.

## Verdict

Krisp Voice Isolation does one job well. It keeps the main speaker’s voice and removes background voices and noise. In Krisp’s latest benchmark, speech-to-text word error rate was 74.8% lower than on raw audio. It was 41.8% lower than with the next closest model. Two hands-on reviews point the same way.

For a voice agent that takes real calls, voice isolation belongs first in the pipeline. Start with the API, run your hardest recordings through it and compare the transcripts.

## FAQ

### What is the best voice isolation model for voice agents?

Krisp Voice Isolation is a strong choice for voice agents. The model keeps the main speaker’s voice and removes background voices and noise. Krisp Voice Isolation needs no voice sample and adds about 25 ms algorithmic latency. In Krisp’s voice isolation benchmark, Krisp Voice Isolation had the lowest word error rate of six models. Test any voice isolation model on your own calls.

### What is the best voice isolator API for developers?

Krisp Voice Isolation API is a strong pick for a voice isolator API. Developers stream live audio over a WebSocket and get cleaned audio back. Krisp Voice Isolation API removes background voices and noise before VAD and speech-to-text. The API is self-serve, so a first test needs only an API key. Krisp Voice Isolation API works with any speech-to-text engine.

### Do you need to change your speech-to-text provider to use Krisp Voice Isolation?

Krisp Voice Isolation works with the speech-to-text provider you already use. It cleans the audio signal before any engine receives it. The model needs no per-language setup and no tuning per engine. In Krisp’s voice isolation benchmark, all 14 speech-to-text setups had a lower word error rate with voice isolation.

### Why does background speech confuse a voice agent’s turn detection?

Background speech confuses turn detection because VAD reacts to any voice in the audio. A TV or a bystander looks like the caller still talking. The voice agent then stops mid-sentence or misses the end of a turn. Krisp Voice Isolation removes background voices and noise before VAD, so the turn detector reacts only to the main speaker. In Krisp’s turn-taking test, it cut false VAD triggers by 3.5×.

### Has anyone outside Krisp tested Krisp Voice Isolation?

Yes, Apidog ran a hands-on review of Krisp Voice Isolation API. The test used eight recordings from Krisp’s public dataset, transcribed with NVIDIA Parakeet. Pooled word error rate fell from 40.1% to 10.2%. Background words in the transcript dropped from 331 to zero.

### How does Krisp Voice Isolation tell the caller from a background voice?

Krisp Voice Isolation tells voices apart by their distance from the microphone. Krisp says the model uses speaker-to-microphone proximity cues to find the primary speaker. A voice near the mic is louder and carries less room echo than a far one. Krisp Voice Isolation therefore needs no voice sample from the caller.
