from __future__ import annotations

import json
import math
import os
import queue
import random
import re
import shutil
import subprocess
import threading
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from tkinter import BooleanVar, Canvas, IntVar, PhotoImage, StringVar, Text, Tk, messagebox
from tkinter import ttk

try:
    from PIL import Image, ImageOps, ImageTk
except Exception:
    Image = ImageOps = ImageTk = None


APP_NAME = "Indigo Delfin Studio"
ROOT = Path(__file__).resolve().parent
WORK_DIR = ROOT / "workspace"
DOWNLOAD_DIR = WORK_DIR / "downloads"
SEGMENT_DIR = WORK_DIR / "segments"
OUTPUT_DIR = ROOT / "exports"
BANNER_IMAGE = Path(r"C:\Users\gggav\Downloads\ChatGPT Image 2026 M05 20 11_21_57.png")

CLIP_SECONDS = 1.25
HOOK_CLIP_SECONDS = 0.65
HOOK_SECONDS = 6.0
TRANSITION_SECONDS = 0.16
TARGET_SECONDS = 120.0
MAX_SOURCE_SECONDS = 600.0
TARGET_SOURCE_COUNT = 15
MIN_SOURCE_COUNT = 10
MIN_RENDER_SOURCES = 3
SEARCH_CANDIDATE_LIMIT = 180
MIN_SOURCE_HEIGHT = 1080
DEFAULT_VIDEO_LIMIT = TARGET_SOURCE_COUNT
DEFAULT_HEIGHT = 2160
YTDLP_AUTH_HINT = (
    "YouTube trazi potvrdu da nisi bot. Preskacem blokirane rezultate i probavam druge javne videe."
)
YTDLP_UNAVAILABLE_HINT = "Video je uklonjen, privatan ili trenutno nedostupan. Preskacem ga i trazim sljedeci."


TRANSITION_STYLES = [
    "fade",
    "dissolve",
    "fadeblack",
    "fadewhite",
    "wipeleft",
    "wiperight",
    "wipeup",
    "wipedown",
    "slideleft",
    "slideright",
    "slideup",
    "slidedown",
    "circleopen",
    "circleclose",
    "circlecrop",
    "rectcrop",
    "distance",
    "radial",
    "smoothleft",
    "smoothright",
    "smoothup",
    "smoothdown",
    "pixelize",
    "hblur",
    "diagtl",
    "diagtr",
    "diagbl",
    "diagbr",
    "hlslice",
    "hrslice",
    "vuslice",
    "vdslice",
    "horzopen",
    "horzclose",
    "vertopen",
    "vertclose",
]

FILTER_STYLES = [
    "curves=preset=strong_contrast,eq=contrast=1.16:saturation=1.30:brightness=0.012:gamma=0.96,cas=0.75,unsharp=7:7:0.70",
    "eq=contrast=1.24:saturation=1.26:brightness=-0.006:gamma=0.94,colorbalance=rs=0.04:gs=0.01:bs=-0.03,cas=0.85,unsharp=9:9:0.55",
    "curves=preset=increase_contrast,eq=saturation=1.36:brightness=0.006:gamma=0.97,hue=h=2:s=1.05,cas=0.80,unsharp=7:7:0.65",
    "colorchannelmixer=rr=1.05:gg=1.02:bb=0.97,eq=contrast=1.22:saturation=1.32:gamma=0.95,cas=0.90,unsharp=9:9:0.60",
    "colorbalance=rs=-0.02:gs=0.03:bs=0.09,curves=preset=strong_contrast,eq=saturation=1.28:brightness=-0.004,cas=0.78,unsharp=7:7:0.72",
    "eq=contrast=1.30:saturation=1.18:brightness=-0.014:gamma=0.92,curves=preset=increase_contrast,cas=0.92,unsharp=9:9:0.50",
    "hue=h=-3:s=1.18,eq=contrast=1.20:saturation=1.34:brightness=0.008:gamma=0.96,cas=0.82,unsharp=7:7:0.68",
    "colorbalance=rs=0.05:gs=-0.01:bs=0.06,eq=contrast=1.26:saturation=1.24:gamma=0.94,cas=0.88,unsharp=9:9:0.58",
    "curves=preset=strong_contrast,eq=contrast=1.18:saturation=1.42:brightness=0.004:gamma=0.97,cas=0.72,unsharp=7:7:0.62",
    "eq=contrast=1.34:saturation=1.20:brightness=-0.018:gamma=0.91,colorbalance=rs=0.03:gs=0.02:bs=-0.04,cas=0.95,unsharp=9:9:0.48",
    "curves=preset=increase_contrast,eq=contrast=1.22:saturation=1.38:gamma=0.95,hue=h=4:s=1.04,cas=0.84,unsharp=7:7:0.66",
    "eq=contrast=1.28:saturation=1.33:brightness=0.010:gamma=0.93,colorchannelmixer=rr=1.06:gg=1.02:bb=0.96,cas=0.90,unsharp=9:9:0.56",
]

SOURCE_CLEANUP = "hqdn3d=1.0:0.8:3.0:2.4,deband=1thr=0.018:2thr=0.018:3thr=0.018:4thr=0.018"
FINAL_POLISH = "hqdn3d=0.55:0.45:2.0:1.6,deband=1thr=0.012:2thr=0.012:3thr=0.012:4thr=0.012,eq=contrast=1.06:saturation=1.08:brightness=0.002:gamma=0.98,cas=0.45,unsharp=5:5:0.35"

SPEED_PRESETS = [1.0, 1.0, 0.84, 0.88, 0.92, 1.05, 1.10, 1.16, 1.22, 1.28]
HOOK_SPEED_PRESETS = [1.18, 1.24, 1.30, 1.38, 1.46]


def clean_text(value: str) -> str:
    return value.encode("ascii", "ignore").decode("ascii").strip() or "Untitled"


def score_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", ascii_value.lower()).strip()


def focus_terms(value: str) -> list[str]:
    normalized = score_text(value)
    terms = [word for word in re.split(r"[^a-z0-9]+", normalized) if len(word) >= 3]
    filler_terms = {
        "best",
        "moment",
        "moments",
        "highlight",
        "highlights",
        "video",
        "videos",
        "fudbal",
        "football",
        "soccer",
        "utakmica",
        "match",
        "club",
        "klub",
    }
    aliases = {
        "crvena": ["red"],
        "beograd": ["belgrade"],
        "dzeko": ["zeko"],
        "modric": ["modri"],
        "jokic": ["joki"],
        "doncic": ["doni"],
        "bogdanovic": ["bogdanovi"],
        "zvezda": ["zvezde", "star", "belgrade"],
    }
    expanded: list[str] = []
    for term in terms:
        if term in filler_terms:
            continue
        expanded.append(term)
        expanded.extend(aliases.get(term, []))
    return list(dict.fromkeys(expanded))


@dataclass
class VideoItem:
    title: str
    url: str
    video_id: str
    duration: float
    width: int
    height: int
    score: float


@dataclass
class ClipPlan:
    source: Path
    source_title: str
    start: float
    duration: float
    filter_style: str
    playback_speed: float
    is_hook: bool = False


