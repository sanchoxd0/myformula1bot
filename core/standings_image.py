"""Генератор HD-таблицы чемпионата F1 2026 (24 пилота + 11 конструкторов) в стиле загруженного постера."""
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config.game_data import DRIVERS, LEGACY_TEAM_MAP, TEAMS, TRACK_DATES, TRACKS

# Цветовые полосы флагов (простые и идеально чёткие на любом разрешении)
FLAGS = {
    "ITA": ("#009246", "#ffffff", "#ce2b37", "v"),
    "NED": ("#ae1c28", "#ffffff", "#21468b", "h"),
    "FRA": ("#0055a4", "#ffffff", "#ef4135", "v"),
    "MON": ("#ce1126", "#ffffff", "#ffffff", "h2"),
    "GBR": ("#012169", "#ffffff", "#c8102e", "uk"),
    "AUS": ("#00247d", "#ffffff", "#cf142b", "uk"),
    "NZL": ("#00247d", "#ffffff", "#cf142b", "uk"),
    "ARG": ("#74acdf", "#ffffff", "#74acdf", "h"),
    "BRA": ("#009c3b", "#ffdf00", "#002776", "br"),
    "GER": ("#111111", "#dd0000", "#ffce00", "h"),
    "ESP": ("#aa151b", "#f1bf00", "#aa151b", "h"),
    "THA": ("#a51931", "#ffffff", "#2d2a4a", "th"),
    "JPN": ("#ffffff", "#bc002d", "#ffffff", "jp"),
    "CAN": ("#ff0000", "#ffffff", "#ff0000", "v"),
    "FIN": ("#ffffff", "#003580", "#ffffff", "fi"),
    "MEX": ("#006847", "#ffffff", "#ce1126", "v"),
    "AUT": ("#ed2939", "#ffffff", "#ed2939", "h"),
    "USA": ("#b22234", "#ffffff", "#3c3b6e", "us"),
    "EST": ("#0072ce", "#000000", "#ffffff", "h"),
}

_TEAM_BY_NAME = {t["name"]: t for t in TEAMS}


