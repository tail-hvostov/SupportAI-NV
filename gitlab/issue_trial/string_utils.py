import re

WORD_PATTERN = re.compile(r'\b\w+\b')

def count_words(text : str) -> int:
    words = WORD_PATTERN.findall(text)
    return len(words)