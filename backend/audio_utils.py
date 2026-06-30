import os
import asyncio
from typing import List, Dict, Any


async def generate_tts(text: str, output_path: str, voice: str = "zh-CN-XiaoxiaoNeural", rate: str = "+0%") -> str:
    """
    使用 edge-tts 生成中文配音。
    可用中文声音: zh-CN-XiaoxiaoNeural(女), zh-CN-YunxiNeural(男), zh-CN-XiaoyiNeural(女童)
    """
    try:
        import edge_tts
        communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
        await communicate.save(output_path)
        return output_path
    except ImportError:
        raise Exception("edge-tts 未安装，请运行: pip install edge-tts")
    except Exception as e:
        raise Exception(f"配音生成失败: {str(e)}")


def generate_tts_sync(text: str, output_path: str, voice: str = "zh-CN-XiaoxiaoNeural") -> str:
    """同步包装"""
    return asyncio.run(generate_tts(text, output_path, voice))


async def generate_question_audio(
    question: Dict[str, Any],
    output_path: str,
    voice: str = "zh-CN-XiaoxiaoNeural",
    include_answer: bool = False,
) -> str:
    """为单道题生成配音"""
    content = question.get("content", "")
    options = question.get("options", [])
    answer = question.get("answer", "")

    text_parts = [f"题目：{content}"]

    for i, opt in enumerate(options):
        marker = chr(65 + i)
        # Strip "A. " prefix if present to avoid reading the letter twice
        clean_opt = opt
        if len(opt) >= 3 and opt[1] == "." and opt[0].isalpha():
            clean_opt = opt[3:].strip()
        text_parts.append(f"{marker}. {clean_opt}")

    if include_answer and answer:
        text_parts.append(f"正确答案是：{answer}")

    full_text = "。".join(text_parts)
    return await generate_tts(full_text, output_path, voice)


async def generate_batch_audio(
    questions: List[Dict[str, Any]],
    output_dir: str,
    voice: str = "zh-CN-XiaoxiaoNeural",
) -> List[str]:
    """批量生成配音"""
    os.makedirs(output_dir, exist_ok=True)
    outputs = []
    tasks = []

    for q in questions:
        qid = q.get("id", "new")
        out_path = os.path.join(output_dir, f"audio_{qid}.mp3")
        task = generate_question_audio(q, out_path, voice)
        tasks.append(task)
        outputs.append(out_path)

    await asyncio.gather(*tasks)
    return outputs


def generate_batch_audio_sync(questions: List[Dict[str, Any]], output_dir: str) -> List[str]:
    return asyncio.run(generate_batch_audio(questions, output_dir))