def _load_font(size: int, bold: bool = False, display: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if display:
        candidates += [
            r"C:\Windows\Fonts\bahnschrift.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif bold:
        candidates += [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates += [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _draw_flag(draw: ImageDraw.ImageDraw, code: str, x: int, y: int, w: int, h: int) -> None:
    spec = FLAGS.get(code, ("#334155", "#64748b", "#94a3b8", "h"))
    c1, c2, c3, kind = spec
    if kind == "h":
        h1 = h // 3
        draw.rectangle([x, y, x + w, y + h1], fill=c1)
        draw.rectangle([x, y + h1, x + w, y + 2 * h1], fill=c2)
        draw.rectangle([x, y + 2 * h1, x + w, y + h], fill=c3)
    elif kind == "h2":
        hm = h // 2
        draw.rectangle([x, y, x + w, y + hm], fill=c1)
        draw.rectangle([x, y + hm, x + w, y + h], fill=c2)
    elif kind == "v":
        w1 = w // 3
        draw.rectangle([x, y, x + w1, y + h], fill=c1)
        draw.rectangle([x + w1, y, x + 2 * w1, y + h], fill=c2)
        draw.rectangle([x + 2 * w1, y, x + w, y + h], fill=c3)
    elif kind == "jp":
        draw.rectangle([x, y, x + w, y + h], fill=c1)
        r = min(w, h) // 3
        cx, cy = x + w // 2, y + h // 2
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c2)
    elif kind == "br":
        draw.rectangle([x, y, x + w, y + h], fill=c1)
        draw.polygon([(x + w // 2, y + 2), (x + w - 3, y + h // 2), (x + w // 2, y + h - 2), (x + 3, y + h // 2)], fill=c2)
        r = min(w, h) // 5
        cx, cy = x + w // 2, y + h // 2
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c3)
    elif kind == "fi":
        draw.rectangle([x, y, x + w, y + h], fill=c1)
        draw.rectangle([x, y + h // 2 - 2, x + w, y + h // 2 + 2], fill=c2)
        draw.rectangle([x + w // 3 - 2, y, x + w // 3 + 2, y + h], fill=c2)
    elif kind == "th":
        draw.rectangle([x, y, x + w, y + h], fill=c1)
        draw.rectangle([x, y + h // 5, x + w, y + 4 * h // 5], fill=c2)
        draw.rectangle([x, y + h // 3, x + w, y + 2 * h // 3], fill=c3)
    elif kind == "us":
        draw.rectangle([x, y, x + w, y + h], fill=c2)
        for i in range(0, h, max(3, h // 5)):
            draw.rectangle([x, y + i, x + w, min(y + h, y + i + max(2, h // 10))], fill=c1)
        draw.rectangle([x, y, x + int(w * 0.48), y + int(h * 0.56)], fill=c3)
    elif kind == "uk":
        if code in ("AUS", "NZL"):
            # Флаги Австралии и Новой Зеландии: Union Jack в левом верхнем углу + звёзды справа
            draw.rectangle([x, y, x + w, y + h], fill="#012169")
            cw, ch = w // 2, h // 2
            draw.line([(x, y), (x + cw, y + ch)], fill="#ffffff", width=3)
            draw.line([(x + cw, y), (x, y + ch)], fill="#ffffff", width=3)
            draw.line([(x, y), (x + cw, y + ch)], fill="#c8102e", width=1)
            draw.line([(x + cw, y), (x, y + ch)], fill="#c8102e", width=1)
            draw.rectangle([x, y + ch // 2 - 2, x + cw, y + ch // 2 + 2], fill="#ffffff")
            draw.rectangle([x + cw // 2 - 2, y, x + cw // 2 + 2, y + ch], fill="#ffffff")
            draw.rectangle([x, y + ch // 2 - 1, x + cw, y + ch // 2 + 1], fill="#c8102e")
            draw.rectangle([x + cw // 2 - 1, y, x + cw // 2 + 1, y + ch], fill="#c8102e")
            star_color = "#ff2b2b" if code == "NZL" else "#ffffff"
            for sx, sy in [(0.74, 0.25), (0.86, 0.44), (0.72, 0.68), (0.64, 0.48)]:
                px, py = x + int(w * sx), y + int(h * sy)
                draw.ellipse([px - 2, py - 2, px + 2, py + 2], fill=star_color)
        else:
            # Настоящий британский флаг Union Jack (с диагональными полосами!)
            draw.rectangle([x, y, x + w, y + h], fill="#012169")
            draw.line([(x, y), (x + w, y + h)], fill="#ffffff", width=6)
            draw.line([(x + w, y), (x, y + h)], fill="#ffffff", width=6)
            draw.line([(x, y), (x + w, y + h)], fill="#c8102e", width=2)
            draw.line([(x + w, y), (x, y + h)], fill="#c8102e", width=2)
            draw.rectangle([x, y + h // 2 - 4, x + w, y + h // 2 + 4], fill="#ffffff")
            draw.rectangle([x + w // 2 - 4, y, x + w // 2 + 4, y + h], fill="#ffffff")
            draw.rectangle([x, y + h // 2 - 2, x + w, y + h // 2 + 2], fill="#c8102e")
            draw.rectangle([x + w // 2 - 2, y, x + w // 2 + 2, y + h], fill="#c8102e")
    draw.rectangle([x, y, x + w, y + h], outline="#0f172a", width=1)


def _draw_f1_mark(draw: ImageDraw.ImageDraw, cx: int, cy: int) -> None:
    """Стилизованный красный логотип в шапке."""
    draw.polygon([(cx - 110, cy + 28), (cx - 42, cy - 28), (cx + 85, cy - 28), (cx + 68, cy - 8), (cx - 28, cy - 8), (cx - 66, cy + 28)], fill="#ff1e00")
    draw.polygon([(cx - 42, cy + 28), (cx - 12, cy + 2), (cx + 58, cy + 2), (cx + 42, cy + 18), (cx - 4, cy + 18), (cx - 16, cy + 28)], fill="#ff1e00")
    draw.polygon([(cx + 68, cy + 28), (cx + 115, cy - 28), (cx + 148, cy - 28), (cx + 100, cy + 28)], fill="#ff1e00")


def _draw_mini_car(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, color: str) -> None:
    """Минималистичный векторный силуэт болида Ф1 для карточек."""
    cy = y + h // 2
    # Корпус
    draw.rounded_rectangle([x + 6, cy - 5, x + w - 12, cy + 5], radius=4, fill=color)
    # Нос
    draw.polygon([(x + w - 14, cy - 4), (x + w, cy + 1), (x + w - 14, cy + 5)], fill=color)
    # Антикрыло
    draw.rectangle([x, cy - 10, x + 10, cy + 6], fill="#111827")
    # Кокпит
    draw.rounded_rectangle([x + w // 2 - 12, cy - 9, x + w // 2 + 8, cy], radius=3, fill="#0f172a")
    # Колёса
    draw.ellipse([x + 8, cy + 2, x + 22, cy + 16], fill="#111827", outline="#334155", width=2)
    draw.ellipse([x + w - 28, cy + 2, x + w - 14, cy + 16], fill="#111827", outline="#334155", width=2)


def render_standings_png(season: dict | None = None, title_round: str | None = None) -> bytes:
    """Генерирует чёткую HD-картинку (1440×1980) турнирной таблицы 2026 года."""
    W, H = 1440, 2000
    bg = "#12151f"
    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    # Лёгкий градиент сверху
    for y in range(260):
        c = int(18 + (12 * (1 - y / 260)))
        draw.line([(0, y), (W, y)], fill=(c, c + 4, c + 14))

    f_year = _load_font(62, display=True)
    f_sec = _load_font(40, display=True)
    f_sub = _load_font(22, bold=True)
    f_date = _load_font(15, bold=False)
    f_pos = _load_font(34, display=True)
    f_pts = _load_font(36, display=True)
    f_num = _load_font(20, display=True)
    f_first = _load_font(20, bold=False)
    f_last = _load_font(25, bold=True)
    f_team = _load_font(34, display=True)
    f_eng = _load_font(19, bold=True)
    f_meta = _load_font(17, bold=False)

    # Шапка 2026 F1 2026
    draw.text((290, 56), "2026", font=f_year, fill="#f8fafc", anchor="mm")
    _draw_f1_mark(draw, W // 2, 58)
    draw.text((W - 290, 56), "2026", font=f_year, fill="#f8fafc", anchor="mm")

    # Полоса мини-календаря (2 ряда по 12 этапов)
    current_round = int(season.get("round", 0)) if season else 0
    for idx in range(24):
        row = idx // 12
        col = idx % 12
        cx = 92 + col * 114
        cy = 132 + row * 56
        done = idx < current_round
        is_next = idx == current_round and current_round < 24
        pill_fill = "#ff1e00" if is_next else ("#263042" if done else "#1a202d")
        txt_fill = "#ffffff" if (is_next or done) else "#64748b"
        draw.rounded_rectangle([cx - 48, cy - 16, cx + 48, cy + 16], radius=7, fill=pill_fill)
        draw.text((cx, cy - 1), TRACK_DATES[idx], font=f_date, fill=txt_fill, anchor="mm")

    # Тонкий разделитель и бейдж этапа
    draw.line([(48, 224), (W - 48, 224)], fill="#2a3242", width=2)
    if title_round:
        round_label = title_round
    elif season:
        if current_round == 0:
            round_label = "СЕЗОН 2026 · СТАРТ (0 ОЧКОВ)"
        elif current_round >= len(TRACKS):
            round_label = "СЕЗОН 2026 · ИТОГОВАЯ ТАБЛИЦА"
        else:
            round_label = f"ПОСЛЕ ЭТАПА {current_round}/24 · {TRACKS[current_round - 1][0].upper()}"
    else:
        round_label = "СЕЗОН 2026 · СТАРТ (0 ОЧКОВ)"
    draw.rounded_rectangle([W // 2 - 230, 206, W // 2 + 230, 240], radius=12, fill="#1f2937", outline="#ff1e00", width=2)
    draw.text((W // 2, 223), round_label, font=f_sub, fill="#f8fafc", anchor="mm")

    # Заголовки двух колонок
    left_center = 395
    right_center = 1095
    draw.text((left_center, 278), "WORLD", font=f_sec, fill="#f8fafc", anchor="mm")
    draw.text((left_center, 322), "DRIVERS'", font=f_sec, fill="#f8fafc", anchor="mm")
    draw.text((left_center, 366), "CHAMPIONSHIP", font=f_sec, fill="#f8fafc", anchor="mm")

    draw.text((right_center, 278), "WORLD", font=f_sec, fill="#f8fafc", anchor="mm")
    draw.text((right_center, 322), "CONSTRUCTORS'", font=f_sec, fill="#f8fafc", anchor="mm")
    draw.text((right_center, 366), "CHAMPIONSHIP", font=f_sec, fill="#f8fafc", anchor="mm")

    # Подготовка данных пилотов (все 24, безопасное чтение даже для старых сезонов)
    raw_dp = season.get("dp", []) if season else []
    driver_points = [int(raw_dp[i]) if i < len(raw_dp) else 0 for i in range(len(DRIVERS))]
    driver_team_map = {}
    if season:
        for t in season["teams"]:
            real_name = LEGACY_TEAM_MAP.get(t["name"], t["name"])
            for d_idx in t.get("drivers", []):
                driver_team_map[d_idx] = real_name
    driver_order = sorted(
        range(len(DRIVERS)),
        key=lambda i: (-int(driver_points[i]), i),
    )

    # Отрисовка 24 пилотов слева
    start_y = 412
    row_h = 62
    gap_y = 6
    card_x = 248
    card_w = 505

    for rank, d_idx in enumerate(driver_order, 1):
        d = DRIVERS[d_idx]
        t_name = driver_team_map.get(d_idx, d["team"])
        t_meta = _TEAM_BY_NAME.get(t_name, TEAMS[0])
        y = start_y + (rank - 1) * (row_h + gap_y)
        pts = int(driver_points[d_idx])

        # Позиция и очки
        pos_color = "#ff2e17" if rank <= 3 else "#f1f5f9"
        draw.text((78, y + row_h // 2), str(rank), font=f_pos, fill=pos_color, anchor="mm")
        draw.text((178, y + row_h // 2), str(pts), font=f_pts, fill="#ffffff", anchor="mm")

        # Светлая карточка пилота
        draw.rounded_rectangle([card_x, y, card_x + card_w, y + row_h], radius=7, fill=t_meta["card_bg"])
        # Цветная полоса команды слева
        draw.rounded_rectangle([card_x, y, card_x + 12, y + row_h], radius=4, fill=t_meta["color"])
        # Аватар-кружок с номером (чисто и без чужих лиц/водяных знаков)
        av_cx = card_x + 56
        av_cy = y + row_h // 2
        draw.ellipse([av_cx - 22, av_cy - 22, av_cx + 22, av_cy + 22], fill=t_meta["color"])
        draw.text((av_cx, av_cy), str(d["number"]), font=f_num, fill="#ffffff", anchor="mm")

        # Имя и фамилия
        parts = d["name"].split(" ", 1)
        first = parts[0]
        last = parts[1].upper() if len(parts) > 1 else d["name"].upper()
        draw.text((card_x + 96, y + 18), first, font=f_first, fill="#1e293b", anchor="lm")
        draw.text((card_x + 96, y + 43), last, font=f_last, fill="#0f172a", anchor="lm")

        # Флаг и название команды справа
        _draw_flag(draw, d["country"], card_x + card_w - 58, y + 11, 44, 26)
        draw.text((card_x + card_w - 14, y + 48), t_name.upper(), font=f_date, fill="#475569", anchor="rm")

    # Подготовка данных конструкторов (все 11, старт по 0 очков)
    if season:
        team_rows = sorted(season["teams"], key=lambda t: (-int(t["points"]), -t["engine"]))
    else:
        team_rows = [dict(t, points=0, boss="ИИ", uid=None) for t in TEAMS]

    t_start_y = 418
    t_row_h = 122
    t_gap_y = 18
    t_card_x = 975
    t_card_w = 415

    for rank, t in enumerate(team_rows, 1):
        real_name = LEGACY_TEAM_MAP.get(t["name"], t["name"])
        meta = _TEAM_BY_NAME.get(real_name, TEAMS[0])
        y = t_start_y + (rank - 1) * (t_row_h + t_gap_y)
        pts = int(t["points"])

        pos_color = "#ff2e17" if rank <= 3 else "#f1f5f9"
        draw.text((835, y + t_row_h // 2), str(rank), font=f_pos, fill=pos_color, anchor="mm")
        draw.text((915, y + t_row_h // 2), str(pts), font=f_pts, fill="#ffffff", anchor="mm")

        # Карточка команды
        draw.rounded_rectangle([t_card_x, y, t_card_x + t_card_w, y + t_row_h], radius=10, fill=meta["card_bg"])
        draw.rounded_rectangle([t_card_x, y, t_card_x + 14, y + t_row_h], radius=5, fill=meta["color"])

        # Название команды и мотор
        draw.text((t_card_x + t_card_w // 2 + 4, y + 34), real_name.upper(), font=f_team, fill="#0f172a", anchor="mm")
        draw.text((t_card_x + t_card_w // 2 + 4, y + 63), meta["engine_badge"], font=f_eng, fill="#475569", anchor="mm")

        # Имя менеджера (если человек) или настоящий директор команды
        boss_label = f"BOSS: {t['boss'].upper()}" if t.get("uid") else meta.get("principal", "TEAM PRINCIPAL").upper()
        draw.text((t_card_x + 28, y + 98), boss_label, font=f_meta, fill="#334155", anchor="lm")

        # Мини-силуэт болида и флаг
        _draw_mini_car(draw, t_card_x + t_card_w - 190, y + 76, 118, 34, meta["color"])
        _draw_flag(draw, meta["country"], t_card_x + t_card_w - 58, y + 84, 44, 26)

    # Нижняя подпись
    draw.text((W // 2, H - 24), "FORMULA MANAGER BOT · 2026 CHAMPIONSHIP STANDINGS (HD)", font=f_date, fill="#64748b", anchor="mm")

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
