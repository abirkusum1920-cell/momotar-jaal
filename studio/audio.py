"""কণ্ঠ (edge-tts), আর কোড দিয়ে বানানো আবহসঙ্গীত ও শব্দ-প্রভাব (কোনো কপিরাইট নেই)।"""
import asyncio
import subprocess
import time

from . import config


def run(*args):
    p = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError("ffmpeg: " + p.stderr[-600:])


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def speak(text, lang, gender, kind, path, retries=4):
    import edge_tts
    voice = config.VOICES[lang]["f" if gender == "f" else "m"]
    last = None
    for i in range(retries):
        try:
            com = edge_tts.Communicate(text, voice, pitch=config.PITCH.get(kind, "+0Hz"),
                                       rate="-4%" if kind in ("narrator", "elder") else "+0%")
            asyncio.run(asyncio.wait_for(com.save(str(path)), 60))
            d = duration(path)
            if d > 0.3:
                return d
            last = "খালি শব্দ"
        except Exception as e:
            last = e
        time.sleep(5 * (i + 1))  # সীমা/নেটওয়ার্ক সমস্যা — একটু থেমে আবার
    raise RuntimeError(f"কণ্ঠ তৈরি হলো না ({lang}): {last}")


# মেজাজ → কর্ডের কম্পাঙ্ক
CHORDS = {"calm": (220, 277.2, 329.6), "happy": (261.6, 329.6, 392), "tense": (146.8, 155.6, 220),
          "sad": (220, 261.6, 329.6), "hopeful": (293.7, 370, 440), "mystery": (164.8, 196, 233.1)}
NOISE = {"rain": "anoisesrc=c=white:a=0.25,highpass=f=1500", "wind": "anoisesrc=c=brown:a=0.6,lowpass=f=500,tremolo=f=0.3:d=0.8",
         "thunder": "anoisesrc=c=brown:a=0.9,lowpass=f=150,tremolo=f=0.4:d=0.9", "water": "anoisesrc=c=pink:a=0.3,lowpass=f=900,tremolo=f=2:d=0.5",
         "birds": "aevalsrc='0.2*sin(2*PI*(3000+600*sin(2*PI*9*t))*t)*gt(sin(2*PI*1.3*t),0.85)'",
         "night": "aevalsrc='0.08*sin(2*PI*4200*t)*gt(sin(2*PI*14*t),0.3)*gt(sin(2*PI*0.8*t),0)'",
         "heartbeat": "aevalsrc='0.8*sin(2*PI*55*t)*(exp(-18*mod(t,1))+exp(-18*mod(t+0.75,1)))'",
         "bell": "aevalsrc='0.3*sin(2*PI*880*t)*exp(-2.5*t)'"}


def bed(mood, sfx, dur, path):
    """এক দৃশ্যের আবহ: নরম প্যাড + শব্দ-প্রভাব"""
    a, b, c = CHORDS.get(mood, CHORDS["calm"])
    expr = f"aevalsrc='0.05*(sin(2*PI*{a}*t)+sin(2*PI*{b}*t)+sin(2*PI*{c}*t))*(0.7+0.3*sin(2*PI*0.25*t))'"
    inputs = ["-f", "lavfi", "-i", f"{expr}:s=44100:d={dur:.3f}"]
    filt = f"[0]lowpass=f=1200,afade=t=in:d=0.4,afade=t=out:st={max(0, dur - 0.4):.3f}:d=0.4[m]"
    if sfx in NOISE:
        src = NOISE[sfx] if NOISE[sfx].startswith("aevalsrc") else NOISE[sfx]
        first, _, chain = src.partition(",") if src.startswith("anoisesrc") else (src, "", "")
        first += (":s=44100" if first.startswith("aevalsrc") else ":r=44100") + f":d={dur:.3f}"
        inputs += ["-f", "lavfi", "-i", first]
        filt += f";[1]{chain + ',' if chain else ''}volume=0.3,afade=t=out:st={max(0, dur - 0.4):.3f}:d=0.4[s];[m][s]amix=inputs=2:normalize=0"
    else:
        filt += ";[m]anull"
    run(*inputs, "-filter_complex", filt, "-ac", "1", "-ar", "44100", path)
