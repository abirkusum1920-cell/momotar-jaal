"""শব্দ: করুণ পিয়ানো-বেহালা আর শব্দ-প্রভাব — সব কোড দিয়ে বানানো (কপিরাইট নেই)। মেশানোও এখানে।"""
import subprocess
import wave

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def run(*args):
    p = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError("ffmpeg: " + p.stderr[-600:])


def load(path):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def duration(path):
    return len(load(path)) / SR


def save(path, x):
    x = np.tanh(x * 1.1) / np.tanh(1.1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32000).astype(np.int16).tobytes())


def tt(d):
    return np.arange(int(d * SR)) / SR


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def smooth_noise(d, cut):
    """লো-পাস করা নয়েজ (FFT দিয়ে)"""
    n = int(d * SR)
    f = np.fft.rfft(rng.standard_normal(n))
    f[np.fft.rfftfreq(n, 1 / SR) > cut] = 0
    x = np.fft.irfft(f, n)
    return x / (np.abs(x).max() + 1e-9)


def piano(m, d=2.6):
    t = tt(d)
    x = sum(a * np.sin(2 * np.pi * hz(m) * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (1.3 + 0.9 * k)) for k, a in enumerate((1, .45, .22, .12, .06), 1))
    return x * np.minimum(1, t / 0.006) * np.minimum(1, (d - t) / 0.2)


def violin(m, d):
    t = tt(d)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.4 * t) * np.minimum(1, t / 0.7)
    ph = 2 * np.pi * np.cumsum(hz(m) * vib) / SR
    x = sum(np.sin(k * ph) / k ** 1.5 for k in range(1, 9))
    return x * np.minimum(1, t / 0.55) * np.minimum(1, (d - t) / 0.6)


def add(buf, x, at, gain=1.0):
    i = max(0, int(at * SR))
    n = min(len(x), len(buf) - i)
    if n > 0:
        buf[i:i + n] += x[:n] * gain


def music(total):
    """A মাইনর: Am – F – Dm – E, ধীর আরপেজিও আর বেহালার সুর"""
    buf = np.zeros(int(total * SR) + SR)
    chords = [(45, 57, 60, 64), (41, 57, 60, 65), (38, 57, 62, 65), (40, 56, 59, 64)]
    lines = [(76, 72), (77, 76), (74, 77), (76, 71), (72, 69), (69, 65), (65, 69), (68, 64)]
    bar, at, i = 4.0, 0.0, 0
    while at < total:
        ch = chords[i % 4]
        add(buf, piano(ch[0], 3.8), at, 0.55)
        for k, m in enumerate((ch[1], ch[2], ch[3], ch[2])):
            add(buf, piano(m), at + 0.5 + k * 0.85, 0.30)
        if i >= 2:
            a, b = lines[i % 8]
            add(buf, violin(a - 12 if i % 16 < 8 else a, 2.3), at, 0.085)
            add(buf, violin(b - 12 if i % 16 < 8 else b, 2.0), at + 2.0, 0.085)
        at += bar
        i += 1
    buf = buf[:int(total * SR)]
    # প্রতিধ্বনি (রিভার্ব)
    ir = rng.standard_normal(int(1.8 * SR)) * np.exp(-tt(1.8) * 3.6)
    ir /= np.sqrt((ir ** 2).sum())
    n = len(buf) + len(ir)
    wet = np.fft.irfft(np.fft.rfft(buf, n) * np.fft.rfft(ir, n), n)[:len(buf)]
    out = buf + wet * 0.35
    return out / (np.abs(out).max() + 1e-9)


def _bell(f, d):
    t = tt(d)
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2.2 * k)) for k, a in ((1, 1), (2.76, .35), (5.4, .12))) * np.minimum(1, t / 0.004)


