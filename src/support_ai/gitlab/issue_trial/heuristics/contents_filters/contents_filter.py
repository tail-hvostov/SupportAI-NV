import re
from .email_filter import purify_from_email

def purify_message_contents(text: str) -> str:
    """
    Эта функция будет пытаться удалять некоторые вставки в текст,
    не несущие смысла в тексте (например, изображения и документы).
    """
    if not isinstance(text, str):
        return text

    text = purify_from_email(text)

    text = re.sub(r'\[(.*?)\]\(tel:[^)]*\)', r'\1', text, flags=re.IGNORECASE)
    text = re.sub(r'\[image:\s*[^]]+\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'!\[.*?\]\([^)]*\)', '', text)
    text = re.sub(r'\[.*?\]\(/uploads/[^)]*\)', '', text)
    # Обрезает base64-строку до первого пробельного символа или кавычки
    text = re.sub(r'data:image/[^\s,;]+;base64,[^\s"\']+','', text)
    
    text = text.replace('\\', '')
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()