from urllib.parse import quote

from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse

from database import DatabaseManager

from .models import ConsultationRecord, KnowledgeBase, ProductCategory, StaffMember
from .services import (
    DEFAULT_APPLY_URL,
    DEFAULT_QUICKSTART_URL,
    DEFAULT_TOKEN_URL,
    MODEL_OPTIONS,
    QUICK_QUESTIONS,
    ask_ai,
    build_local_fallback_answer,
    ensure_database_ready,
    get_config,
    render_context_for_ai,
    retrieve_local_context,
    set_config,
    split_answer_and_source,
)


def _redirect_with_msg(url_name: str, msg: str) -> HttpResponse:
    return redirect(f"{reverse(url_name)}?msg={quote(msg)}")


def chat_page(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()

    if request.method == "POST":
        question = (request.POST.get("question") or "").strip()
        if question:
            candidates = retrieve_local_context(question, limit=6)
            local_context = render_context_for_ai(candidates)

            ai_answer = ask_ai(question, local_context)
            if ai_answer:
                source = "AI 服务（已参考内容库）" if candidates else "AI 服务"
                full_answer = f"{ai_answer}\n\n来源：{source}"
            else:
                local_fallback = build_local_fallback_answer(candidates)
                if local_fallback:
                    full_answer = f"{local_fallback}\n\n来源：本地数据（知识库/商品管理/店铺信息）"
                else:
                    full_answer = "未检索到足够本地信息，请换个问题提问 \n\n来源：系统默认回复"

            DatabaseManager().add_record("web_user", question, full_answer)
            return redirect("chat")

    records = list(ConsultationRecord.objects.filter(user_id="web_user").order_by("-id").values("question", "answer")[:60])
    records.reverse()

    messages = []
    if not records:
        messages.append({
            "question": "",
            "answer": "你好，欢迎来到小型服装店智能客服。\n你可以咨询：营业时间、退换货、尺码建议、发货时效、门店活动。",
            "source": "",
        })
    else:
        for row in records:
            answer, source = split_answer_and_source(row["answer"])
            messages.append({"question": row["question"], "answer": answer, "source": source})

    return render(request, "store/chat.html", {
        "active": "chat",
        "messages": messages,
        "quick_questions": QUICK_QUESTIONS,
        "msg": request.GET.get("msg", ""),
    })


def knowledge_page(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    keyword = (request.GET.get("kw") or "").strip()
    rows = KnowledgeBase.objects.all().order_by("-id")
    if keyword:
        rows = rows.filter(Q(question__icontains=keyword) | Q(answer__icontains=keyword) | Q(category__icontains=keyword))
    return render(request, "store/knowledge.html", {"active": "knowledge", "rows": rows, "kw": keyword, "msg": request.GET.get("msg", "")})


def knowledge_save(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    if request.method != "POST":
        return redirect("knowledge")

    row_id = (request.POST.get("id") or "").strip()
    question = (request.POST.get("question") or "").strip()
    answer = (request.POST.get("answer") or "").strip()
    category = (request.POST.get("category") or "").strip()

    if not question or not answer or not category:
        return _redirect_with_msg("knowledge", "问题、答案、分类不能为空")

    if row_id.isdigit():
        KnowledgeBase.objects.filter(id=int(row_id)).update(question=question, answer=answer, category=category)
        return _redirect_with_msg("knowledge", "知识已更新")

    KnowledgeBase.objects.create(question=question, answer=answer, category=category)
    return _redirect_with_msg("knowledge", "知识已新增")


def knowledge_delete(request: HttpRequest, pk: int) -> HttpResponse:
    ensure_database_ready()
    if request.method == "POST":
        KnowledgeBase.objects.filter(id=pk).delete()
    return _redirect_with_msg("knowledge", "知识已删除")


def product_page(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    keyword = (request.GET.get("kw") or "").strip()
    rows = ProductCategory.objects.all().order_by("-id")
    if keyword:
        rows = rows.filter(Q(name__icontains=keyword) | Q(description__icontains=keyword) | Q(size_range__icontains=keyword) | Q(price_range__icontains=keyword))
    return render(request, "store/products.html", {"active": "products", "rows": rows, "kw": keyword, "msg": request.GET.get("msg", "")})


def product_save(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    if request.method != "POST":
        return redirect("products")

    row_id = (request.POST.get("id") or "").strip()
    name = (request.POST.get("name") or "").strip()
    description = (request.POST.get("description") or "").strip()
    size_range = (request.POST.get("size_range") or "").strip()
    price_range = (request.POST.get("price_range") or "").strip()

    if not name or not description or not size_range or not price_range:
        return _redirect_with_msg("products", "商品名称、说明、尺码范围、价格区间不能为空")

    if row_id.isdigit():
        ProductCategory.objects.filter(id=int(row_id)).update(name=name, description=description, size_range=size_range, price_range=price_range)
        return _redirect_with_msg("products", "商品信息已更新")

    ProductCategory.objects.create(name=name, description=description, size_range=size_range, price_range=price_range)
    return _redirect_with_msg("products", "商品信息已新增")


def product_delete(request: HttpRequest, pk: int) -> HttpResponse:
    ensure_database_ready()
    if request.method == "POST":
        ProductCategory.objects.filter(id=pk).delete()
    return _redirect_with_msg("products", "商品信息已删除")


def staff_page(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    keyword = (request.GET.get("kw") or "").strip()
    rows = StaffMember.objects.all().order_by("-id")
    if keyword:
        rows = rows.filter(Q(name__icontains=keyword) | Q(role__icontains=keyword) | Q(specialty__icontains=keyword))
    return render(request, "store/staff.html", {"active": "staff", "rows": rows, "kw": keyword, "msg": request.GET.get("msg", "")})


def staff_save(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    if request.method != "POST":
        return redirect("staff")

    row_id = (request.POST.get("id") or "").strip()
    name = (request.POST.get("name") or "").strip()
    role = (request.POST.get("role") or "").strip()
    specialty = (request.POST.get("specialty") or "").strip()

    if not name or not role or not specialty:
        return _redirect_with_msg("staff", "名称、内容、说明不能为空")

    if row_id.isdigit():
        StaffMember.objects.filter(id=int(row_id)).update(name=name, role=role, specialty=specialty, schedule="-", contact="-")
        return _redirect_with_msg("staff", "店铺信息已更新")

    StaffMember.objects.create(name=name, role=role, specialty=specialty, schedule="-", contact="-")
    return _redirect_with_msg("staff", "店铺信息已新增")


def staff_delete(request: HttpRequest, pk: int) -> HttpResponse:
    ensure_database_ready()
    if request.method == "POST":
        StaffMember.objects.filter(id=pk).delete()
    return _redirect_with_msg("staff", "店铺信息已删除")


def records_page(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    keyword = (request.GET.get("kw") or "").strip()
    rows = ConsultationRecord.objects.all().order_by("-id")
    if keyword:
        rows = rows.filter(Q(user_id__icontains=keyword) | Q(question__icontains=keyword) | Q(answer__icontains=keyword))

    for row in rows:
        row.answer_preview, row.source = split_answer_and_source(row.answer)

    return render(request, "store/records.html", {"active": "records", "rows": rows, "kw": keyword, "msg": request.GET.get("msg", "")})


def chat_clear(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    if request.method == "POST":
        ConsultationRecord.objects.filter(user_id="web_user").delete()
        return _redirect_with_msg("chat", "聊天窗口已清空")
    return redirect("chat")


def records_delete(request: HttpRequest, pk: int) -> HttpResponse:
    ensure_database_ready()
    if request.method == "POST":
        ConsultationRecord.objects.filter(id=pk).delete()
        return _redirect_with_msg("records", "咨询记录已删除")
    return redirect("records")


def records_clear(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    if request.method == "POST":
        ConsultationRecord.objects.all().delete()
        return _redirect_with_msg("records", "咨询记录已清空")
    return redirect("records")

def settings_page(request: HttpRequest) -> HttpResponse:
    ensure_database_ready()
    if request.method == "POST":
        api_key = (request.POST.get("api_key") or "").strip()
        model_name = (request.POST.get("model_name") or "glm-4-flash").strip() or "glm-4-flash"
        if model_name not in MODEL_OPTIONS:
            model_name = "glm-4-flash"
        set_config("store_ai_api_key", api_key)
        set_config("model_name", model_name)
        return _redirect_with_msg("settings", "设置已保存")

    return render(request, "store/settings.html", {
        "active": "settings",
        "api_key": get_config("store_ai_api_key", ""),
        "model_name": get_config("model_name", "glm-4-flash") or "glm-4-flash",
        "model_options": MODEL_OPTIONS,
        "endpoint": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        "apply_url": get_config("api_apply_url", DEFAULT_APPLY_URL) or DEFAULT_APPLY_URL,
        "quickstart_url": get_config("api_docs_quickstart_url", DEFAULT_QUICKSTART_URL) or DEFAULT_QUICKSTART_URL,
        "token_url": get_config("token_purchase_url", DEFAULT_TOKEN_URL) or DEFAULT_TOKEN_URL,
        "msg": request.GET.get("msg", ""),
    })



