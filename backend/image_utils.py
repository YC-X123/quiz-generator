import os
from typing import List, Dict, Any
from PIL import Image, ImageDraw, ImageFont

FONT_PATHS = [
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
]

FONT_SIZE_TITLE = 48
FONT_SIZE_CONTENT = 36
FONT_SIZE_OPTION = 32
FONT_SIZE_ANSWER = 28

DOPAMINE_COLORS = [
    (255, 107, 53),
    (0, 180, 216),
    (255, 209, 102),
    (155, 93, 229),
]

_font_cache = {}


def _get_font(size: int):
    key = (tuple(FONT_PATHS), size)
    if key in _font_cache:
        return _font_cache[key]
    for fp in FONT_PATHS:
        if os.path.exists(fp):
            try:
                f = ImageFont.truetype(fp, size)
                _font_cache[key] = f
                return f
            except Exception:
                continue
    _font_cache[key] = ImageFont.load_default()
    return _font_cache[key]


def _get_bold_font(size: int):
    for fp in ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc"]:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return _get_font(size)


def wrap_text(text: str, font, max_width: int) -> List[str]:
    lines = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current_line = ""
        for ch in paragraph:
            test_line = current_line + ch
            bbox = font.getbbox(test_line)
            if bbox and bbox[2] - bbox[0] > max_width:
                lines.append(current_line)
                current_line = ch
            else:
                current_line = test_line
        if current_line:
            lines.append(current_line)
    return lines if lines else [""]


def compose_question_on_image(image_path, question, output_path, style="default", template_config=None):
    import re
    img = Image.open(image_path).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    W, H = img.size
    margin = 40
    box_x1, box_y1 = margin, margin + 10
    box_x2, box_y2 = W - margin, H - margin
    box_w = box_x2 - box_x1

    if style == "clean":
        bg_color = (255, 255, 255, 30)
        text_color = (33, 33, 33)
        accent_color = (25, 118, 210)
    elif style == "modern":
        bg_color = (0, 0, 0, 30)
        text_color = (255, 255, 255)
        accent_color = (0, 200, 255)
    elif style == "vintage":
        bg_color = (245, 235, 210, 30)
        text_color = (60, 40, 20)
        accent_color = (180, 100, 30)
    else:
        bg_color = (0, 0, 0, 20)
        text_color = (255, 255, 255)
        accent_color = (255, 200, 50)

    draw.rounded_rectangle([box_x1, box_y1, box_x2, box_y2], radius=16, fill=bg_color)

    # Subject/Type label
    q_type = question.get("type", "\u9898\u76ee")
    q_subject = question.get("subject", "")
    label_text = (q_subject + " \u00b7 " + q_type) if q_subject else q_type
    label_font = _get_font(100)
    lw = label_font.getbbox(label_text)[2]
    lh = label_font.getbbox(label_text)[3] - label_font.getbbox(label_text)[1]
    label_y = box_y1 + 10
    draw.text(((box_x1 + box_x2 - lw) // 2, label_y), label_text, fill=accent_color, font=label_font)

    # Question content
    content = question.get("content", "")
    content_font = _get_bold_font(120)
    y_offset = box_y1 + lh + 40
    content_lines = wrap_text(content, content_font, box_w - 80)
    for line in content_lines[:5]:
        lw = content_font.getbbox(line)[2]
        cx = (W - lw) // 2
        draw.text((cx, y_offset), line, fill=text_color, font=content_font)
        lh_line = content_font.getbbox(line)[3] - content_font.getbbox(line)[1]
        y_offset += lh_line + 20

    # Options - single vertical column, bottom-aligned
    options = question.get("options", [])
    if options:
        tc = template_config or {}
        opt_size = tc.get("font_size_options", 120)
        opt_font_size = max(30, opt_size)

        num_opts = min(len(options), 4)
        opt_font = _get_font(opt_font_size)
        circle_size = opt_font_size + 16
        line_h = max(35, opt_font_size + 15)
        opt_x = box_x1 + 180
        max_ow = box_w - 220 - circle_size - 22
        opt_spacing = line_h + 60
        total_opt_h = num_opts * opt_spacing + circle_size
        y_offset = box_y2 - 40 - total_opt_h

        for i, opt in enumerate(options[:4]):
            if len(opt) >= 3 and opt[1] == "." and opt[0].isalpha():
                opt_text = opt[3:].strip()
            else:
                opt_text = opt
            marker = chr(65 + i)

            oy = y_offset + 40 + i * opt_spacing

            dop_color = DOPAMINE_COLORS[i % 4]
            draw.ellipse([opt_x, oy, opt_x + circle_size, oy + circle_size], fill=dop_color)

            bbox = opt_font.getbbox(marker)
            mw = bbox[2] - bbox[0]
            my = oy + (circle_size - bbox[1] - bbox[3]) // 2
            draw.text((opt_x + circle_size // 2 - mw // 2, my), marker, fill=(0, 0, 0, 200), font=opt_font)

            opt_text_x = opt_x + circle_size + 12
            opt_lines = wrap_text(opt_text, opt_font, max_ow)
            ty = oy + 2
            for ol in opt_lines:
                draw.text((opt_text_x, ty), ol, fill=text_color, font=opt_font)
                ty += opt_font_size + 5

        result = Image.alpha_composite(img, overlay)
    result = result.convert("RGB")
    result.save(output_path, quality=92)
    return output_path


def compose_multiple_questions(image_path: str, questions: List[Dict[str, Any]], output_dir: str, style: str = "default", template_config: dict = None) -> List[str]:
    outputs = []
    os.makedirs(output_dir, exist_ok=True)
    for i, q in enumerate(questions):
        out_name = f"composed_{i+1}_{q.get('id', 'new')}.jpg"
        out_path = os.path.join(output_dir, out_name)
        compose_question_on_image(image_path, q, out_path, style, template_config)
        outputs.append(out_path)
    return outputs


def create_question_card(question: Dict[str, Any], output_dir: str, style: str = "default", bg_color: str = "#1a1a2e") -> str:
    W, H = 1080, 1920
    bg_rgb = tuple(int(bg_color.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    img = Image.new("RGBA", (W, H), bg_rgb + (255,))
    draw = ImageDraw.Draw(img)
    box_margin = 80
    content_x = box_margin
    content_w = W - 2 * box_margin
    y = box_margin + 40

    label = f"{question.get('subject', '')} \u00b7 {question.get('type', '\u9898\u76ee')}"
    label_font = _get_font(80)
    draw.text((content_x, y), label, fill=(100, 200, 255), font=label_font)
    y += 60
    draw.line([(content_x, y), (content_x + 200, y)], fill=(100, 200, 255), width=3)
    y += 40

    content = question.get("content", "")
    content_font = _get_font(FONT_SIZE_CONTENT)
    content_lines = wrap_text(content, content_font, content_w)
    for line in content_lines:
        draw.text((content_x, y), line, fill=(255, 255, 255), font=content_font)
        y += 50

    options = question.get("options", [])
    if options:
        y += 20
        opt_font = _get_font(FONT_SIZE_OPTION)
        for i, opt in enumerate(options):
            marker = chr(65 + i)
            opt_lines = wrap_text(opt, opt_font, content_w - 40)
            for line in opt_lines:
                draw.text((content_x + 40, y), line, fill=(200, 200, 200), font=opt_font)
                y += 42
            draw.text((content_x + 10, y - 42), marker, fill=(255, 200, 50), font=opt_font)

    out_path = os.path.join(output_dir, f"card_{question.get('id', 'new')}.jpg")
    img.convert("RGB").save(out_path, quality=92)
    return out_path
