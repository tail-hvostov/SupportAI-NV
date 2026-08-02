import re
import warnings
from bs4 import BeautifulSoup, MarkupResemblesLocatorWarning
from email_reply_parser import EmailReplyParser

#Система Анти-Владислав
WORD_REGEXPR = r"\w+"
SPACE_REGEXPR = r"\s*,?\s+"
VERB_REGEXPR = r"(пишет|писал|писал\(а\))"
LETTER_REGEXPR = r"[^\W\d_]"
PROVERB_REGEXPR = r"в"
ADDRESS_REGEXPR = r"<.+@.+>"
UNTIL_END_REGEXPR = r"(.|\s)*$"
MILD_ADDRESS_REGEXPR = rf"[\w-]{"{3,}"}@\w{"{2,}"}\.{LETTER_REGEXPR}{"{2,3}"}"
TIME_REGEXPR = rf"\d{"{1,2}"}:\d{"{2}"}(:\d{"{2}"})?({SPACE_REGEXPR}(AM|PM))?({SPACE_REGEXPR}\+\d{"{4}"})?"
MONTH_REGEXPR = rf"{LETTER_REGEXPR}{"{2,8}"}\.?"
YEAR_REGEXPR = rf"\d{"{4}"}({SPACE_REGEXPR}г\.)?"
DATE_REGEXPR = rf"\d{"{1,2}"}((\.\d{"{1,2}"}\.)|({SPACE_REGEXPR}{MONTH_REGEXPR}{SPACE_REGEXPR})){YEAR_REGEXPR}"
DAY_OF_WEEK_REGEXPR = rf"{LETTER_REGEXPR}{"{2,3}"}"
FULL_NAME_REGEXPR = rf"{WORD_REGEXPR}{SPACE_REGEXPR}{WORD_REGEXPR}"
END_EMAIL_REGEXPR = rf"\s*{FULL_NAME_REGEXPR}{SPACE_REGEXPR}{VERB_REGEXPR}{SPACE_REGEXPR}{DATE_REGEXPR}{SPACE_REGEXPR}{TIME_REGEXPR}{UNTIL_END_REGEXPR}"
END_EMAIL2_REGEXPR = rf"\s*(\({SPACE_REGEXPR})?{DATE_REGEXPR}{SPACE_REGEXPR}{TIME_REGEXPR}{SPACE_REGEXPR}{FULL_NAME_REGEXPR}({SPACE_REGEXPR}{VERB_REGEXPR})?{UNTIL_END_REGEXPR}"
END_EMAIL3_REGEXPR = rf"\s*{DAY_OF_WEEK_REGEXPR}{SPACE_REGEXPR}{DATE_REGEXPR}({SPACE_REGEXPR}{PROVERB_REGEXPR})?{SPACE_REGEXPR}{TIME_REGEXPR}{SPACE_REGEXPR}{FULL_NAME_REGEXPR}{SPACE_REGEXPR}{ADDRESS_REGEXPR}{UNTIL_END_REGEXPR}"
END_EMAIL4_REGEXPR = rf"^\s*{FULL_NAME_REGEXPR}{SPACE_REGEXPR}{VERB_REGEXPR}{SPACE_REGEXPR}{DATE_REGEXPR}{SPACE_REGEXPR}{TIME_REGEXPR}\s*:\s*"
END_EMAIL5_REGEXPR = rf"\s*{MILD_ADDRESS_REGEXPR}{SPACE_REGEXPR}{DATE_REGEXPR}{SPACE_REGEXPR}{TIME_REGEXPR}{UNTIL_END_REGEXPR}"

EMAIL_PATTERNS = [
    re.compile(END_EMAIL_REGEXPR),
    re.compile(END_EMAIL2_REGEXPR),
    re.compile(END_EMAIL3_REGEXPR),
    re.compile(END_EMAIL4_REGEXPR),
    re.compile(END_EMAIL5_REGEXPR)
]

def purify_from_email(text : str) -> str:
    warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)
    soup = BeautifulSoup(text, 'html.parser')
    for tag in soup(['details', 'blockquote', 'style', 'script', 'head']):
        tag.decompose()
    text = soup.get_text(separator=' ')

    if "20.02.2025 10:45, Yauheni Kolosowski" in text:
        pass

    if r'@' in text:
        parser = EmailReplyParser()
        text = parser.parse_reply(text)

    text = re.sub(r'<\s*\n\s*', '<', text)
    text = re.sub(r'(?<!\w)@[a-zA-Z0-9_.-]+', '', text)
    text = re.sub(r'\(\s*\)', '', text)
    
    for pattern in EMAIL_PATTERNS:
        text = pattern.sub('', text)

    return text