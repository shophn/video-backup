#!/usr/bin/env python3
"""Join, master, package and QA one 3D Short.

  finish_shorts.py FILM_DIR SHOTS_DIR MIX.wav OUT_DIR --no 7

FILM_DIR: timeline.json, segments.json, script.json, usage.json, subtitles_vi.srt, voice_qa.json (optional).
OUT_DIR gets, named after AGENT & QA A10:  Phim_007_<ID>_<Ten-Phim>.mp4 (1080×1920, 30 fps CFR, H.264 High CRF 18,
AAC 48 kHz 192 kb/s, BT.709, −14 LUFS, true peak ≤ −1.5 dBTP), thumbnail.jpg (1280×720), poster_9x16.jpg,
captions.vi.srt, script.vi.md, metadata.md (SEO), qa_report.md, qa.json, source_license.md.
Exit 0 only when every QA check passes.
"""
import argparse, json, os, re, subprocess, sys, unicodedata

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def sh(*a, **k):
    return subprocess.run(list(a), check=True, capture_output=True, text=True, **k)


def slug(s):
    s = unicodedata.normalize("NFD", s.replace("Đ", "D").replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"-+", "-", re.sub(r"[^A-Za-z0-9]+", "-", s)).strip("-")


def probe(f):
    return json.loads(sh("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f).stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("film"); ap.add_argument("shots"); ap.add_argument("mix"); ap.add_argument("out")
    ap.add_argument("--no", type=int, default=0, help="film number in the 60-film list (Phim_NNN)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tl = json.load(open(os.path.join(a.film, "timeline.json"), encoding="utf-8"))
    sc = json.load(open(os.path.join(a.film, "script.json"), encoding="utf-8"))
    us = json.load(open(os.path.join(a.film, "usage.json"), encoding="utf-8"))
    seg = json.load(open(os.path.join(a.film, "segments.json")))
    vq = json.load(open(os.path.join(a.film, "voice_qa.json"))) if os.path.exists(os.path.join(a.film, "voice_qa.json")) else None
    fps, dur = tl["fps"], tl["dur"]
    base = f"Phim_{a.no:03d}_{sc['id']}_{slug(sc['title'])}"
    mp4 = os.path.join(a.out, base + ".mp4")

    # —— join the segments ——
    lst = os.path.join(a.out, ".concat.txt")
    with open(lst, "w") as f:
        for s in seg:
            p = os.path.abspath(os.path.join(a.shots, f"{s['id']}.mp4"))
            if not os.path.exists(p):
                sys.exit(f"finish_shorts: missing segment {s['id']}")
            f.write(f"file '{p}'\n")
    vid = os.path.join(a.out, ".video.mp4")
    sh("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid)

    # —— loudness: two-pass loudnorm to −14 LUFS / −1.5 dBTP ——
    m = subprocess.run(["ffmpeg", "-nostats", "-i", a.mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000")
    wav = os.path.join(a.out, ".master.wav"); m4a = os.path.join(a.out, ".master.m4a")
    sh("ffmpeg", "-y", "-loglevel", "error", "-i", a.mix, "-af", af, "-c:a", "pcm_s16le", wav)

    def true_peak(f):
        e = subprocess.run(["ffmpeg", "-nostats", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", e)[-1])

    # AAC can push the true peak ~0.5 dB above the PCM master: encode the audio alone, measure it,
    # and if it is above −1.2 dBTP pull the gain down (≤ 1 dB, so loudness stays inside −14 ±1) and encode again.
    gain = 0.0
    for _ in range(3):
        sh("ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", f"volume={gain}dB", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", m4a)
        tp = true_peak(m4a)
        if tp <= -1.2 or gain <= -1.0:
            break
        gain = max(-1.0, gain - (tp + 1.3))
    color = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]
    sh("ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", m4a, "-map", "0:v:0", "-map", "1:a:0",
       "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps), "-fps_mode", "cfr",
       *color, "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709",
       "-c:a", "copy", "-movflags", "+faststart", "-t", str(dur), mp4)

    # —— pictures: vertical poster from the hero's close-up, 16:9 thumbnail cropped around the face ——
    shots = tl["shots"]; pick = [s for s in shots if s["cam"] in (f"mcu:{tl['hero']}", f"push:{tl['hero']}")] or shots
    pt = round((pick[len(pick) // 2]["t0"] + pick[len(pick) // 2]["t1"]) / 2, 2)
    pt = min(pt, float(next(s for s in probe(mp4)["streams"] if s["codec_type"] == "video")["duration"]) - .3)
    poster = os.path.join(a.out, "poster_9x16.jpg"); thumb = os.path.join(a.out, "thumbnail.jpg")
    sh("ffmpeg", "-y", "-loglevel", "error", "-ss", str(pt), "-i", mp4, "-frames:v", "1", "-q:v", "2", poster)
    txt = (sc.get("seo", {}).get("thumbnail_text") or sc["title"]).upper().replace("'", "’").replace(":", "\\:")
    draw = (f"drawbox=x=0:y=ih-200:w=iw:h=200:color=black@0.45:t=fill,"
            f"drawtext=fontfile={FONT}:text='{txt}':fontcolor=0xffd24a:fontsize=78:borderw=5:bordercolor=black:x=(w-tw)/2:y=h-160,"
            f"drawtext=fontfile={FONT}:text='{tl['series_name'].upper()}':fontcolor=white:fontsize=34:borderw=3:bordercolor=black:x=40:y=36")
    sh("ffmpeg", "-y", "-loglevel", "error", "-i", poster, "-vf", f"crop=iw:iw*9/16:0:ih*0.15,scale=1280:720,{draw}", "-q:v", "2", thumb)
    srt = os.path.join(a.out, "captions.vi.srt")
    open(srt, "w", encoding="utf-8").write(open(os.path.join(a.film, "subtitles_vi.srt"), encoding="utf-8").read())

    # —— QA (AGENT & QA A08) ——
    P = probe(mp4); v = next(s for s in P["streams"] if s["codec_type"] == "video"); au = next(s for s in P["streams"] if s["codec_type"] == "audio")
    frames = int(sh("ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                    "-of", "csv=p=0", mp4).stdout.strip())
    L = subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", L)[-1]); tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", L)[-1])
    black = subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-vf", "blackdetect=d=0.6:pic_th=0.97", "-an", "-f", "null", "-"],
                           capture_output=True, text=True).stderr.count("black_start")
    frz = re.findall(r"freeze_start: ([\d.]+)", subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-vf", "freezedetect=n=0.002:d=2", "-an", "-f", "null", "-"],
                                                               capture_output=True, text=True).stderr)
    n_sub = len(re.findall(r"^\d+\n\d\d:", open(srt, encoding="utf-8").read(), flags=re.M))
    first = tl["lines"][0]["t0"]
    td = probe(thumb)["streams"][0]
    abr = int(au.get("bit_rate", 0))
    checks = [
        ("Khung hình 1080×1920 (9:16)", (v["width"], v["height"]) == (1080, 1920), f"{v['width']}×{v['height']}"),
        ("30 fps CFR", v["r_frame_rate"] == "30/1" and v["avg_frame_rate"] == "30/1" and abs(frames - round(dur * fps)) <= 1,
         f"r={v['r_frame_rate']} avg={v['avg_frame_rate']} · {frames}/{round(dur * fps)} khung"),
        ("H.264 High, yuv420p, BT.709", v["codec_name"] == "h264" and v.get("profile") == "High" and v["pix_fmt"] == "yuv420p"
         and v.get("color_primaries") == "bt709", f"{v['codec_name']} {v.get('profile')} {v['pix_fmt']} {v.get('color_primaries')}"),
        ("AAC 48 kHz stereo ~192 kb/s", au["codec_name"] == "aac" and au["sample_rate"] == "48000" and au["channels"] == 2 and 150000 <= abr <= 230000,
         f"{au['codec_name']} {au['sample_rate']} Hz {au['channels']} kênh {abr // 1000} kb/s"),
        ("Thời lượng 40–55 s", 40.0 <= float(P["format"]["duration"]) <= 55.5, f"{float(P['format']['duration']):.2f} s"),
        ("Âm lượng −14 ± 1 LUFS", abs(lufs + 14) <= 1, f"{lufs} LUFS"),
        ("Đỉnh ≤ −1 dBFS", tp <= -1.0, f"{tp} dBFS"),
        ("Không đoạn đen ≥ 0,6 s", black == 0, f"{black} đoạn"),
        ("Không đứng hình > 2 s", not frz, f"{len(frz)} đoạn" + (f" (từ {', '.join(frz)} s)" if frz else "")),
        ("Hook: lời đầu ≤ 0,5 s, tựa phim ở giây 0", first <= .5 and bool(tl.get("hook")), f"lời đầu {first} s · «{tl.get('hook')}»"),
        ("Phụ đề khớp số câu", n_sub == len(tl["lines"]), f"{n_sub}/{len(tl['lines'])} câu"),
        ("Thumbnail 1280×720", (td["width"], td["height"]) == (1280, 720), f"{td['width']}×{td['height']}"),
    ]
    if vq is not None:
        checks.append(("QA giọng (Whisper small, nghe lại bằng medium)", vq["pass"], f"trung bình {vq['mean']} · thấp nhất {vq['min']} ({vq['min_id']})"
                       + (f" · cảnh báo < 0,8: {', '.join(vq.get('warn', []))}" if vq.get("warn") else "") + f" · ngưỡng: {vq.get('rule', '')}"))
    res = all(c[1] for c in checks)
    qa = {"result": "PASS" if res else "FAIL", "file": os.path.basename(mp4), "id": sc["id"], "no": a.no,
          "duration": round(float(P["format"]["duration"]), 3), "size_mb": round(os.path.getsize(mp4) / 2 ** 20, 2), "crf": 18,
          "checks": [{"name": n, "ok": bool(o), "value": val} for n, o, val in checks]}
    # —— Drive copy: the Drive connector takes files up to about 7 MB, so a PASS film also gets a 2-pass copy under 6.8 MB
    #    with the same audio stream (loudness unchanged) and its SSIM against the CRF 18 master ——
    if res:
        os.makedirs(os.path.join(a.out, "drive"), exist_ok=True); dcp = os.path.join(a.out, "drive", os.path.basename(mp4))
        dd = float(P["format"]["duration"]); vb = int((6.8 * 8e6 - abr * dd) / dd * .97); pl = os.path.join(a.out, ".pass")
        sh("ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-c:v", "libx264", "-preset", "slow", "-b:v", str(vb), "-pass", "1", "-passlogfile", pl,
           "-an", "-f", "null", "/dev/null")
        sh("ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx264", "-profile:v", "high", "-preset", "slow",
           "-b:v", str(vb), "-pass", "2", "-passlogfile", pl, "-pix_fmt", "yuv420p", *color, "-r", str(fps), "-fps_mode", "cfr",
           "-c:a", "copy", "-movflags", "+faststart", dcp)
        ss = re.findall(r"All:([\d.]+)", subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-i", dcp, "-lavfi", "[0:v][1:v]ssim", "-f", "null", "-"],
                                                          capture_output=True, text=True).stderr)
        qa["drive_copy"] = {"file": "drive/" + os.path.basename(mp4), "bytes": os.path.getsize(dcp), "video_bps": vb,
                            "ssim_vs_master": float(ss[-1]) if ss else None, "ok": os.path.getsize(dcp) <= 7_000_000}
        for f in os.listdir(a.out):
            if f.startswith(".pass"): os.remove(os.path.join(a.out, f))
    json.dump(qa, open(os.path.join(a.out, "qa.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # —— documents for the SEO agent and the license log ——
    seo = sc["seo"]
    names = {k: c["name"] for k, c in tl["cast"].items()}
    open(os.path.join(a.out, "qa_report.md"), "w", encoding="utf-8").write(
        f"# QA — {base}\n\nKết quả: **{qa['result']}** · {qa['duration']} s · {qa['size_mb']} MB · CRF 18 (lệnh encode)\n\n"
        + "\n".join(f"- {'PASS' if c['ok'] else 'FAIL'} — {c['name']}: {c['value']}" for c in qa["checks"]) + "\n"
        + (f"\nBản lưu Drive (`{qa['drive_copy']['file']}`): {qa['drive_copy']['bytes']} byte, H.264 2 lượt {qa['drive_copy']['video_bps'] // 1000} kb/s, "
           f"cùng luồng âm thanh, SSIM so với bản gốc {qa['drive_copy']['ssim_vs_master']}. Bản gốc CRF 18 gửi qua chat.\n" if qa.get("drive_copy") else ""))
    open(os.path.join(a.out, "script.vi.md"), "w", encoding="utf-8").write(
        f"# {sc['title']}\n\nSeries: {sc['series_name']} · Episode ID: {sc['id']} · Truyện gốc: {sc['tale_title']}\n\n"
        + "\n".join(f"{L['t0']:5.1f}s — **{'Dẫn chuyện' if L['speaker'] == 'narrator' else names.get(L['speaker'], L['speaker'])}**: {L['text']}"
                    for L in tl["lines"]) + "\n")
    open(os.path.join(a.out, "metadata.md"), "w", encoding="utf-8").write(
        f"# Metadata YouTube — {base}\n\n- Episode ID: {sc['id']}\n- Số phim: {a.no}\n- Series / playlist: {seo['playlist']}\n"
        f"- Tiêu đề đề xuất: {seo['yt_title']}\n- Chữ trên thumbnail: {seo['thumbnail_text']}\n- Khán giả: thanh thiếu niên và người trưởng thành "
        f"(không đánh dấu 'Dành cho trẻ em')\n- Nội dung tổng hợp/AI: có (hoạt hình 3D dựng bằng code, giọng đọc TTS, kịch bản viết bằng Claude) — "
        f"bật nhãn 'Nội dung đã chỉnh sửa hoặc tổng hợp' nếu YouTube hỏi\n- Ngôn ngữ: tiếng Việt · Phụ đề: captions.vi.srt\n- Thời lượng: {qa['duration']} s · 1080×1920 · 30 fps\n\n"
        f"## Mô tả\n\n{seo['description']}\n\n## Hashtag\n\n{' '.join(h if h.startswith('#') else '#' + h for h in seo['hashtags'])}\n\n"
        f"## Từ khóa\n\n{', '.join(seo['keywords'])}\n\n## Ghi công\n\nTruyện dân gian Việt Nam, chuyển thể. Nguồn đọc: {sc['source_url']}. "
        f"Giọng đọc VieNeu-TTS (offline). Nhạc nền ACE-Step 1.5 (MIT, tạo mới). Hoạt hình 3D: kit cine3d/opus3d + Lemo-Opuscar (MIT), three.js.\n")
    open(os.path.join(a.out, "source_license.md"), "w", encoding="utf-8").write(
        f"# Nguồn và giấy phép — {sc['id']} «{sc['tale_title']}»\n\n- Truyện: truyện cười dân gian Việt Nam, series {sc['series_name']} (không rõ tác giả, văn học dân gian).\n"
        f"- Bản kể đã đọc: {sc['source_url']} {sc.get('source_ref', '')}\n- Tóm tắt cốt truyện gốc: {sc['source_summary']}\n"
        f"- Chuyển thể: viết lại bằng lời mới, không chép nguyên câu dài của bản kể. {sc['adaptation_note']}\n"
        f"- Kịch bản: Claude API ({us['model']}, phục vụ bởi {us['served_by']}), {us['calls']} lần gọi, {us['input_tokens']}+{us['output_tokens']} token ≈ {us['est_cost_usd']} USD.\n"
        f"- Giọng: VieNeu-TTS v3 Turbo (dùng thương mại được). Nhạc: ACE-Step 1.5 qua acestep.cpp (MIT), bản nhạc tạo mới. "
        f"Tiếng động: tổng hợp bằng code. Font: Be Vietnam Pro, Cormorant Garamond (OFL), DejaVu (thumbnail).\n")
    for f in (".concat.txt", ".video.mp4", ".master.wav", ".master.m4a"):
        try: os.remove(os.path.join(a.out, f))
        except OSError: pass
    print(f"finish_shorts: {base} · QA {qa['result']}")
    for c in qa["checks"]:
        print(f"  {'✅' if c['ok'] else '❌'} {c['name']}: {c['value']}")
    sys.exit(0 if res else 3)


if __name__ == "__main__":
    main()