def sfx(name, d):
    """শব্দ-প্রভাব; d = দৃশ্যের দৈর্ঘ্য। ফেরত: (শব্দ, জোর) বা None"""
    out = np.zeros(int(d * SR))
    if name in ("doorbell", "doorbell_many"):
        for k in range(3 if name == "doorbell_many" else 1):
            add(out, _bell(659, 1.5), k * 0.75)
            add(out, _bell(523, 2.0), k * 0.75 + 0.34)
        return out, 0.42
    if name == "phone":
        t = tt(0.9)
        burst = (np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * (np.sin(2 * np.pi * 22 * t) > 0) * np.minimum(1, (0.9 - t) / .05)
        for k in range(int(d / 1.6) + 1):
            add(out, burst, k * 1.6)
        return out, 0.12
    if name in ("footsteps", "running"):
        gap = 0.3 if name == "running" else 0.62
        step = smooth_noise(0.16, 420) * np.exp(-tt(0.16) * 30)
        for k in range(int(d / gap)):
            add(out, step, k * gap + 0.05, 0.8 + 0.2 * (k % 2))
        return out, 0.5
    if name == "thud":
        t = tt(0.6)
        add(out, np.sin(2 * np.pi * 70 * t) * np.exp(-t * 9) + smooth_noise(0.6, 900) * np.exp(-t * 18), 0.3)
        return out, 0.55
    if name == "sob":  # চাপা ফোঁপানি: কাঁপা শ্বাস আর নিচু গোঙানি
        at = 0.3
        while at < d - 0.6:
            for k in range(3):
                t = tt(0.17)
                env = np.sin(np.pi * t / 0.17) ** 2
                voiced = np.sin(2 * np.pi * np.cumsum(330 - 260 * t) / SR) * 0.5
                add(out, (smooth_noise(0.17, 1500) * 0.6 + voiced) * env, at + k * 0.24, 1 - k * 0.25)
            add(out, smooth_noise(0.5, 2600) * np.sin(np.pi * tt(0.5) / 0.5) ** 2, at + 0.85, 0.35)
            at += 2.1
        return out, 0.11
    if name in ("wind", "rain", "plane", "train", "crickets", "birds"):
        t = tt(d)
        if name == "wind":
            x = smooth_noise(d, 600) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t))
        elif name == "rain":
            x = smooth_noise(d, 6000) * 0.5
        elif name == "plane":
            x = smooth_noise(d, 260) * np.minimum(1, t / 1.5)
        elif name == "train":
            x = smooth_noise(d, 300) * (0.5 + 0.5 * (np.sin(2 * np.pi * 3.2 * t) > 0.6))
        elif name == "crickets":
            x = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 15 * t) > 0.2) * (np.sin(2 * np.pi * 0.9 * t) > 0) * 0.3
        else:
            x = np.sin(2 * np.pi * (3000 * t + 40 * np.sin(2 * np.pi * 9 * t))) * (np.sin(2 * np.pi * 1.3 * t) > 0.9) * 0.4
        return x * np.minimum(1, np.minimum(t / 0.4, (d - t) / 0.4)).clip(0), 0.16
    return None


def mix(total, voices, effects, out):
    """voices: [(শব্দ, কখন)], effects: [(নাম, কখন, দৈর্ঘ্য)]। কথা চলার সময় মিউজিক ও শব্দ নিচু হয়।"""
    n = int(total * SR)
    speech, fx = np.zeros(n), np.zeros(n)
    duck = np.ones(n)
    for x, at in voices:
        x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * 0.13  # সব কণ্ঠ সমান জোরে
        add(speech, x, at)
        a, b = max(0, int((at - 0.25) * SR)), min(n, int((at + len(x) / SR + 0.3) * SR))
        duck[a:b] = 0.0
    win = int(0.35 * SR)
    c = np.cumsum(np.concatenate([np.full(win // 2, duck[0]), duck, np.full(win - win // 2, duck[-1])]))
    duck = (c[win:] - c[:-win])[:n] / win
    for name, at, d in effects:
        r = sfx(name, d)
        if r:
            add(fx, r[0], at, r[1])
    mus = music(total)
    mus = np.pad(mus, (0, n - len(mus)))[:n]
    fade = np.minimum(1, np.minimum(tt(total)[:n] / 1.0, (total - tt(total)[:n]) / 2.0)).clip(0)
    out_buf = speech + mus * (0.11 + 0.17 * duck) * fade + fx * (0.55 + 0.45 * duck)
    save(out, out_buf)