class RemixEngine:
    def __init__(self, log):
        self.log = log
        self.bad_video_ids: set[str] = set()
        self.ytdlp = shutil.which("yt-dlp") or shutil.which("yt-dlp.exe")
        self.ffmpeg = shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
        self.ffprobe = shutil.which("ffprobe") or shutil.which("ffprobe.exe")
        self.node = shutil.which("node") or shutil.which("node.exe")
        if not self.ffmpeg:
            try:
                import imageio_ffmpeg

                self.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                self.ffmpeg = None
        self.video_encoder = self.detect_video_encoder()

    def progress(self, phase: str, current: int, total: int) -> None:
        self.log(f"PROGRESS|{phase}|{current}|{total}")

    def check_tools(self) -> tuple[bool, str]:
        missing = []
        if not self.ytdlp:
            missing.append("yt-dlp")
        if not self.ffmpeg:
            missing.append("ffmpeg")
        if missing:
            return False, (
                "Nedostaje: "
                + ", ".join(missing)
                + ". Instaliraj FFmpeg ili Python paket imageio-ffmpeg. yt-dlp je potreban za YouTube search/download."
            )
        return True, f"Sve alatke su spremne. Encoder: {self.video_encoder}"

    def detect_video_encoder(self) -> str:
        if not self.ffmpeg:
            return "libx264"
        try:
            process = subprocess.run(
                [self.ffmpeg, "-hide_banner", "-encoders"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )
        except Exception:
            return "libx264"
        encoders = process.stdout.lower()
        if "h264_nvenc" in encoders:
            return "h264_nvenc"
        if "h264_qsv" in encoders:
            return "h264_qsv"
        if "h264_amf" in encoders:
            return "h264_amf"
        return "libx264"

    def encode_args(self, final: bool = False) -> list[str]:
        if self.video_encoder == "h264_nvenc":
            cq = "15" if final else "16"
            return ["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", cq, "-b:v", "0", "-pix_fmt", "yuv420p"]
        if self.video_encoder == "h264_qsv":
            qp = "16" if final else "17"
            return ["-c:v", "h264_qsv", "-preset", "medium", "-global_quality", qp, "-pix_fmt", "yuv420p"]
        if self.video_encoder == "h264_amf":
            qp = "16" if final else "17"
            return ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", qp, "-qp_p", qp, "-pix_fmt", "yuv420p"]
        crf = "13" if final else "14"
        preset = "slow" if final else "medium"
        return ["-c:v", "libx264", "-preset", preset, "-crf", crf, "-profile:v", "high", "-pix_fmt", "yuv420p"]

    def run_ffmpeg_encode(self, prefix: list[str], suffix: list[str], final: bool = False) -> None:
        args = [*prefix, *self.encode_args(final=final), *suffix]
        try:
            self.run(args)
        except RuntimeError:
            if self.video_encoder == "libx264":
                raise
            failed_encoder = self.video_encoder
            self.video_encoder = "libx264"
            self.log(f"GPU encoder {failed_encoder} nije prosao; prebacujem render na libx264.")
            self.run([*prefix, *self.encode_args(final=final), *suffix])

    def ytdlp_args(self, *args: str) -> list[str]:
        command = [self.ytdlp or "yt-dlp"]
        if self.ffmpeg:
            command.extend(["--ffmpeg-location", str(self.ffmpeg)])
        if self.node:
            command.extend(["--js-runtimes", f"node:{self.node}"])
        command.extend(args)
        return command

    def quality_ladder(self, max_height: int) -> list[int]:
        ladder = [2160, 1440, 1080]
        return [height for height in ladder if MIN_SOURCE_HEIGHT <= height <= max_height] or [MIN_SOURCE_HEIGHT]

    def probe_video_quality(self, item: VideoItem) -> dict[str, float] | None:
        result = self.run(
            [
                *self.ytdlp_args(
                    "--dump-json",
                    "--skip-download",
                    "--no-playlist",
                    "--extractor-args",
                    "youtube:player_client=default",
                    item.url,
                ),
            ],
            log_output=False,
            check=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            self.bad_video_ids.add(item.video_id)
            self.log(f"Preskacem izvor koji ne mogu provjeriti: {item.title}")
            return None
        data = None
        for raw in reversed(result.stdout.splitlines()):
            try:
                data = json.loads(raw)
                break
            except json.JSONDecodeError:
                continue
        if not data:
            self.bad_video_ids.add(item.video_id)
            self.log(f"Preskacem izvor sa losim metadata odgovorom: {item.title}")
            return None

        formats = data.get("formats") or []
        best: dict[str, float] = {"height": 0, "width": 0, "fps": 0, "vbr": 0}
        for fmt in formats:
            if fmt.get("vcodec") in (None, "none"):
                continue
            height = int(fmt.get("height") or 0)
            width = int(fmt.get("width") or 0)
            fps = float(fmt.get("fps") or 0)
            vbr = float(fmt.get("vbr") or fmt.get("tbr") or 0)
            if height > best["height"] or (height == best["height"] and vbr > best["vbr"]):
                best = {"height": height, "width": width, "fps": fps, "vbr": vbr}
        if best["height"] < MIN_SOURCE_HEIGHT:
            self.bad_video_ids.add(item.video_id)
            self.log(f"Preskacem slab izvor prije downloada: {item.title} ({int(best['height'])}p)")
            return None
        self.log(f"Quality probe: {item.title} -> {int(best['height'])}p {int(best['fps'])}fps")
        return best

    def is_youtube_auth_error(self, output: str) -> bool:
        lowered = output.lower()
        return "sign in to confirm" in lowered or "not a bot" in lowered or "cookies" in lowered

    def is_unavailable_video_error(self, output: str) -> bool:
        lowered = output.lower()
        unavailable_markers = (
            "video unavailable",
            "this video is unavailable",
            "removed",
            "has been removed",
            "private video",
            "private",
            "deleted",
            "no longer available",
            "copyright claim",
            "members-only",
            "join this channel",
            "premieres in",
            "not available in your country",
            "not available",
            "uklonjen",
            "nedostupan",
            "privatan",
        )
        return any(marker in lowered for marker in unavailable_markers)

    def is_format_error(self, output: str) -> bool:
        lowered = output.lower()
        format_markers = (
            "requested format is not available",
            "no video formats found",
            "no such format",
            "requested formats are incompatible",
            "format is not available",
        )
        return any(marker in lowered for marker in format_markers)

    def compact_error(self, output: str) -> str:
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        important = [
            line
            for line in lines
            if "ERROR:" in line or "Sign in to confirm" in line or "not a bot" in line or "cookies" in line
        ]
        if self.is_youtube_auth_error(output):
            return YTDLP_AUTH_HINT
        if self.is_format_error(output):
            return "Trazeni kvalitet nije dostupan za ovaj video. Preskacem ga i nastavljam dalje."
        if self.is_unavailable_video_error(output):
            return YTDLP_UNAVAILABLE_HINT
        return "\n".join((important or lines)[-6:]) or "Komanda nije uspjela."

    def run(
        self,
        args: list[str],
        cwd: Path | None = None,
        log_output: bool = True,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        self.log("$ " + " ".join(f'"{a}"' if " " in a else a for a in args))
        env = os.environ.copy()
        for key in ("ALL_PROXY", "HTTPS_PROXY", "HTTP_PROXY", "all_proxy", "https_proxy", "http_proxy"):
            env.pop(key, None)
        process = subprocess.Popen(
            args,
            cwd=str(cwd or ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        output_lines: list[str] = []
        assert process.stdout is not None
        for line in process.stdout:
            line = line.rstrip()
            output_lines.append(line)
            if line and log_output:
                self.log(line)
        code = process.wait()
        output = "\n".join(output_lines)
        if check and code != 0:
            raise RuntimeError(self.compact_error(output or f"Command failed with exit code {code}"))
        return subprocess.CompletedProcess(args, code, output, "")

    def _legacy_search(self, person_name: str, limit: int) -> list[VideoItem]:
        query = f"ytsearch{limit * 4}:{person_name} best moments highlights 4k hd"
        self.log("Preskacem YouTube videe duze od 10 minuta.")
        self.log(f"Tražim najbolje YouTube rezultate za: {person_name}")
        result = self.run(
            [
                *self.ytdlp_args("--dump-json", "--skip-download", "--no-playlist", query),
            ],
            log_output=False,
        )
        items: list[VideoItem] = []
        for raw in result.stdout.splitlines():
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue

            duration = float(data.get("duration") or 0)
            title = clean_text(str(data.get("title") or "Untitled"))
            if duration < 20:
                continue
            if duration > MAX_SOURCE_SECONDS:
                self.log(f"Preskacem preko 10 min: {title} ({int(duration // 60)}:{int(duration % 60):02d})")
                continue
            width = int(data.get("width") or 0)
            height = int(data.get("height") or 0)
            view_count = int(data.get("view_count") or 0)
            like_count = int(data.get("like_count") or 0)
            video_id = str(data.get("id") or "")
            url = str(data.get("webpage_url") or data.get("original_url") or "")
            title_bonus = 0
            lowered = title.lower()
            for word in ("4k", "hd", "best", "skills", "moments", "highlights"):
                if word in lowered:
                    title_bonus += 1
            score = math.log10(view_count + 10) * 2 + math.log10(like_count + 10) + height / 360 + title_bonus
            items.append(VideoItem(title, url, video_id, duration, width, height, score))

        items.sort(key=lambda item: item.score, reverse=True)
        picked = items[:limit]
        for index, item in enumerate(picked, 1):
            self.log(f"{index:02d}. {item.title} ({int(item.duration)}s, score {item.score:.1f})")
        if not picked:
            raise RuntimeError("Nisam našao upotrebljive video rezultate.")
        return picked

    def _legacy_download(self, videos: list[VideoItem], max_height: int) -> list[Path]:
        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
        downloaded: list[Path] = []
        for index, item in enumerate(videos, 1):
            self.log(f"Skidam {index}/{len(videos)}: {item.title}")
            out_template = str(DOWNLOAD_DIR / "%(id)s.%(ext)s")
            self.run(
                [
                    *self.ytdlp_args(
                    "--no-playlist",
                    "-f",
                    f"bv*[height<={max_height}]+ba/b[height<={max_height}]/best",
                    "--merge-output-format",
                    "mp4",
                    "-o",
                    out_template,
                    item.url,
                    ),
                ]
            )
            candidates = sorted(DOWNLOAD_DIR.glob(f"{item.video_id}.*"), key=lambda p: p.stat().st_mtime, reverse=True)
            media = next((p for p in candidates if p.suffix.lower() in {".mp4", ".mkv", ".webm", ".mov"}), None)
            if media:
                downloaded.append(media)
                self.log(f"Sačuvano: {media.name}")
        if not downloaded:
            raise RuntimeError("Download nije proizveo nijedan video fajl.")
        return downloaded

    def search(self, person_name: str, limit: int) -> list[VideoItem]:
        search_count = min(max(limit, 1), SEARCH_CANDIDATE_LIMIT)
        normalized_person = score_text(person_name)
        query_subjects = [person_name]
        if normalized_person and normalized_person != person_name.lower():
            query_subjects.append(normalized_person)
        if "crvena" in normalized_person and "zvezda" in normalized_person:
            query_subjects.append("FK Crvena zvezda")
            query_subjects.append("Red Star Belgrade football")
        query_subjects = list(dict.fromkeys(subject.strip() for subject in query_subjects if subject.strip()))
        query_variants: list[str] = []
        for subject in query_subjects:
            query_variants.extend(
                [
                    f"{subject} 4K 2160p 1080p HD highlights goals football",
                    f"{subject} best goals highlights football",
                    f"{subject} official highlights",
                    f"{subject} utakmica golovi highlights",
                ]
            )
        query_variants = list(dict.fromkeys(query_variants))
        per_query_count = max(12, min(30, math.ceil(search_count / max(1, len(query_variants))) + 8))
        self.log("Skeniram javne YouTube rezultate bez otvaranja svakog videa.")
        self.log(f"Trazim rezervni bazen kandidata za: {person_name}")
        items: list[VideoItem] = []
        seen_ids: set[str] = set()
        name_words = focus_terms(person_name)
        rejected_for_topic = 0
        raw_results = 0
        for query_text in query_variants:
            query = f"ytsearch{per_query_count}:{query_text}"
            result = self.run(
                [
                    *self.ytdlp_args(
                        "--dump-json",
                        "--flat-playlist",
                        "--skip-download",
                        "--ignore-errors",
                        "--no-playlist",
                        query,
                    ),
                ],
                log_output=False,
                check=False,
            )
            if result.returncode != 0:
                self.log(f"YT scan je vratio upozorenje za '{query_text}', ali nastavljam: {self.compact_error(result.stdout)}")
            for raw in result.stdout.splitlines():
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                raw_results += 1

                duration = float(data.get("duration") or 0)
                title = clean_text(str(data.get("title") or "Untitled"))
                video_id = str(data.get("id") or "")
                if not video_id or video_id in seen_ids:
                    continue
                seen_ids.add(video_id)
                if 0 < duration < 20:
                    continue
                if duration > MAX_SOURCE_SECONDS:
                    self.log(f"Preskacem preko 10 min: {title} ({int(duration // 60)}:{int(duration % 60):02d})")
                    continue
                width = int(data.get("width") or 0)
                height = int(data.get("height") or 0)
                fps = int(data.get("fps") or 0)
                view_count = int(data.get("view_count") or 0)
                like_count = int(data.get("like_count") or 0)
                description = clean_text(str(data.get("description") or ""))
                channel = clean_text(str(data.get("channel") or data.get("uploader") or ""))
                url = str(data.get("webpage_url") or data.get("url") or data.get("original_url") or "")
                if not url.startswith("http"):
                    url = f"https://www.youtube.com/watch?v={video_id}"
                title_bonus = 0
                lowered = score_text(title)
                topic_text = score_text(" ".join((title, channel, description)))
                matched_terms = [word for word in name_words if word in topic_text]
                if name_words:
                    minimum_matches = 1 if len(name_words) <= 2 else 2
                    exact_subject = normalized_person and normalized_person in topic_text
                    if not exact_subject and len(matched_terms) < minimum_matches:
                        rejected_for_topic += 1
                        continue
                wants_football = any(word in normalized_person for word in ("fudbal", "football", "soccer"))
                if wants_football and any(word in topic_text for word in ("rukomet", "handball", "kosarka", "basketball", "pes ", "fifa ", "efootball", "master league")):
                    rejected_for_topic += 1
                    continue
                if "neymar" not in normalized_person and "neymar" in lowered:
                    rejected_for_topic += 1
                    continue
                exact_name_bonus = 14 if normalized_person and normalized_person in topic_text else 0
                word_match_bonus = len(matched_terms) * 4
                all_terms_bonus = 10 if name_words and all(word in topic_text for word in name_words[:2]) else 0
                for word, bonus in (
                    ("4k", 10),
                    ("2160", 8),
                    ("1080", 6),
                    ("hd", 4),
                    ("highlights", 3),
                    ("best", 2),
                    ("skills", 2),
                    ("moments", 2),
                    ("plays", 2),
                    ("goals", 2),
                    ("assists", 2),
                ):
                    if word in lowered:
                        title_bonus += bonus
                generic_penalty = 0
                for word in ("vs ", "against", "full game", "reaction", "interview", "press conference", "podcast"):
                    if word in lowered:
                        generic_penalty += 2
                quality_bonus = height / 300 + min(fps, 60) / 30
                score = (
                    math.log10(view_count + 10) * 2
                    + math.log10(like_count + 10)
                    + quality_bonus
                    + title_bonus
                    + exact_name_bonus
                    + word_match_bonus
                    + all_terms_bonus
                    - generic_penalty
                )
                items.append(VideoItem(title, url, video_id, duration, width, height, score))

        items.sort(key=lambda item: item.score, reverse=True)
        picked = items[:limit]
        if not raw_results:
            self.log("YouTube nije vratio ni jedan raw rezultat za ove upite; probaj krace ime teme ili drugi naziv.")
        if rejected_for_topic:
            self.log(f"Odbacio sam {rejected_for_topic} YouTube rezultata jer naslov ne odgovara temi '{person_name}'.")
        for index, item in enumerate(picked, 1):
            self.log(f"{index:02d}. {item.title} ({int(item.duration)}s, score {item.score:.1f})")
        if not picked:
            raise RuntimeError("Nisam nasao nijedan javni YouTube kandidat za ovu temu.")
        return picked

    def download(self, videos: list[VideoItem], max_height: int, target_count: int | None = None) -> list[Path]:
        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
        downloaded: list[Path] = []
        for index, item in enumerate(videos, 1):
            if target_count is not None and len(downloaded) >= target_count:
                break
            if item.video_id in self.bad_video_ids:
                continue
            self.progress("SRC", len(downloaded), target_count or len(videos))
            self.log(f"Skidam {index}/{len(videos)}: {item.title}")
            quality_info = self.probe_video_quality(item)
            if not quality_info:
                continue
            out_template = str(DOWNLOAD_DIR / "%(id)s.%(ext)s")
            started_at = time.time()
            downloaded_ok = False
            last_error = ""
            available_height = min(max_height, int(quality_info["height"]))
            for quality_height in self.quality_ladder(available_height):
                try:
                    self.run(
                        [
                            *self.ytdlp_args(
                                "--no-playlist",
                                "-N",
                                "4",
                                "--retries",
                                "2",
                                "--fragment-retries",
                                "2",
                                "-f",
                                f"bv*[height<={quality_height}][height>={MIN_SOURCE_HEIGHT}]+ba/b[height<={quality_height}][height>={MIN_SOURCE_HEIGHT}]",
                                "-S",
                                f"res:{quality_height},fps,vbr,codec:av01:vp9.2:vp9:h264,abr",
                                "--format-sort-force",
                                "--extractor-args",
                                "youtube:player_client=default",
                                "--merge-output-format",
                                "mp4",
                                "-o",
                                out_template,
                                item.url,
                            ),
                        ],
                        log_output=False,
                    )
                    downloaded_ok = True
                    if quality_height < max_height:
                        self.log(f"Kvalitet fallback za ovaj video: {quality_height}p")
                    break
                except RuntimeError as exc:
                    message = str(exc)
                    last_error = message
                    if self.is_youtube_auth_error(message) or self.is_unavailable_video_error(message):
                        break
                    if self.is_format_error(message):
                        self.log(f"{quality_height}p nije dostupan za {item.title}; probavam sljedeci dozvoljeni kvalitet.")
                    else:
                        self.log(f"{quality_height}p nije prosao za {item.title}; probavam nizi kvalitet.")
            if not downloaded_ok:
                self.bad_video_ids.add(item.video_id)
                if self.is_youtube_auth_error(last_error):
                    self.log(f"Preskacem video koji YouTube blokira: {item.title}")
                    continue
                if self.is_unavailable_video_error(last_error):
                    self.log(f"Preskacem nedostupan/uklonjen video: {item.title}")
                    continue
                if self.is_format_error(last_error):
                    self.log(f"Preskacem video bez 1080p+ kvaliteta: {item.title}")
                    continue
                self.log(f"Preskacem video zbog download greske: {last_error or 'nepoznata greska'}")
                continue
            candidates = sorted(DOWNLOAD_DIR.glob(f"{item.video_id}.*"), key=lambda p: p.stat().st_mtime, reverse=True)
            media = next(
                (
                    p
                    for p in candidates
                    if p.suffix.lower() in {".mp4", ".mkv", ".webm", ".mov"}
                ),
                None,
            )
            if media:
                if media.stat().st_mtime < started_at - 1:
                    self.log(f"Koristim vec skinut cache fajl: {media.name}")
                try:
                    media_info = self.media_info(media)
                except Exception as exc:
                    self.log(f"Preskacem fajl kojem ne mogu procitati trajanje: {media.name} ({exc})")
                    continue
                media_duration = media_info["duration"]
                media_height = int(media_info["height"])
                media_width = int(media_info["width"])
                if media_duration < 20:
                    self.bad_video_ids.add(item.video_id)
                    self.log(f"Preskacem prekratak video: {item.title} ({media_duration:.1f}s)")
                    continue
                if media_duration > MAX_SOURCE_SECONDS:
                    self.bad_video_ids.add(item.video_id)
                    self.log(f"Preskacem preko 10 min nakon downloada: {item.title} ({int(media_duration // 60)}:{int(media_duration % 60):02d})")
                    continue
                if min(media_height, media_width) < MIN_SOURCE_HEIGHT:
                    self.bad_video_ids.add(item.video_id)
                    self.log(f"Preskacem nizak kvalitet: {item.title} ({media_width}x{media_height})")
                    continue
                downloaded.append(media)
                self.progress("SRC", len(downloaded), target_count or len(videos))
                self.log(f"Sacuvano: {media.name} ({media_width}x{media_height})")
            else:
                self.log(f"Preskacem: download nije napravio video fajl za {item.title}")
        if not downloaded:
            raise RuntimeError(
                "Download nije proizveo nijedan video fajl. "
                + YTDLP_UNAVAILABLE_HINT
                + " "
                + YTDLP_AUTH_HINT
            )
        if target_count is not None and len(downloaded) < target_count:
            self.log(f"Upozorenje: nasao sam {len(downloaded)}/{target_count} dobrih videa; nastavljam sa dostupnim materijalom.")
        return downloaded

    def media_info(self, path: Path) -> dict[str, float]:
        if self.ffprobe:
            result = self.run(
                [
                    self.ffprobe,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration:stream=width,height",
                    "-of",
                    "json",
                    str(path),
                ],
                log_output=False,
            )
            data = json.loads(result.stdout)
            duration = float(data.get("format", {}).get("duration") or 0)
            video_stream = next((stream for stream in data.get("streams", []) if stream.get("width") and stream.get("height")), {})
            return {
                "duration": duration,
                "width": float(video_stream.get("width") or 0),
                "height": float(video_stream.get("height") or 0),
            }

        process = subprocess.run(
            [self.ffmpeg or "ffmpeg", "-hide_banner", "-i", str(path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", process.stdout)
        if not match:
            raise RuntimeError(f"Ne mogu procitati trajanje fajla: {path.name}")
        hours, minutes, seconds = match.groups()
        size_match = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", process.stdout)
        width = float(size_match.group(1)) if size_match else 0
        height = float(size_match.group(2)) if size_match else 0
        return {
            "duration": int(hours) * 3600 + int(minutes) * 60 + float(seconds),
            "width": width,
            "height": height,
        }

    def duration(self, path: Path) -> float:
        return self.media_info(path)["duration"]

    def build_plan(self, files: list[Path], target_seconds: float) -> list[ClipPlan]:
        self.log("Pravim plan rezova: brzi hook cut, zatim mix bez ponavljanja izvora.")
        plan: list[ClipPlan] = []
        file_durations = [(path, self.duration(path)) for path in files]
        max_source_span = max(CLIP_SECONDS * max(1.0, max(SPEED_PRESETS)), HOOK_CLIP_SECONDS * max(HOOK_SPEED_PRESETS)) + 0.2
        usable = [(path, duration) for path, duration in file_durations if duration <= MAX_SOURCE_SECONDS and duration > max_source_span + 2]
        if not usable:
            raise RuntimeError("Skinuti video fajlovi su prekratki za rezove.")
        if len(usable) < MIN_RENDER_SOURCES:
            raise RuntimeError(
                f"Premalo razlicitih kvalitetnih izvora za dobar remix: {len(usable)}/{MIN_RENDER_SOURCES}. "
                "Ne pravim 2 minute iz jednog istog videa."
            )

        hook_count = min(8, max(2, math.ceil(HOOK_SECONDS / max(0.2, HOOK_CLIP_SECONDS - TRANSITION_SECONDS))))
        hook_duration = hook_count * (HOOK_CLIP_SECONDS - TRANSITION_SECONDS) + TRANSITION_SECONDS
        remaining_seconds = max(0.0, target_seconds - hook_duration)
        body_count = max(1, math.ceil((remaining_seconds - TRANSITION_SECONDS) / (CLIP_SECONDS - TRANSITION_SECONDS)))
        needed = hook_count + body_count
        last_source: Path | None = None
        source_slots: dict[Path, list[float]] = {}
        base_anchors = [0.08, 0.16, 0.27, 0.39, 0.52, 0.64, 0.76, 0.88]
        for path, _duration in usable:
            anchors = base_anchors[:]
            random.shuffle(anchors)
            source_slots[path] = anchors
        cursor = 0
        while len(plan) < needed:
            is_hook = len(plan) < hook_count
            path, duration = usable[cursor % len(usable)]
            if last_source == path and len(usable) > 1:
                for offset in range(1, len(usable)):
                    candidate_path, candidate_duration = usable[(cursor + offset) % len(usable)]
                    if candidate_path != last_source:
                        path, duration = candidate_path, candidate_duration
                        cursor += offset
                        break
            if not source_slots[path]:
                anchors = base_anchors[:]
                random.shuffle(anchors)
                source_slots[path] = anchors
            anchor = source_slots[path].pop()
            jitter = random.uniform(-0.06, 0.06)
            clip_duration = HOOK_CLIP_SECONDS if is_hook else CLIP_SECONDS
            playback_speed = random.choice(HOOK_SPEED_PRESETS if is_hook else SPEED_PRESETS)
            source_span = clip_duration * max(1.0, playback_speed) + 0.2
            start = max(0.0, min(duration - source_span - 0.5, duration * max(0.02, min(0.95, anchor + jitter))))
            plan.append(
                ClipPlan(
                    source=path,
                    source_title=path.stem,
                    start=start,
                    duration=clip_duration,
                    filter_style=random.choice(FILTER_STYLES),
                    playback_speed=playback_speed,
                    is_hook=is_hook,
                )
            )
            last_source = path
            cursor += 1
            self.progress("CUT", len(plan), needed)

        planned_seconds = sum(clip.duration for clip in plan) - TRANSITION_SECONDS * max(0, len(plan) - 1)
        self.log(f"Planirano trajanje: {planned_seconds:.1f}s iz {len(usable)} razlicitih izvora.")
        self.log(f"Hook cut: prvih {hook_count} rezova su brzi uvodni kadrovi.")
        return plan[:needed]

    def make_segments(self, plan: list[ClipPlan], max_height: int) -> list[Path]:
        SEGMENT_DIR.mkdir(parents=True, exist_ok=True)
        run_dir = SEGMENT_DIR / f"run_{time.strftime('%Y%m%d_%H%M%S')}_{random.randint(1000, 9999)}"
        run_dir.mkdir(parents=True, exist_ok=True)
        self.log(f"Segment folder: {run_dir}")
        height = min(max_height, 2160)
        render_height = 2560 if max_height >= 1440 else 1920
        render_width = render_height * 9 // 16
        crop_filter = "crop='min(iw,ih*9/16)':'min(ih,iw*16/9)'"
        render_width -= render_width % 2
        render_height -= render_height % 2
        segments: list[Path] = []
        for index, clip in enumerate(plan):
            self.progress("FX", index + 1, len(plan))
            out = run_dir / f"clip_{index:03d}.mp4"
            zoom = 1.015 + (index % 7) * 0.014
            zoom_width = int(render_width * zoom) // 2 * 2
            zoom_height = int(render_height * zoom) // 2 * 2
            source_span = clip.duration * max(1.0, clip.playback_speed) + 0.2
            vf = (
                f"scale=-2:{height}:flags=lanczos+accurate_rnd+full_chroma_int,"
                f"{crop_filter},"
                f"{SOURCE_CLEANUP},"
                f"scale={render_width}:{render_height}:flags=lanczos+accurate_rnd+full_chroma_int,"
                f"setpts=PTS/{clip.playback_speed:.3f},"
                f"trim=duration={clip.duration:.3f},setpts=PTS-STARTPTS,"
                f"{clip.filter_style},"
                f"scale={zoom_width}:{zoom_height}:flags=lanczos+accurate_rnd+full_chroma_int,crop={render_width}:{render_height},setsar=1,"
                "fps=60,"
                "format=yuv420p"
            )
            speed_label = "normal" if abs(clip.playback_speed - 1.0) < 0.01 else f"{clip.playback_speed:.2f}x"
            phase = "HOOK" if clip.is_hook else "BODY"
            self.log(f"{phase} rez {index + 1}/{len(plan)}: {clip.source.name} @ {clip.start:.1f}s | speed {speed_label} | FX")
            self.run_ffmpeg_encode(
                [
                    self.ffmpeg or "ffmpeg",
                    "-y",
                    "-threads",
                    "0",
                    "-ss",
                    f"{clip.start:.3f}",
                    "-i",
                    str(clip.source),
                    "-t",
                    f"{source_span:.3f}",
                    "-vf",
                    vf,
                    "-an",
                    "-r",
                    "60",
                ],
                [
                    str(out),
                ],
                final=False,
            )
            if not out.exists() or out.stat().st_size <= 0:
                raise RuntimeError(f"FFmpeg nije napravio segment {index + 1}/{len(plan)}: {out}")
            segments.append(out)
        return segments

    def combine(self, segments: list[Path], output: Path, clip_durations: list[float] | None = None) -> Path:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        missing_segments = [segment for segment in segments if not segment.exists() or segment.stat().st_size <= 0]
        if missing_segments:
            preview = ", ".join(str(path) for path in missing_segments[:3])
            raise RuntimeError(
                f"Nedostaje {len(missing_segments)} renderovanih segmenta prije finalnog spajanja: {preview}. "
                "Zatvori stari prozor softvera, pokreni ga ponovo i pusti render opet."
            )
        transition_seconds = TRANSITION_SECONDS
        durations = clip_durations or [CLIP_SECONDS] * len(segments)
        filter_script = WORK_DIR / "xfade_filter.txt"
        args = [self.ffmpeg or "ffmpeg", "-y", "-threads", "0"]
        for segment in segments:
            args.extend(["-i", str(segment)])

        lines = []
        for index in range(len(segments)):
            lines.append(
                f"[{index}:v]settb=expr=1/60,format=yuv420p,setsar=1[v{index}];"
            )

        current_label = "v0"
        current_duration = durations[0] if durations else CLIP_SECONDS
        transition_bag = TRANSITION_STYLES[:]
        random.shuffle(transition_bag)
        for index in range(1, len(segments)):
            if not transition_bag:
                transition_bag = TRANSITION_STYLES[:]
                random.shuffle(transition_bag)
            transition = transition_bag.pop()
            offset = max(0.0, current_duration - transition_seconds)
            next_label = f"x{index}"
            lines.append(
                f"[{current_label}][v{index}]xfade=transition={transition}:duration={transition_seconds}:offset={offset:.3f},fps=60,format=yuv420p,setsar=1[{next_label}];"
            )
            current_label = next_label
            current_duration += durations[index] - transition_seconds

        polished_label = "polished"
        lines.append(f"[{current_label}]{FINAL_POLISH},format=yuv420p,setsar=1[{polished_label}];")

        filter_script.write_text("\n".join(lines), encoding="utf-8")
        final_duration = min(TARGET_SECONDS, current_duration)
        args.extend(
            [
                "-filter_complex_script",
                str(filter_script),
                "-map",
                f"[{polished_label}]",
                "-t",
                f"{final_duration:.3f}",
            ]
        )
        self.log("Spajam finalni video sa različitim prelazima.")
        self.progress("MIX", len(segments), len(segments))
        self.run_ffmpeg_encode(args, ["-movflags", "+faststart", str(output)], final=True)
        return output

    def generate(self, person_name: str, limit: int = TARGET_SOURCE_COUNT, max_height: int = DEFAULT_HEIGHT) -> Path:
        ok, message = self.check_tools()
        self.log(message)
        if not ok:
            raise RuntimeError(message)
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        limit = max(MIN_RENDER_SOURCES, min(int(limit), SEARCH_CANDIDATE_LIMIT))
        max_height = max(MIN_SOURCE_HEIGHT, min(int(max_height), DEFAULT_HEIGHT))
        candidate_limit = min(max(limit * 12, limit + 60), SEARCH_CANDIDATE_LIMIT)
        minimum_sources = min(MIN_SOURCE_COUNT, limit)
        self.log(f"Trazim rezervne kandidate: cilj {limit}, minimum {minimum_sources}, skeniram do {candidate_limit} rezultata.")
        videos = self.search(person_name, candidate_limit)
        files = self.download(videos, max_height, target_count=limit)
        if len(files) < minimum_sources:
            raise RuntimeError(
                f"Samo {len(files)}/{minimum_sources} razlicitih videa je proslo 1080p+ provjeru. "
                "Ne pravim ponavljajuci 2-minutni edit iz premalo izvora; probaj siri naziv teme ili manji broj izvora."
            )
        if len(files) < limit:
            self.log(f"Upozorenje: nasao sam {len(files)}/{limit} dobrih izvora; render ce koristiti sve dostupne izvore.")
        plan = self.build_plan(files, TARGET_SECONDS)
        segments = self.make_segments(plan, max_height)
        safe_name = "".join(ch if ch.isalnum() else "_" for ch in person_name).strip("_") or "remix"
        output = OUTPUT_DIR / f"{safe_name}_{time.strftime('%Y%m%d_%H%M%S')}.mp4"
        return self.combine(segments, output, [clip.duration for clip in plan])


class App(Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("920x680")
        self.minsize(840, 600)
        self.configure(bg="#07111f")
        self.logo_image = None
        self.banner_image = None
        self.window_icon = None
        self.window_icon = self._create_hacker_icon()
        self.iconphoto(True, self.window_icon)
        self.log_queue: queue.Queue[str] = queue.Queue()
        self.worker: threading.Thread | None = None

        self.name_var = StringVar(value="Luka Modric")
        self.limit_var = IntVar(value=DEFAULT_VIDEO_LIMIT)
        self.height_var = IntVar(value=DEFAULT_HEIGHT)
        self.rights_var = BooleanVar(value=False)
        self.status_var = StringVar(value="Spremno")
        self.phase_var = StringVar(value="IDLE")
        self.counter_var = StringVar(value="000/000")

        self._style()
        self._build()
        self.after(100, self._drain_logs)

    def _create_hacker_icon(self):
        icon = PhotoImage(width=48, height=48)
        icon.put("#05070d", to=(0, 0, 48, 48))
        cyan = "#22d3ee"
        pink = "#ff4fd8"
        green = "#39ff88"
        yellow = "#ffd166"
        pixels = [
            (10, 25, cyan), (12, 22, cyan), (14, 20, cyan), (17, 18, cyan), (20, 17, cyan),
            (24, 18, cyan), (28, 20, cyan), (31, 23, cyan), (34, 25, cyan), (37, 24, cyan),
            (40, 21, pink), (39, 27, pink), (34, 30, cyan), (29, 31, cyan), (24, 30, cyan),
            (20, 28, cyan), (16, 30, green), (13, 34, green), (22, 18, yellow), (27, 19, yellow),
        ]
        for x, y, color in pixels:
            icon.put(color, to=(x, y, x + 4, y + 4))
        for x in range(7, 41, 8):
            icon.put("#7c3aed", to=(x, 39, x + 3, 42))
        return icon

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        self.colors = {
            "bg": "#07111f",
            "panel": "#102033",
            "panel_2": "#162a42",
            "line": "#42617f",
            "text": "#f8fafc",
            "muted": "#b6c7dc",
            "accent": "#14b8a6",
            "accent_2": "#f59e0b",
            "button": "#1f3a5f",
            "button_active": "#2b527f",
        }
        style.configure("TFrame", background=self.colors["bg"])
        style.configure("Shell.TFrame", background=self.colors["bg"])
        style.configure("Brand.TFrame", background=self.colors["panel"])
        style.configure("Panel.TFrame", background=self.colors["panel"])
        style.configure("Card.TFrame", background=self.colors["panel_2"])
        style.configure("TLabel", background=self.colors["bg"], foreground=self.colors["text"], font=("Segoe UI", 10))
        style.configure("Brand.TLabel", background=self.colors["panel"], foreground=self.colors["text"], font=("Segoe UI", 10))
        style.configure("BrandMuted.TLabel", background=self.colors["panel"], foreground=self.colors["muted"], font=("Segoe UI", 9))
        style.configure("Muted.TLabel", background=self.colors["bg"], foreground=self.colors["muted"], font=("Segoe UI", 9))
        style.configure("Panel.TLabel", background=self.colors["panel"], foreground=self.colors["text"], font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=self.colors["panel_2"], foreground=self.colors["text"], font=("Segoe UI", 10))
        style.configure("CardMuted.TLabel", background=self.colors["panel_2"], foreground=self.colors["muted"], font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=self.colors["bg"], foreground=self.colors["text"], font=("Consolas", 20, "bold"))
        style.configure("Subtitle.TLabel", background=self.colors["bg"], foreground=self.colors["muted"], font=("Consolas", 9))
        style.configure("Accent.TButton", background=self.colors["accent"], foreground="#031018", borderwidth=0, font=("Segoe UI", 11, "bold"), padding=(22, 12))
        style.map("Accent.TButton", background=[("active", "#2dd4bf"), ("disabled", "#31465f")], foreground=[("disabled", "#dbeafe")])
        style.configure("TButton", background=self.colors["button"], foreground=self.colors["text"], borderwidth=0, font=("Segoe UI", 10), padding=(14, 9))
        style.map("TButton", background=[("active", self.colors["button_active"]), ("disabled", "#26384c")])
        style.configure("TCheckbutton", background=self.colors["panel"], foreground=self.colors["text"], font=("Segoe UI", 9))
        style.map("TCheckbutton", background=[("active", self.colors["panel"])], foreground=[("disabled", self.colors["muted"])])
        style.configure("TEntry", fieldbackground="#0b1f33", foreground=self.colors["text"], insertcolor=self.colors["text"], bordercolor=self.colors["line"], lightcolor=self.colors["line"], darkcolor=self.colors["line"], padding=(10, 9))
        style.configure("TCombobox", fieldbackground="#0b1f33", background="#0b1f33", foreground=self.colors["text"], arrowcolor=self.colors["accent_2"], bordercolor=self.colors["line"], lightcolor=self.colors["line"], darkcolor=self.colors["line"], padding=(8, 7))
        style.configure("TSpinbox", fieldbackground="#0b1f33", foreground=self.colors["text"], bordercolor=self.colors["line"], lightcolor=self.colors["line"], darkcolor=self.colors["line"], arrowsize=15)

    def _draw_logo(self, parent):
        canvas = Canvas(parent, width=142, height=96, bg=self.colors["panel"], highlightthickness=0)
        canvas.create_rectangle(0, 0, 142, 96, fill=self.colors["panel"], outline=self.colors["line"])
        for x in range(8, 136, 16):
            canvas.create_text(x, 10 + (x % 3) * 8, text="01", fill="#203047", font=("Consolas", 7))
        canvas.create_line(16, 58, 34, 42, 58, 35, 84, 38, 108, 50, 126, 45, fill="#22d3ee", width=4, smooth=True)
        canvas.create_line(17, 60, 40, 67, 68, 66, 92, 58, 112, 52, fill="#ff4fd8", width=2, smooth=True)
        canvas.create_polygon(38, 43, 48, 22, 62, 37, fill="#7c3aed", outline="#22d3ee")
        canvas.create_polygon(36, 65, 22, 82, 52, 68, fill="#39ff88", outline="#22d3ee")
        canvas.create_polygon(111, 49, 132, 36, 124, 55, fill="#ff4fd8", outline="#22d3ee")
        canvas.create_oval(93, 41, 97, 45, fill="#ffd166", outline="#ffd166")
        code_marks = [
            (15, 26, "<"), (26, 35, "{"), (48, 31, "/>"), (64, 50, "0x"),
            (78, 33, "λ"), (96, 59, "&&"), (114, 27, "}")
        ]
        for x, y, text in code_marks:
            canvas.create_text(x, y, text=text, fill="#ffd166", font=("Consolas", 8, "bold"))
        canvas.create_text(70, 84, text="CODE_DOLPHIN", fill="#39ff88", font=("Consolas", 8, "bold"))
        return canvas

    def _draw_banner(self, width: int = 860, height: int = 128):
        if not hasattr(self, "banner_canvas"):
            return
        canvas = self.banner_canvas
        width = max(1, width)
        height = max(1, height)
        canvas.delete("all")
        canvas.create_rectangle(0, 0, width, height, fill=self.colors["bg"], outline="")
        if BANNER_IMAGE.exists():
            if Image and ImageTk:
                try:
                    image = Image.open(BANNER_IMAGE).convert("RGB")
                    resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
                    if ImageOps:
                        image = ImageOps.fit(image, (width, height), method=resample, centering=(0.5, 0.5))
                    else:
                        image = image.resize((width, height), resample)
                    self.banner_image = ImageTk.PhotoImage(image)
                    canvas.create_image(0, 0, anchor="nw", image=self.banner_image)
                except Exception:
                    self.banner_image = None
            if not self.banner_image:
                self.banner_image = PhotoImage(file=str(BANNER_IMAGE))
                canvas.create_image(0, 0, anchor="nw", image=self.banner_image)
        canvas.create_text(20, 29, text="REMIX CONSOLE", fill="#020617", font=("Consolas", 19, "bold"), anchor="w")
        canvas.create_text(18, 27, text="REMIX CONSOLE", fill="#e6edf3", font=("Consolas", 19, "bold"), anchor="w")
        canvas.create_text(20, 58, text="yt source scan -> topic rank -> quality probe -> 9:16 render", fill="#020617", font=("Consolas", 9), anchor="w")
        canvas.create_text(18, 56, text="yt source scan -> topic rank -> quality probe -> 9:16 render", fill="#dbeafe", font=("Consolas", 9), anchor="w")

    def _build(self):
        shell = ttk.Frame(self, style="Shell.TFrame", padding=14)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        main = ttk.Frame(shell, style="Shell.TFrame")
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(5, weight=1)

        banner = Canvas(main, height=128, bg=self.colors["bg"], highlightthickness=0)
        banner.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.banner_canvas = banner
        banner.bind("<Configure>", lambda event: self._draw_banner(event.width, event.height))
        self._draw_banner(860, 128)

        controls = ttk.Frame(main, style="Panel.TFrame", padding=12)
        controls.grid(row=1, column=0, sticky="new")
        controls.columnconfigure(0, weight=1)
        controls.columnconfigure(1, weight=1)
        controls.columnconfigure(2, weight=1)

        ttk.Label(controls, text="Ime ili tema", style="Panel.TLabel", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        name_entry = ttk.Entry(controls, textvariable=self.name_var, font=("Consolas", 12))
        name_entry.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 12))

        source_card = ttk.Frame(controls, style="Card.TFrame", padding=10)
        source_card.grid(row=2, column=0, sticky="ew", padx=(0, 8))
        source_card.columnconfigure(0, weight=1)
        ttk.Label(source_card, text="Izvori", style="CardMuted.TLabel", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Spinbox(source_card, from_=3, to=30, textvariable=self.limit_var, width=7).grid(row=1, column=0, sticky="w", pady=(8, 4))
        ttk.Label(source_card, text="koliko dobrih videa da skine", style="CardMuted.TLabel").grid(row=2, column=0, sticky="w")

        quality_card = ttk.Frame(controls, style="Card.TFrame", padding=10)
        quality_card.grid(row=2, column=1, sticky="ew", padx=(0, 8))
        quality_card.columnconfigure(0, weight=1)
        ttk.Label(quality_card, text="Kvalitet", style="CardMuted.TLabel", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            quality_card,
            textvariable=self.height_var,
            values=[1080, 1440, 2160],
            width=8,
            state="readonly",
        ).grid(row=1, column=0, sticky="w", pady=(8, 4))
        ttk.Label(quality_card, text="fallback ide prema 1080p", style="CardMuted.TLabel").grid(row=2, column=0, sticky="w")

        render_card = ttk.Frame(controls, style="Card.TFrame", padding=10)
        render_card.grid(row=2, column=2, sticky="ew")
        ttk.Label(render_card, text="Render", style="CardMuted.TLabel", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(render_card, text="sports edit", style="Card.TLabel", font=("Consolas", 11, "bold")).grid(row=1, column=0, sticky="w", pady=(8, 4))
        ttk.Label(render_card, text="fast cuts + FX", style="CardMuted.TLabel").grid(row=2, column=0, sticky="w")

        ttk.Checkbutton(
            controls,
            variable=self.rights_var,
            text="Potvrdjujem da imam pravo koristiti/downloadovati ove videe ili radim s vlastitim/licenciranim materijalom.",
        ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(12, 0))

        buttons = ttk.Frame(main, style="Shell.TFrame")
        buttons.grid(row=2, column=0, sticky="ew", pady=12)
        self.generate_button = ttk.Button(buttons, text="RUN REMIX", style="Accent.TButton", command=self.start)
        self.generate_button.pack(side="left")
        ttk.Button(buttons, text="Otvori exports", command=self.open_exports).pack(side="left", padx=10)
        ttk.Label(buttons, textvariable=self.status_var, style="Muted.TLabel").pack(side="right")

        meter = ttk.Frame(main, style="Panel.TFrame", padding=(12, 8))
        meter.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(meter, textvariable=self.phase_var, style="Panel.TLabel", font=("Consolas", 12, "bold")).pack(side="left")
        ttk.Label(meter, textvariable=self.counter_var, style="Panel.TLabel", font=("Consolas", 24, "bold")).pack(side="right")

        log_panel = ttk.Frame(main, style="Panel.TFrame", padding=10)
        log_panel.grid(row=4, column=0, sticky="nsew")
        log_panel.columnconfigure(0, weight=1)
        log_panel.rowconfigure(1, weight=1)
        ttk.Label(log_panel, text="render.log", style="Panel.TLabel", font=("Consolas", 10, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.log_text = Text(
            log_panel,
            bg="#061826",
            fg="#67e8f9",
            insertbackground="#cfe0f3",
            relief="flat",
            borderwidth=0,
            padx=12,
            pady=12,
            wrap="word",
            height=10,
            font=("Cascadia Mono", 9),
        )
        self.log_tags = ("log_cyan", "log_green", "log_pink", "log_yellow")
        self.log_tag_index = 0
        self.log_text.tag_configure("log_cyan", foreground="#67e8f9")
        self.log_text.tag_configure("log_green", foreground="#86efac")
        self.log_text.tag_configure("log_pink", foreground="#f0abfc")
        self.log_text.tag_configure("log_yellow", foreground="#fde68a")
        self.log_text.tag_configure("log_error", foreground="#fb7185")
        self.log_text.tag_configure("log_command", foreground="#c4b5fd")
        self.log_text.tag_configure("log_done", foreground="#86efac")
        self.log_text.grid(row=1, column=0, sticky="nsew")

    def log(self, message: str):
        self.log_queue.put(message)

    def _drain_logs(self):
        while True:
            try:
                message = self.log_queue.get_nowait()
            except queue.Empty:
                break
            if message.startswith("PROGRESS|"):
                _tag, phase, current, total = message.split("|", 3)
                self.phase_var.set(phase[:8].upper())
                self.counter_var.set(f"{int(current):03d}/{int(total):03d}")
                continue
            lowered = message.lower()
            if message.startswith("$"):
                continue
            if "quality probe" in lowered or "sacuvano" in lowered or "preskacem" in lowered or "upozorenje" in lowered or "gotovo" in lowered or "greska" in lowered:
                pass
            elif "rez " in lowered and not lowered.startswith("hook"):
                continue
            if message.startswith("$"):
                tag = "log_command"
            elif "gre" in lowered or "error" in lowered or "failed" in lowered:
                tag = "log_error"
            elif "gotovo" in lowered or "sacuvano" in lowered:
                tag = "log_done"
            else:
                tag = self.log_tags[self.log_tag_index % len(self.log_tags)]
                self.log_tag_index += 1
            self.log_text.insert("end", message + "\n", tag)
            lines = int(self.log_text.index("end-1c").split(".")[0])
            if lines > 16:
                self.log_text.delete("1.0", f"{lines - 15}.0")
            self.log_text.see("end")
        self.after(100, self._drain_logs)

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror(APP_NAME, "Upiši ime ili temu.")
            return
        if not self.rights_var.get():
            messagebox.showwarning(APP_NAME, "Prvo potvrdi da imaš pravo koristiti izabrane videe.")
            return
        try:
            limit = int(self.limit_var.get())
            max_height = int(self.height_var.get())
        except Exception:
            messagebox.showerror(APP_NAME, "Broj videa i kvalitet moraju biti validni brojevi.")
            return
        self.generate_button.configure(state="disabled")
        self.status_var.set("Radim...")
        self.phase_var.set("START")
        self.counter_var.set("000/000")
        self.log_text.delete("1.0", "end")
        engine = RemixEngine(self.log)

        def task():
            try:
                output = engine.generate(name, limit=limit, max_height=max_height)
                self.log(f"Gotovo: {output}")
                self.after(0, lambda: self.status_var.set(f"Gotovo: {output.name}"))
                self.after(0, lambda: self.phase_var.set("DONE"))
                self.after(0, lambda: messagebox.showinfo(APP_NAME, f"Video je spreman:\n{output}"))
            except Exception as exc:
                self.log(f"GREŠKA: {exc}")
                self.after(0, lambda: self.status_var.set("Greška"))
                self.after(0, lambda: self.phase_var.set("ERROR"))
                self.after(0, lambda exc=exc: messagebox.showerror(APP_NAME, str(exc)))
            finally:
                self.after(0, lambda: self.generate_button.configure(state="normal"))

        self.worker = threading.Thread(target=task, daemon=True)
        self.worker.start()

    def open_exports(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(OUTPUT_DIR)


if __name__ == "__main__":
    random.seed()
    App().mainloop()
