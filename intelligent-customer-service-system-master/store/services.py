import os
import re
import threading
from typing import Any

import requests
from django.db import connection

from database import DatabaseManager
from .models import AppConfig


API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODEL_OPTIONS = ["glm-4-flash", "glm-4-plus", "glm-4-air", "glm-4-airx", "glm-4"]
QUICK_QUESTIONS = ["营业时间", "退换货规则", "有大码吗", "多久发货", "门店地址"]
DEFAULT_APPLY_URL = "https://open.bigmodel.cn/usercenter/proj-mgmt/apikeys"
DEFAULT_QUICKSTART_URL = "https://docs.bigmodel.cn/cn/guide/start/quick-start"
DEFAULT_TOKEN_URL = "https://bigmodel.cn/special_area"

_TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]+")
_FILLER_PATTERNS = [
    re.compile(r"你知道|请问|想问一下|想咨询一下|咨询一下|麻烦问一下|帮我查一下|帮我看看|能告诉我吗|可以告诉我吗"),
    re.compile(r"是什么呀|是什么呢|是什么|是多少|多少|什么|吗|呀|呢|的"),
    re.compile(r"[，。！？、,.!?\s]+"),
]
_INTENT_HINT_WEIGHTS = {
    "售后": 0.18,
    "退换货": 0.18,
    "退款": 0.16,
    "换货": 0.16,
    "客服": 0.16,
    "电话": 0.14,
    "热线": 0.14,
    "地址": 0.14,
    "门店": 0.10,
    "营业时间": 0.16,
    "发货": 0.14,
    "物流": 0.12,
    "尺码": 0.14,
    "大码": 0.14,
}

_init_lock = threading.Lock()
_db_ready = False


def ensure_database_ready() -> None:
    global _db_ready
    if _db_ready:
        return
    with _init_lock:
        if _db_ready:
            return
        DatabaseManager().init_database()
        _db_ready = True


def get_config(key: str, default: str = "") -> str:
    row = AppConfig.objects.filter(config_key=key).values_list("config_value", flat=True).first()
    return default if row is None else str(row)


def set_config(key: str, value: str) -> None:
    AppConfig.objects.update_or_create(config_key=key, defaults={"config_value": value})


def _normalize_question(text: str) -> str:
    normalized = (text or "").strip().lower()
    if not normalized:
        return ""
    for pattern in _FILLER_PATTERNS:
        normalized = pattern.sub("", normalized)
    return normalized or (text or "").strip().lower()


def _tokenize_text(text: str) -> set[str]:
    chunks = _TOKEN_PATTERN.findall((text or "").lower())
    tokens: set[str] = set()
    for chunk in chunks:
        if not chunk:
            continue
        tokens.add(chunk)
        if any("\u4e00" <= ch <= "\u9fff" for ch in chunk):
            if len(chunk) > 1:
                for i in range(len(chunk) - 1):
                    tokens.add(chunk[i : i + 2])
        elif len(chunk) > 2:
            tokens.add(chunk[:4])
    return tokens


def _title_overlap_bonus(question_tokens: set[str], title: str) -> float:
    title_tokens = _tokenize_text(title)
    if not title_tokens:
        return 0.0
    overlap_ratio = len(question_tokens & title_tokens) / len(title_tokens)
    if overlap_ratio >= 0.66:
        return 0.22
    if overlap_ratio >= 0.4:
        return 0.12
    return 0.0


def _keyword_bonus(question: str, title: str, content: str) -> float:
    doc_text = f"{title} {content}".lower()
    bonus = 0.0
    for keyword, weight in _INTENT_HINT_WEIGHTS.items():
        if keyword in question and keyword in doc_text:
            bonus += weight

    if "售后" in question:
        if "售后" in doc_text:
            bonus += 0.40
        elif "客服" in doc_text:
            bonus -= 0.08

    return min(bonus, 0.72)


def _score_candidate(question: str, title: str, content: str) -> float:
    q = _normalize_question(question)
    if not q:
        return 0.0

    title_l = (title or "").lower()
    content_l = (content or "").lower()
    q_tokens = _tokenize_text(q)
    doc_tokens = _tokenize_text(f"{title} {content}")
    if not q_tokens or not doc_tokens:
        return 0.0

    overlap = len(q_tokens & doc_tokens)
    coverage = overlap / len(q_tokens)
    precision = overlap / len(doc_tokens)

    bonus = 0.0
    if q in title_l or q in content_l:
        bonus += 0.55
    if title_l in q and len((title or "").strip()) >= 2:
        bonus += 0.25
    bonus += _title_overlap_bonus(q_tokens, title)
    bonus += _keyword_bonus(q, title, content)

    return coverage * 0.76 + precision * 0.12 + bonus


def retrieve_local_context(question: str, limit: int = 6) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    with connection.cursor() as cursor:
        cursor.execute("SELECT id, question, answer, category FROM knowledge_base")
        for row in cursor.fetchall():
            score = _score_candidate(question, row[1], f"{row[2]} {row[3]}") + 0.08
            if score <= 0:
                continue
            candidates.append({"source_type": "knowledge", "id": row[0], "title": row[1], "answer": row[2], "extra": row[3], "score": score})

        cursor.execute("SELECT id, name, description, size_range, price_range FROM product_categories")
        for row in cursor.fetchall():
            content = f"{row[2]} 尺码范围:{row[3]} 价格区间:{row[4]}"
            score = _score_candidate(question, row[1], content)
            if score <= 0:
                continue
            candidates.append({"source_type": "product", "id": row[0], "title": row[1], "answer": row[2], "extra": f"尺码范围:{row[3]}；价格区间:{row[4]}", "score": score})

        cursor.execute("SELECT id, name, role, specialty FROM staff_members")
        for row in cursor.fetchall():
            content = f"内容:{row[2]} 说明:{row[3]}"
            score = _score_candidate(question, row[1], content)
            if score <= 0:
                continue
            candidates.append({"source_type": "store", "id": row[0], "title": row[1], "answer": f"内容:{row[2]}；说明:{row[3]}", "extra": "店铺信息", "score": score})

    filtered = [item for item in candidates if item["score"] >= 0.12]
    filtered.sort(key=lambda item: item["score"], reverse=True)
    return filtered[: max(limit, 1)]


