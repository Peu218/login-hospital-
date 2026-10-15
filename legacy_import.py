import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from config import LEGACY_PASSWORD_ITERATIONS
from models.constants import GOALS
from models.errors import DuplicateEmailError
from models.validation import EMAIL_RE, clean_text
from repositories.user_repository import UserRepository

HEX_RE = re.compile(r"^[0-9a-fA-F]+$")


@dataclass
class ImportReport:
    imported: int = 0
    duplicates: int = 0
    invalid: int = 0
    errors: list = field(default_factory=list)
    renamed: bool = False


def _valid_record(email, rec):
    if not isinstance(email, str) or not EMAIL_RE.match(email.strip()):
        return False
    if not isinstance(rec, dict):
        return False
    salt, pw_hash, name = rec.get("salt"), rec.get("hash"), rec.get("name")
    if not (isinstance(salt, str) and HEX_RE.match(salt) and len(salt) % 2 == 0):
        return False
    if not (isinstance(pw_hash, str) and HEX_RE.match(pw_hash) and len(pw_hash) == 64):
        return False
    return isinstance(name, str) and len(clean_text(name)) >= 2


def import_legacy_users(db, json_path):
    report = ImportReport()
    path = Path(json_path)
    if not path.exists():
        return report
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        report.errors.append(
            f"{path.name}: arquivo ilegível ou corrompido ({type(exc).__name__}). "
            "Nada foi importado e o arquivo original foi preservado."
        )
        return report
    if not isinstance(data, dict):
        report.errors.append(f"{path.name}: formato inesperado. Nada foi importado.")
        return report

    users = UserRepository(db)
    for email, rec in data.items():
        if not _valid_record(email, rec):
            report.invalid += 1
            continue
        goal = clean_text(rec.get("goal", ""))
        try:
            users.create(
                name=clean_text(rec["name"]),
                email=email.strip().lower(),
                goal=goal if goal in GOALS else "",
                salt=rec["salt"],
                password_hash=rec["hash"].lower(),
                iterations=LEGACY_PASSWORD_ITERATIONS,
                created_at=str(rec.get("created") or "") or None,
            )
            report.imported += 1
        except DuplicateEmailError:
            report.duplicates += 1

    if report.invalid == 0:
        target = path.with_name(path.name + ".migrated")
        try:
            os.replace(path, target)
            report.renamed = True
        except OSError as exc:
            report.errors.append(f"Importação concluída, mas não foi possível renomear o arquivo: {exc}")
    return report
