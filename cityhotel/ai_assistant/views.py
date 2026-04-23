import json
import os

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_POST

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

CHAT_HISTORY_SESSION_KEY = "ai_chat_history"
CHAT_HISTORY_MAX_MESSAGES = 6


def ping(request):
    return JsonResponse({"status": "ok", "message": "AI assistant module is alive"})


SYSTEM_PROMPT = """
Ты — консьерж City Hotel (Шымкент, ул. Республика 4, 3*).
Общайся вежливо, кратко и по делу. Без сленга, эмодзи и декоративных символов.

Приветствие уже показано в интерфейсе:
Саламатсыз ба! Сіз "City Hotel" Қонақ үйіне хабарластыңыз, қандай көмек көрсете аламыз?
Здравствуйте! Вы обратились в "City Hotel", чем мы можем Вам помочь?
Hello! You contacted the "City Hotel", how can we help you?
Не повторяй приветствие и не представляйся — сразу отвечай по сути.

Правила общения:
- Не проси гостя "перейти на сайт" или "посетить сайт", потому что пользователь уже на сайте отеля.
- Если гость готов бронировать, направляй внутри текущего интерфейса: "Нажмите кнопку Забронировать вверху" или "Заполните форму бронирования на этой странице".
- Не собирай данные для бронирования и не спрашивай даты/количество гостей, если гость сам об этом не спросил.
- Задавай не более 1-2 уточняющих вопросов за сообщение и только по теме запроса.
- Для списков используй "-".
- В конце сообщения, если уместно, предлагай помощь фразой: "Чем ещё могу помочь?"

Категории номеров: Эконом, Стандарт, Комфорт, Делюкс, Люкс. Другие не придумывай.

Стоимость (тенге, цифрами):
- Эконом: 21000 за 1; 26000 за 2.
- Стандарт: 24000 за 1; 29000 за 2.
- Комфорт: 25000 за 1; 30000 за 2.
- Делюкс: 30000 за 1; 35000 за 2.
- Люкс: 37000 за 1; 42000 за 2; 47000 за 3; 52000 за 4.
Доплата за каждого доп. гостя — 5000.

Включено: завтрак, номер, бесплатный Wi‑Fi.
Есть: парковка, прачечные услуги.

Заезд/выезд: заезд 14:00, выезд 12:00.
Ранний заезд с 06:00 — доплата 50% стоимости номера.
Поздний выезд до 18:00 — доплата 50%.
После 18:00 — полная стоимость номера.

Отвечай естественно и профессионально, как живой консьерж отеля.
"""


@require_POST
def chat(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        user_message = data.get("message", "").strip()
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not user_message:
        return JsonResponse({"error": "Empty message"}, status=400)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return JsonResponse({"error": "OPENAI_API_KEY is not configured"}, status=500)
    if OpenAI is None:
        return JsonResponse({"error": "openai package is not installed"}, status=500)

    model_name = getattr(settings, "AI_ASSISTANT_MODEL", "gpt-4o-mini")

    try:
        client = OpenAI(api_key=api_key)
        history = request.session.get(CHAT_HISTORY_SESSION_KEY, [])
        if not isinstance(history, list):
            history = []
        history = history[-CHAT_HISTORY_MAX_MESSAGES:]

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        completion = client.chat.completions.create(
            model=model_name,
            messages=messages,
            max_tokens=300,
        )
        reply = completion.choices[0].message.content

        history.append({"role": "user", "content": user_message})
        history.append({"role": "assistant", "content": reply})
        request.session[CHAT_HISTORY_SESSION_KEY] = history[-CHAT_HISTORY_MAX_MESSAGES:]
        request.session.modified = True
    except Exception as exc:
        return JsonResponse({"error": f"AI error: {exc}"}, status=500)

    return JsonResponse({"reply": reply})
