import os, subprocess, asyncio
from typing import List, Dict, Any
from PIL import Image
from image_utils import compose_question_on_image
from audio_utils import generate_question_audio


def _get_ffmpeg():
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def create_question_video(
    question: Dict[str, Any],
    image_path: str,
    output_path: str,
    style: str = "default",
    max_duration: int = 60,
) -> str:
    img_dir = os.path.dirname(output_path)
    os.makedirs(img_dir, exist_ok=True)
    frame_path = os.path.join(img_dir, f"frame_{question.get('id', 'new')}.jpg")
    audio_path = os.path.join(img_dir, f"audio_{question.get('id', 'new')}.mp3")

    if not image_path or not __import__("os").path.exists(image_path):
        from image_utils import create_question_card
        import tempfile
        tmp_dir = tempfile.mkdtemp()
        create_question_card(question, tmp_dir, style)
        frame_path = os.path.join(tmp_dir, [f for f in os.listdir(tmp_dir) if f.endswith(".jpg")][0])
    else:
        compose_question_on_image(image_path, question, frame_path, style)
    asyncio.run(generate_question_audio(question, audio_path))

    ffmpeg = _get_ffmpeg()
    if not os.path.exists(frame_path):
        raise Exception(f"\u5e27\u56fe\u7247\u672a\u751f\u6210: {frame_path}")

    cmd = [
        ffmpeg, "-y",
        "-loop", "1",
        "-i", frame_path,
        "-i", audio_path,
        "-c:v", "libx264",
        "-t", str(max_duration),
        "-pix_fmt", "yuv420p",
        "-shortest",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"\u89c6\u9891\u5408\u6210\u5931\u8d25: {result.stderr[:500]}")

    for f in [frame_path]:
        try:
            os.remove(f)
        except Exception:
            pass
    return output_path


def batch_create_videos(
    questions: List[Dict[str, Any]],
    image_path: str,
    output_dir: str,
    style: str = "default",
    max_duration: int = 60,
    max_count: int = 50,
) -> List[str]:
    questions = questions[:max_count]
    outputs = []
    for q in questions:
        qid = q.get("id", "new")
        content_short = q.get("content", "")[:20]
        safe = "".join(c for c in content_short if c.isalnum() or c in "._- ").strip()
        out_name = f"video_{qid}_{safe}.mp4" if safe else f"video_{qid}.mp4"
        out_path = os.path.join(output_dir, out_name)
        try:
            create_question_video(q, image_path, out_path, style, max_duration)
            outputs.append(out_path)
        except Exception as e:
            print(f"\u89c6\u9891\u5408\u6210\u5931\u8d25 [{qid}]: {e}")
            continue
    return outputs
