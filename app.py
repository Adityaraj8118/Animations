import subprocess
import tempfile
from pathlib import Path

import streamlit as st
import imageio_ffmpeg

from sakura_animation import render_frame, W, H, FPS, DURATION

st.set_page_config(page_title="Sakura Growth Animation", page_icon="🌸", layout="centered")

@st.cache_data(show_spinner=False)
def build_preview():
    """Render the animation once, then cache the MP4 for this app session."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    output = Path(tempfile.gettempdir()) / "sakura_live_preview.mp4"

    command = [
        ffmpeg, "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", str(FPS),
        "-i", "-",
        "-an",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "24",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output),
    ]

    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        total_frames = int(DURATION * FPS)
        progress = st.progress(0, text="Creating the Sakura animation…")
        for frame_number in range(total_frames):
            frame = render_frame(frame_number / FPS)
            process.stdin.write(frame.tobytes())
            if frame_number % FPS == 0:
                progress.progress(
                    min((frame_number + 1) / total_frames, 1.0),
                    text=f"Rendering preview: {frame_number // FPS}/{int(DURATION)} seconds",
                )
        process.stdin.close()
        stderr = process.stderr.read()
        return_code = process.wait()
        progress.empty()
        if return_code != 0:
            raise RuntimeError(stderr.decode("utf-8", errors="replace")[-3000:])
    except Exception:
        if process.poll() is None:
            process.kill()
        raise
    return output.read_bytes()


st.title("🌸 Sakura Tree Growth")
st.caption("A looping preview of the particle-powered Sakura tree animation.")

st.info("The animation is rendered when the app starts for the first time. It may take a little while; later page loads use the cached video.")

try:
    video_bytes = build_preview()
    st.video(video_bytes, autoplay=True, loop=True, muted=True)
    st.caption("Autoplay is muted because most browsers block autoplay when sound is enabled.")
except Exception as exc:
    st.error("The animation preview could not be rendered.")
    st.exception(exc)

st.caption("Built with Python, Streamlit, Pillow, NumPy and OpenCV.")
