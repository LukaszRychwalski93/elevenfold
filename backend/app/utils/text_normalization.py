"""Normalizacja tekstu – porównywanie i wyszukiwanie imion bez znaków diakrytycznych.

Dokładnie ta sama reguła co w czyszczeniu danych (cleaning_data/text_helpers.py),
dzięki czemu wyszukiwanie „odegaard” znajdzie „Martin Ødegaard”.
"""
import re
import unicodedata

# Litery, których Unicode NIE rozbija na „literę + znak diakrytyczny”, więc zamieniamy je ręcznie
SPECIAL_LETTERS = {
    "ø": "o", "ł": "l", "ß": "ss", "æ": "ae", "œ": "oe",
    "đ": "d", "ð": "d", "þ": "th", "ı": "i",
}


def normalize_text(text):
    """Sprowadza tekst do prostej postaci, żeby różne zapisy dało się porównać.

    Przykłady: "Leart Paçarada" -> "leart pacarada", "Obite N'Dicka" -> "obite ndicka",
    "Dong-jun Lee" -> "dong jun lee". Brak wartości (None lub NaN) -> None.
    """
    if text is None or text != text:   # text != text jest prawdą tylko dla NaN
        return None
    text = str(text).lower()
    # NFKD rozbija np. "ç" na "c" + osobny znak diakrytyczny, który potem usuwamy
    text = unicodedata.normalize("NFKD", text)
    text = "".join(character for character in text if not unicodedata.combining(character))
    for special_letter, replacement in SPECIAL_LETTERS.items():
        text = text.replace(special_letter, replacement)
    text = re.sub(r"['’`]", "", text)    # apostrofy usuwamy bez spacji
    text = re.sub(r"[^a-z]", " ", text)   # wszystko poza literami -> spacja
    return " ".join(text.split())         # pojedyncze spacje, bez spacji na brzegach
