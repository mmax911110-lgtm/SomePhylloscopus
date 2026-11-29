"""Offline spectrogram previews. Decoding and FFT run outside the Tk thread."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import math
from pathlib import Path
import sys

from .audio_recognition import SAMPLE_RATE, WINDOW_SAMPLES
from .i18n import tr


WINDOW_SECONDS = WINDOW_SAMPLES / SAMPLE_RATE
PLOT_BACKGROUND = "#14262d"
AXIS_COLOR = "#b7c8c6"


@dataclass(frozen=True)
class Spectrogram:
    image: object
    start: float
    end: float
    max_khz: float


def read_spectrogram(path, vendor, view, evidence=None):
    """Plot a short overview, or the exact time window scored by BirdNET."""
    import numpy as np
    from PIL import Image

    if vendor.is_dir() and str(vendor) not in sys.path:
        sys.path.append(str(vendor))
    import soundfile

    with soundfile.SoundFile(str(path)) as recording:
        rate = recording.samplerate
        duration = recording.frames / rate
        if duration <= 0:
            raise ValueError("Empty recording")
        limit = WINDOW_SECONDS if view == "evidence" else 12.0 if view == "overview" else 20.0
        start = max(0, evidence or 0)
        if view == "overview":
            start = min(max(0, start - (limit - WINDOW_SECONDS) / 2), max(0, duration - limit))
        first = min(round(start * rate), recording.frames - 1)
        last = min(recording.frames, first + round(limit * rate))
        recording.seek(first)
        samples = np.empty(last - first, dtype=np.float32)
        block_frames = max(1, min(65_536, 262_144 // recording.channels))
        for offset in range(0, len(samples), block_frames):
            block = recording.read(min(block_frames, len(samples) - offset), dtype="float32", always_2d=True)
            if not len(block):
                raise ValueError("Unexpected end of recording")
            samples[offset:offset + len(block)] = block.mean(axis=1, dtype=np.float32)
    np.nan_to_num(samples, copy=False, nan=0, posinf=0, neginf=0)
    if rate > 48_000:
        import soxr
        samples = soxr.resample(samples, rate, 48_000)
        plot_rate = 48_000
    else:
        plot_rate = rate

    # A Hann window and a linear frequency axis retain the location of short
    # calls. Bound the number of time columns independently of the input rate.
    n_fft = 2 ** max(5, round(math.log2(plot_rate * .024)))
    hop = max(n_fft // 4, math.ceil(len(samples) / 1_200))
    padded = np.pad(samples, (n_fft // 2, n_fft // 2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, n_fft)[::hop][:max(1, math.ceil(len(samples) / hop))]
    hz_per_bin = plot_rate / n_fft
    bins = int(min(10_000, plot_rate / 2) / hz_per_bin) + 1
    spectrum = np.abs(np.fft.rfft(frames * np.hanning(n_fft), axis=-1)[:, :bins])
    peak = spectrum.max()
    level = np.zeros_like(spectrum) if peak <= 0 else np.clip(1 + 20 * np.log10(np.maximum(spectrum / peak, 1e-3)) / 60, 0, 1)
    stops = np.array([[20, 38, 45], [46, 79, 101], [53, 133, 143], [208, 175, 111], [255, 234, 162]])
    palette = np.stack([np.interp(np.arange(256), np.linspace(0, 255, len(stops)), channel)
                        for channel in stops.T], axis=1).astype(np.uint8)
    image = Image.fromarray(palette[(level.T[::-1] * 255).astype(np.uint8)])
    return Spectrogram(image, first / rate, last / rate, (bins - 1) * hz_per_bin / 1000)


class SpectrogramCache:
    """Share a small memory cache between the guide and the identification view."""
    def __init__(self, app_root):
        self.vendor = Path(app_root) / "vendor/audio"
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="bird-spectrogram")
        self._plots = OrderedDict()

    def request(self, path, view, evidence=None):
        path = Path(path)
        stat = path.stat()
        key = (path, stat.st_mtime_ns, stat.st_size, view, evidence)
        future = self._plots.get(key)
        if future is None:
            future = self._pool.submit(read_spectrogram, path, self.vendor, view, evidence)
            self._plots[key] = future
            if len(self._plots) > 16:
                self._plots.popitem(last=False)[1].cancel()
        self._plots.move_to_end(key)
        return future

    def close(self):
        self._pool.shutdown(wait=False, cancel_futures=True)
        self._plots.clear()


def draw_plot(canvas, plot, bounds, photos, font, *, highlight=None):
    """Draw a matrix with time and frequency axes; Tk images live on the UI thread."""
    from PIL import Image, ImageTk

    x0, y0, x1, y1 = map(round, bounds)
    if x1 <= x0 or y1 <= y0:
        return
    image = plot.image.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR)
    photo = ImageTk.PhotoImage(image, master=canvas)
    photos.append(photo)
    canvas.create_image(x0, y0, image=photo, anchor="nw")
    if highlight is not None:
        start, end = highlight
        span = plot.end - plot.start
        left = x0 + max(0, (start - plot.start) / span) * (x1 - x0)
        right = x0 + min(1, (end - plot.start) / span) * (x1 - x0)
        if left < right:
            canvas.create_rectangle(left, y0 + 1, right, y1 - 1, outline="#ffe48d", width=2)
    canvas.create_text(x0 - 6, y0 + 5, text=f"{plot.max_khz:.1f} kHz", anchor="e", fill="#536252", font=font)
    canvas.create_text(x0 - 6, y1 - 4, text="0", anchor="e", fill="#536252", font=font)
    canvas.create_text(x0, y1 + 6, text=f"{plot.start:.1f} s", anchor="nw", fill="#536252", font=font)
    canvas.create_text(x1, y1 + 6, text=f"{plot.end:.1f} s", anchor="ne", fill="#536252", font=font)
    if x1 - x0 >= 230:
        canvas.create_text((x0 + x1) / 2, y1 + 6, text=f"{(plot.start + plot.end) / 2:.1f} s",
                           anchor="n", fill="#536252", font=font)


def draw_pending(canvas, bounds, future, font):
    x0, y0, x1, y1 = bounds
    canvas.create_rectangle(x0, y0, x1, y1, fill=PLOT_BACKGROUND, outline="")
    message = "正在生成声谱图…" if future is not None and not future.done() else "声谱图暂不可用"
    canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=tr(message), fill=AXIS_COLOR, font=font,
                       width=max(1, x1 - x0 - 10))


def draw_future(canvas, bounds, future, photos, font, *, highlight=None):
    """Render a completed job without blocking the event loop."""
    if future is not None and future.done() and not future.cancelled() and future.exception() is None:
        draw_plot(canvas, future.result(), bounds, photos, font, highlight=highlight)
    else:
        draw_pending(canvas, bounds, future, font)
