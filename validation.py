import re
import unicodedata

from models.constants import GOALS
from models.errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
NAME_MIN, NAME_MAX = 2, 80
PASSWORD_MIN, PASSWORD_MAX = 8, 128
EMAIL_MAX = 254
SUBJECT_MAX = 60


def clean_text(value):
    text = unicodedata.normalize("NFC", str(value or ""))
    text = "".join(ch for ch in text if ch.isprintable())
    return " ".join(text.split())


def normalize_email(value):
    return str(value or "").strip().lower()


def validate_name(value):
    name = clean_text(value)
    if len(name) < NAME_MIN:
        raise ValidationError("Informe seu nome (mínimo de 2 letras).")
    if len(name) > NAME_MAX:
        raise ValidationError(f"O nome pode ter no máximo {NAME_MAX} caracteres.")
    return name


def validate_email(value):
    email = normalize_email(value)
    if not email:
        raise ValidationError("Informe seu e-mail.")
    if len(email) > EMAIL_MAX or not EMAIL_RE.match(email):
        raise ValidationError("Informe um e-mail válido (exemplo: nome@dominio.com).")
    return email


def validate_password(value):
    password = str(value or "")
    if not password:
        raise ValidationError("Informe uma senha.")
    if len(password) < PASSWORD_MIN:
        raise ValidationError(f"A senha precisa ter pelo menos {PASSWORD_MIN} caracteres.")
    if len(password) > PASSWORD_MAX:
        raise ValidationError(f"A senha pode ter no máximo {PASSWORD_MAX} caracteres.")
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ValidationError("A senha precisa combinar letras e números.")
    return password


def validate_goal(value):
    goal = clean_text(value)
    if goal not in GOALS:
        raise ValidationError("Escolha um objetivo válido na lista.")
    return goal


def validate_subject(value):
    subject = clean_text(value)
    if not subject:
        raise ValidationError("Informe o nome da matéria.")
    if len(subject) > SUBJECT_MAX:
        raise ValidationError(f"O nome da matéria pode ter no máximo {SUBJECT_MAX} caracteres.")
    return subject


def normalize_time(value):
    match = TIME_RE.match(str(value or "").strip())
    if not match:
        raise ValidationError("Horário inválido. Use o formato HH:MM (exemplo: 19:30).")
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        raise ValidationError("Horário inválido. Use horas de 00 a 23 e minutos de 00 a 59.")
    return f"{hour:02d}:{minute:02d}"


def time_to_minutes(value):
    hour, minute = normalize_time(value).split(":")
    return int(hour) * 60 + int(minute)
