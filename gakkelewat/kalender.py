from datetime import datetime, timedelta, timezone

ZONA_WIB = timezone(timedelta(hours=7))


def _escape(teks):
    return (
        teks.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")
    )


def _lipat(baris):
    data = baris.encode("utf-8")
    if len(data) <= 75:
        return baris
    potongan, sekarang = [], ""
    for ch in baris:
        batas = 75 if not potongan else 74
        if len((sekarang + ch).encode("utf-8")) > batas:
            potongan.append(sekarang)
            sekarang = ch
        else:
            sekarang += ch
    potongan.append(sekarang)
    return "\r\n ".join(potongan)


def _utc(waktu):
    return waktu.replace(tzinfo=ZONA_WIB).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def buat_ics(agenda, nama_kalender="GakKelewat", dibuat=None):
    dibuat = dibuat or datetime.now()
    baris = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//GakKelewat//Proyek DDP1//ID",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{_escape(nama_kalender)}",
        "X-WR-TIMEZONE:Asia/Jakarta",
    ]
    for item in agenda:
        if item.waktu is None or item.selesai:
            continue
        deskripsi = f"{item.nama_jenis} · {item.grup}\n\n{item.cuplikan}"
        if item.tautan:
            deskripsi += "\n\n" + "\n".join(item.tautan)
        baris += ["BEGIN:VEVENT", f"UID:{item.sidik}@gakkelewat", f"DTSTAMP:{_utc(dibuat)}"]
        if item.ada_jam:
            baris += [f"DTSTART:{_utc(item.waktu)}", f"DTEND:{_utc(item.waktu + timedelta(hours=1))}"]
        else:
            baris += [
                f"DTSTART;VALUE=DATE:{item.waktu:%Y%m%d}",
                f"DTEND;VALUE=DATE:{item.waktu + timedelta(days=1):%Y%m%d}",
            ]
        baris += [
            f"SUMMARY:{_escape(item.emoji + ' ' + item.judul)}",
            f"DESCRIPTION:{_escape(deskripsi)}",
            f"CATEGORIES:{_escape(item.nama_jenis)}",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{_escape(item.judul)}",
            "TRIGGER:-P1D",
            "END:VALARM",
        ]
        if item.ada_jam:
            baris += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_escape(item.judul)}", "TRIGGER:-PT2H", "END:VALARM"]
        baris.append("END:VEVENT")
    baris.append("END:VCALENDAR")
    return "\r\n".join(_lipat(b) for b in baris) + "\r\n"
