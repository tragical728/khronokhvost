"""Запись результатов партии в JSON."""

import json
from pathlib import Path


class StorageError(Exception):
    """Файл результатов есть, но прочитать его как список записей нельзя."""


def append_result(path, record):
    """Добавить одну партию в JSON-файл.

    Файл хранит список объектов. Если файла ещё нет, он создаётся
    вместе с папками. Старые записи не затираются.

    Args:
        path: Куда писать. Относительный путь считается от текущей папки.
        record: Словарь с итогом партии. Должен переживать ``json.dumps``.

    Returns:
        Путь, в который записали файл.

    Raises:
        StorageError: Файл уже существует, но это не JSON-список.
    """

    target = Path(path)
    if target.parent and not target.parent.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
    sessions = []
    if target.exists() and target.stat().st_size > 0:
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise StorageError(
                "файл результатов повреждён: {0}".format(target)
            ) from error
        if not isinstance(loaded, list):
            raise StorageError(
                "в файле результатов ожидался список: {0}".format(target)
            )
        sessions = loaded
    sessions.append(record)
    target.write_text(
        json.dumps(sessions, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return target


def load_results(path):
    """Прочитать сохранённые партии.

    Args:
        path: JSON-файл. Если его нет, возвращается пустой список.

    Returns:
        Список словарей.

    Raises:
        StorageError: Файл есть, но формат не тот.
    """

    target = Path(path)
    if not target.exists() or target.stat().st_size == 0:
        return []
    try:
        loaded = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise StorageError(
            "файл результатов повреждён: {0}".format(target)
        ) from error
    if not isinstance(loaded, list):
        raise StorageError(
            "в файле результатов ожидался список: {0}".format(target)
        )
    return loaded


def best_for_player(path, player):
    """Найти лучший сохранённый счёт этого игрока.

    Args:
        path: JSON со списком партий.
        player: Имя, как оно записано в поле ``player``.

    Returns:
        Максимальный счёт или ``None``, если партий ещё не было.
    """

    scores = []
    for row in load_results(path):
        if not isinstance(row, dict) or row.get("player") != player:
            continue
        score = row.get("score")
        if isinstance(score, (int, float)):
            scores.append(score)
    if not scores:
        return None
    return max(scores)