def render_context_for_ai(candidates: list[dict[str, Any]]) -> str:
    if not candidates:
        return ""
    source_label = {"knowledge": "知识库", "product": "商品管理", "store": "店铺信息"}
    lines: list[str] = []
    for idx, item in enumerate(candidates, start=1):
        label = source_label.get(item["source_type"], item["source_type"])
        lines.append(f"{idx}. [{label}#{item['id']}] 标题:{item['title']}；内容:{item['answer']}；补充:{item['extra']}")
    return "\n".join(lines)


def _extract_store_detail(answer: str) -> tuple[str, str]:
    value_match = re.search(r"内容:([^；]+)", answer or "")
    desc_match = re.search(r"说明:(.+)$", answer or "")
    value = value_match.group(1).strip() if value_match else (answer or "").strip()
    desc = desc_match.group(1).strip() if desc_match else ""
    return value, desc


def _build_warm_follow_up(question: str, item: dict[str, Any]) -> str:
    q = (question or "").lower()
    title = str(item.get("title", ""))
    if "电话" in q or "热线" in q or "电话" in title:
        return "如果您愿意，我也可以继续帮您看看退换货规则、发货时效或门店其他联系方式。"
    if "尺码" in q or "大码" in q:
        return "如果您告诉我您的身高、体重或平时穿着习惯，我也可以继续帮您细一点推荐尺码。"
    if "价格" in q or "预算" in q:
        return "如果您有预算范围，我还可以继续帮您挑几款更合适的。"
    if "地址" in q or "门店" in q or "到店" in q:
        return "如果您准备到店，我也可以继续帮您看看营业时间和到店相关信息。"
    return "如果您还有别的问题，也可以继续问我，我会尽量结合店里的资料帮您说明白。"


def build_local_fallback_answer(candidates: list[dict[str, Any]]) -> str | None:
    if not candidates:
        return None

    top = candidates[0]
    if top["source_type"] == "knowledge" and top["score"] >= 0.2:
        return f"{top['answer']} {_build_warm_follow_up('', top)}"

    if top["source_type"] == "store":
        value, desc = _extract_store_detail(str(top["answer"]))
        return f"您好，{top['title']}是 {value}。{desc} {_build_warm_follow_up('', top)}".strip()

    if top["source_type"] == "product":
        return f"您好，{top['title']}这款商品的信息是这样的：{top['answer']}，{top['extra']}。{_build_warm_follow_up('', top)}"

    best_knowledge = next(
        (item for item in candidates if item["source_type"] == "knowledge" and item["score"] >= 0.2),
        None,
    )
    if best_knowledge:
        return f"{best_knowledge['answer']} {_build_warm_follow_up('', best_knowledge)}"

    snippets: list[str] = []
    for item in candidates[:2]:
        if item["source_type"] == "product":
            snippets.append(f"{item['title']}：{item['answer']}（{item['extra']}）")
        elif item["source_type"] == "store":
            snippets.append(f"{item['title']}：{item['answer']}")

    return ("根据本地资料，先给您整理两条最相关的信息：\n" + "\n".join(f"- {line}" for line in snippets) + "\n如果您愿意，我也可以继续帮您往下细看。") if snippets else None


def ask_ai(question: str, local_context: str = "") -> str | None:
    api_key = get_config("store_ai_api_key", "").strip() or os.getenv("STORE_AI_API_KEY", "").strip()
    if not api_key:
        return None

    model_name = get_config("model_name", "glm-4-flash").strip() or "glm-4-flash"
    if local_context:
        user_prompt = (
            f"用户问题：{question}\n\n"
            f"可参考门店资料：\n{local_context}\n\n"
            "请严格优先依据门店资料回答。"
            "如果资料中已经出现电话、地址、营业时间、售后规则等直接答案，就直接引用对应信息；"
            "如果资料中有多个相近条目，优先选择与问题关键词最贴近的条目；"
            "正常情况下请用 2 到 4 句自然中文作答，不要只回一个很短的短句。"
            "第一句先直接给结论，第二句补充相关说明或服务范围，第三句可以给一句体贴的延伸帮助。"
            "语气要像真人客服，温和、自然、有一点关怀感，但不要夸张，不要编造资料里没有的内容。"
            "只有在资料不足时，才明确说明缺少哪部分资料并补充通用建议。"
        )
    else:
        user_prompt = question

    payload: dict[str, Any] = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": "你是小型服装店客服，回答要准确、自然、温和，像真人客服而不是机器。必须优先使用提供的门店资料，不要编造门店事实。若资料里已经给出电话、地址、营业时间、退换货规则等直接答案，要先直接回答，再补一句有帮助的说明。除非用户明确要求极简回答，否则尽量使用 2 到 4 句完整中文，让回复更有服务感。",
            },
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.55,
        "max_tokens": 520,
    }
    try:
        resp = requests.post(API_URL, headers={"Authorization": api_key, "Content-Type": "application/json"}, json=payload, timeout=12)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception:
        return None


def split_answer_and_source(answer_text: str) -> tuple[str, str]:
    marker = "\n\n来源："
    if marker not in answer_text:
        return answer_text, ""
    answer, source = answer_text.split(marker, 1)
    return answer, source.strip()