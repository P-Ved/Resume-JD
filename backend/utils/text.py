import re
from collections.abc import Iterable


EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_PATTERN = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,4}\)?[\s.-]?)?\d{3}[\s.-]?\d{4}")


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def clean_lines(text: str) -> list[str]:
    return [line.strip(" \t-•") for line in (text or "").splitlines() if line.strip()]


def unique_sorted(values: Iterable[str]) -> list[str]:
    seen: dict[str, str] = {}
    for value in values:
        normalized = normalize_skill(value)
        if normalized and normalized not in seen:
            seen[normalized] = value.strip()
    return sorted(seen.values(), key=lambda item: item.lower())


def normalize_skill(skill: str) -> str:
    return re.sub(r"[^a-z0-9+#.]+", " ", skill.lower()).strip()


def extract_email(text: str) -> str | None:
    match = EMAIL_PATTERN.search(text or "")
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    match = PHONE_PATTERN.search(text or "")
    return normalize_space(match.group(0)) if match else None


def first_likely_name(text: str) -> str | None:
    for line in clean_lines(text)[:8]:
        if EMAIL_PATTERN.search(line) or any(char.isdigit() for char in line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(word[:1].isupper() for word in words if word):
            return line
    return None
