from support_ai.dao.quan.structs import Quan
from support_ai.structs.dialog_quan import DialogQuan

def get_context(similar_quans : list[Quan], history: list[DialogQuan]) -> str:
    """
    Функция создания контекста, на основе которого будет проходить генерация ответа для пользователя.
    Контекст содеражит в себе историю сообщений, а также похожие вопросы с ответами.
    Возвращает контекст, который пойдет на вход модели.
    prompt - текстовое описание контекста (промпта).
    """
    prompt = "Контекст:\n"
    if history:
        prompt += "История сообщений:\n"
        for quan in history:
            prompt += quan.question + "\n" + quan.answer + "\n"
            
    prompt += f"""Похожие вопросы и ответы на них:
    """
    similar_questions_part = ""

    for quan in similar_quans:
        similar_questions_part += (
            f"\nпохожий вопрос из базы данных:\n{quan.question}\nОтвет на вопрос из базы данных:\n{quan.answer}\n"
        )
    if similar_questions_part:
        prompt += f"{similar_questions_part}\n"
    return prompt

def get_context_to_update(answer_true : str, squestion : str, sanswer : str) -> str:
    """
    Функция создания контекста для перегенерации ответа на существующие вопросы (в случае, когда это необходимо).
    Пример: у нас есть 100 схожих опросов по оплате ведомости, ответы связаны с оплатой через ЕРИП.
    Мы поменяли оплату и теперь платим через ОПЛАТИ, старые ответы на вопросы надо поменять.
    
    Вовращает контекст, который пойдет на вход модели.
    prompt - текстовое описание контекста (промпта).
    """
    prompt = "Контекст:\n"

    prompt += "Твоя задача изменить/перефразировать ответ(поле Старый ответ) на следующий вопрос(поле Вопрос), основываясь на следующий ответ(поле Правильный ответ)\n"

    prompt += f"""Вопрос: {squestion}\n
                Старый ответ: {sanswer}\n
                Правильный ответ: {answer_true}"""
    
    return prompt