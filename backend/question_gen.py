from openai import OpenAI
import os, json, re

def get_prompt_options():
    """Return available prompt options."""
    age_education = [
        {"age": 6, "label": "6岁· 一年级"},
        {"age": 7, "label": "7岁· 二年级"},
        {"age": 8, "label": "8岁· 三年级"},
        {"age": 9, "label": "9岁· 四年级"},
        {"age": 10, "label": "10岁· 五年级"},
        {"age": 11, "label": "11岁· 六年级"},
        {"age": 12, "label": "12岁· 初一"},
        {"age": 13, "label": "13岁· 初二"},
        {"age": 14, "label": "14岁· 初三"},
        {"age": 15, "label": "15岁· 高一"},
        {"age": 16, "label": "16岁· 高二"},
        {"age": 17, "label": "17岁· 高三"},
        {"age": 18, "label": "18岁· 大一"},
        {"age": 19, "label": "19岁· 大二"},
        {"age": 20, "label": "20岁· 大三"},
        {"age": 21, "label": "21岁· 大四"},
    ]
    question_types = ["单选题","多选题","判断题","简答题"]
    difficulties = ["简单","中等","困难"]
    return {"age_education": age_education, "question_types": question_types, "difficulties": difficulties}

def get_client():
    api_key = os.environ.get("OPENAI_API_KEY") or "sk-ae717b39768c43d38ada55ee556a3f29"
    base_url = os.environ.get("OPENAI_BASE_URL") or "https://api.deepseek.com/v1"
    return OpenAI(api_key=api_key, base_url=base_url)

def generate_questions(subject="", difficulty="", question_type="", count=5, tags=None, additional_instructions="", education_level="", answer=""):
    """Generate questions using AI."""
    try:
        client = get_client()
        prompt = f"You are a professional question generator. Generate {count} {question_type} questions about {subject} at {difficulty} difficulty level."
        if education_level:
            prompt += f" Target audience: {education_level}."
        if additional_instructions:
            prompt += f" Additional requirements: {additional_instructions}."
        if answer:
            prompt += f" Correct answer should be: {answer}."
        prompt += " Return ONLY valid JSON. Format: {content: text,question: text, options: [A. Xxx, B. Xxx, C. Xxx, D. Xxx], answer: A/B/C/D, explanation: text}"

        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "system", "content": "You are a professional Chinese educator creating exam questions."}, {"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=4096,
        )
        content = response.choices[0].message.content
        # Parse JSON response
        import json as _json
        try:
            questions = _json.loads(content)
        except:
            questions = []
            for p in ["[", "{"]:
                ed = "]" if p == "[" else "}"
                si = content.find(p)
                ei = content.rfind(ed)
                if si >= 0 and ei > si:
                    try:
                        questions = _json.loads(content[si:ei+1])
                        break
                    except:
                        continue
        if isinstance(questions, dict):
            questions = [questions]
        for q in (questions or []):
            if "question" in q:
                q["content"] = q.pop("question")
        return questions
        return [{"content": "Unable to parse generated question", "type": question_type, "subject": subject, "difficulty": difficulty}]
    except Exception as e:
        raise Exception(f"AI生成题目失败: {str(e)}")