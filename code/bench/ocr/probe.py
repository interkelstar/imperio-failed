"""Synthetic in-memory OCR cards. No capture, application or UI entry points."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
import os
from pathlib import Path
import re
from statistics import median
import sys
from threading import Event
from time import monotonic, perf_counter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / ".local/ocr/lib")]
from PIL import Image, ImageDraw, ImageFont
from reader import read_rgb


@dataclass(frozen=True)
class Card:
    name: str
    lang: str
    size: tuple[int, int]
    px: int
    rows: tuple[str, ...]
    dark: bool = False
    font: str = "segoeui.ttf"


RU = (
    "Ремонт моста у набережной",
    "Движение не откроют до 16 мая",
    "Первый рейс в 08:35 от причала 7",
    "Билеты для детей стоят 240 рублей",
)
EN = (
    "Evening classes at the observatory",
    "The main gate will not open until 18:20",
    "Take shuttle 42 from platform 9",
    "Booking closes on 27 June at 12:45",
)
MIXED = ("График смен North Bay", "Studio B не работает 14 марта", "Next shift starts at 09:50")
LOCALES = (("ru-RU", RU), ("en-US", EN))


def cards():
    for lang, rows in LOCALES:
        for px in (11, 14, 18, 24, 32):
            for dark in (False, True):
                name = f"{lang}-{px}-{'dark' if dark else 'light'}"
                yield Card(name, lang, (34 * px, 11 * px), px, rows, dark)
        yield Card(f"{lang}-mixed", lang, (760, 216), 22, MIXED, True, "arial.ttf")
        yield Card(f"{lang}-blank", lang, (640, 200), 18, (), lang == "en-US")
    yield Card("en-GB-check", "en-GB", (820, 240), 23,
               ("Autumn centre programme", "First exhibition on 25 October"), font="calibri.ttf")
    yield Card("rows-ru", "ru-RU", (1000, 360), 24, (
        "Зал музея|Начало экскурсии", "Северное крыло|10:40", "Южное крыло|11:55",
        "Ботанический сад|Закрыт до 21 июня", "Павильон бабочек|14:05",
    ))
    yield Card("rows-en", "en-US", (1040, 360), 24, (
        "Collection|Loan period", "Travel guides|21 days", "Local maps|14 days",
        "Rare books|Not available", "Recorded talks|7 days",
    ), True)
    yield Card("full-hd", "ru-RU", (1920, 1080), 22, (
        "Зимнее расписание вокзала", "Утренний экспресс отходит в 06:18",
        "Пересадка на третьей платформе", "В выходные поезда не ходят",
        "Ближайшая электричка в 09:27", "Зал ожидания расположен на втором этаже",
        "До отправления осталось 18 минут", "Справочная работает ежедневно",
        "Обратный рейс прибывает в 19:42", "Выход в город через северный тоннель",
        "Камера хранения открыта до 23:00", "Вечерние рейсы обслуживает касса 11",
    ))


def render(card):
    bg, fg = ("#1e222b", "#e7ebf4") if card.dark else ("#f8f9fc", "#1a2029")
    image = Image.new("RGB", card.size, bg)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(Path(os.environ["WINDIR"]) / "Fonts" / card.font), card.px)
    width, height = card.size
    for row, text in enumerate(card.rows):
        cells = text.split("|")
        for col, value in enumerate(cells):
            x = card.px + width * col // len(cells)
            y = height * (row + 1) // (len(card.rows) + 1)
            left, top, right, bottom = draw.textbbox((x, y), value, font, anchor="lm")
            if left < 0 or top < 0 or right >= (col + 1) * width // len(cells) or bottom >= height:
                raise ValueError(f"Clipped test card {card.name}")
            draw.text((x, y), value, fg, font, anchor="lm")
    return image.tobytes()


def inventory():
    from winrt.runtime import ApartmentType, init_apartment, uninit_apartment
    init_apartment(ApartmentType.MULTI_THREADED)
    try:
        from winrt.windows.media.ocr import OcrEngine
        return [s.language_tag for s in OcrEngine.available_recognizer_languages], OcrEngine.max_image_dimension
    finally:
        uninit_apartment()


def distance(expected, actual):
    prev = list(range(len(actual) + 1))
    for i, a in enumerate(expected, 1):
        row = [i]
        for j, b in enumerate(actual, 1):
            row.append(min(row[-1] + 1, prev[j] + 1, prev[j - 1] + (a != b)))
        prev = row
    return prev[-1]


def norm(text):
    return " ".join(text.casefold().split())


def facts(text):
    return re.findall(r"\d+(?:[.,:/-]\d+)*", text)


def score(card, reading):
    expected = norm(" ".join(card.rows).replace("|", " "))
    observed = norm(" ".join(reading.lines))
    valid = reading.status == ("ok" if expected else "empty")
    return (
        int(valid and observed == expected), distance(expected, observed), len(expected),
        int(valid and facts(expected) == facts(observed)) if facts(expected) else None,
    )


def measure(pool, card, rgb):
    start = perf_counter()
    result = pool.submit(read_rgb, rgb, *card.size, card.lang, Event(), monotonic() + 5).result()
    return result, 1000 * (perf_counter() - start)


def samples():
    for card in cards():
        rgb = render(card)
        yield card, rgb
        if card.px <= 14:
            doubled = tuple(2 * x for x in card.size)
            enlarged = Image.frombytes("RGB", card.size, rgb).resize(doubled, Image.Resampling.LANCZOS)
            yield replace(card, name=card.name + "-2x", size=doubled), enlarged.tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show-synthetic", action="store_true")
    args = parser.parse_args()
    with ThreadPoolExecutor(1) as pool:
        for lang, rows in LOCALES:
            card = Card("first", lang, (748, 242), 22, rows)
            reading, elapsed = measure(pool, card, render(card))
            print(f"first {lang} {reading.status} resolved={reading.language} {elapsed:.1f} ms")
        print("available, max dimension", pool.submit(inventory).result())
        print("case status exact edits/chars numeric median_ms max_ms stable")
        for card, rgb in samples():
            runs = [measure(pool, card, rgb) for _ in range(3)]
            reading = runs[0][0]
            times = [elapsed for _, elapsed in runs]
            exact, edits, chars, numeric = score(card, reading)
            stable = all(r == reading for r, _ in runs)
            print(f"{card.name} {reading.status} {exact} {edits}/{chars} "
                  f"{numeric if numeric is not None else '-'} {median(times):.1f} {max(times):.1f} {stable}")
            if args.show_synthetic and not exact:
                print("  ", " / ".join(reading.lines))


if __name__ == "__main__":
    main()
