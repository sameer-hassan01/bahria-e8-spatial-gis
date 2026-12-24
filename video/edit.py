"""
Assembles the project video from the recorded clips and cards.

  python edit.py                 -> ROUGH_CUT.mp4 (silent, target timings from the script)
  python edit.py timings.json voice.wav -> FINAL.mp4 (scene lengths from the voiceover, voice mixed in)

timings.json: {"S01": 11.8, "S02": 24.3, ...} seconds per scene.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS, CARDS, TMP = (os.path.join(HERE, d) for d in ("clips", "cards", "tmp"))
os.makedirs(TMP, exist_ok=True)
FPS = 30
MAP_PNG = os.path.join(HERE, "..", "department_map.png")

# crops that remove empty panels so text is larger (x, y, w, h in source pixels)
SSMS_CROP = (335, 140, 1600, 900)          # SSMS: drop Object Explorer, keep editor + results + status bar
PGADMIN_CROP = (0, 0, 1440, 810)           # pgAdmin: the busy top-left of the 1920x1080 page
QGIS_CROP = (9, 0, 1920, 1038)             # QGIS window minus its border

SCENES = [
    # clip part: ("clip", file, in, out, crop, seconds_share, mode)
    #   mode "hold"      play at normal speed, freeze the last frame for any extra time (results grids)
    #   mode "stretch"   speed the footage up or down to fill its share (0.45x..1.6x of normal duration)
    #   mode "holdstart" freeze the FIRST frame for the extra time, then play (lets narration catch up)
    ("S01", 12, [("card", "01_title")], None),
    ("S02", 23, [("card", "02_problem")], None),
    ("S03", 20, [("card", "03_architecture")], None),
    ("S04", 35, [("clip", "03_point_picker.mp4", 4.5, 34.5, None, 1, "holdstart")], "lt_capture"),
    ("S05", 35, [("clip", "ssms_Q00_table_structure.mp4", 0, None, SSMS_CROP, 24, "hold"),
                 ("clip", "ssms_Q01_points_wkt.mp4", 0, None, SSMS_CROP, 12, "hold")], "lt_schema"),
    ("S06", 55, [("clip", "ssms_Q02_distance_E01_C02.mp4", 0, None, SSMS_CROP, 8, "hold"),
                 ("clip", "ssms_Q03_perimeter_area.mp4", 0, None, SSMS_CROP, 15, "hold"),
                 ("clip", "ssms_Q11_building_coordinates.mp4", 0, None, SSMS_CROP, 6, "hold"),
                 ("clip", "ssms_Q10_spatial_indexes.mp4", 0, None, SSMS_CROP, 6, "hold")], "lt_queries"),
    ("S07", 25, [("card", "04_concepts")], None),
    ("S08", 46, [("clip", "05_pgadmin.mp4", 6.5, 12.0, PGADMIN_CROP, 11.6, "stretch"),
                 ("clip", "05_pgadmin.mp4", 20.0, 21.0, PGADMIN_CROP, 7.6, "hold"),       # CREATE TABLE geometry(Polygon,4326)
                 ("clip", "05_pgadmin.mp4", 26.5, 54.4, PGADMIN_CROP, 12.5, "stretch"),
                 ("clip", "05_pgadmin.mp4", 54.4, 61.6, PGADMIN_CROP, 3.6, "stretch")], "lt_postgis"),
    ("S09", 55, [("clip", "06_qgis_live.mp4", 0, 58.0, QGIS_CROP, 1, "stretch")], "lt_qgis"),
    ("S10", 25, [("kenburns", None)], "lt_layout"),
    ("S11", 20, [("card", "05_results")], None),
    ("S12", 10, [("card", "06_closing")], None),
]


def run(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("ffmpeg failed: " + r.stderr[-2000:])


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


NORM = f"scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x12232e,setsar=1,fps={FPS}"


def render_scene(sid, target, parts, caption):
    out = os.path.join(TMP, sid + ".mp4")
    pieces = []
    clip_parts = [p for p in parts if p[0] == "clip"]
    natural = []
    for p in clip_parts:
        src = os.path.join(CLIPS, p[1]); dur = probe(src)
        end = p[3] if p[3] else dur
        natural.append(max(0.5, min(end, dur) - p[2]))
    weight = [p[5] if len(p) > 5 else n for p, n in zip(clip_parts, natural)]
    total_nat = sum(weight) if weight else 0
    for i, p in enumerate(parts):
        po = os.path.join(TMP, f"{sid}_{i}.mp4")
        if p[0] == "card":
            run(["-loop", "1", "-t", f"{target:.3f}", "-i", os.path.join(CARDS, p[1] + ".png"),
                 "-vf", NORM, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", po])
        elif p[0] == "kenburns":
            n = int(target * FPS)
            a, b = int(n * 0.40), int(n * 0.55)
            # canvas: map scaled to 2160 high on a white 3840x2160 page; zoom into the map, then pan to the right panel
            zx = f"if(lt(on,{a}),1+0.45*on/{a},1.45)"
            cx = f"if(lt(on,{b}),1470,1470+(2900-1470)*(on-{b})/{max(1, n - b)})"
            run(["-i", MAP_PNG, "-vf",
                 "scale=-1:2160,pad=3840:2160:(ow-iw)/2:0:color=white,"
                 f"zoompan=z='{zx}':x='{cx}-iw/zoom/2':y='1150-ih/zoom/2':d={n}:s=1920x1080:fps={FPS},setsar=1",
                 "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", po])
        else:
            name, t_in, t_out, crop = p[1], p[2], p[3], p[4]
            mode = p[6] if len(p) > 6 else "hold"
            k = clip_parts.index(p)
            share = target * weight[k] / total_nat           # this piece's share of the scene
            nat = natural[k]
            vf = []
            if crop: vf.append("crop={2}:{3}:{0}:{1}".format(*crop))
            vf.append(NORM)
            if mode == "stretch":
                f = min(1.6, max(0.45, share / nat))         # >1 slower, <1 faster
                vf.append(f"setpts={f:.4f}*PTS")
                if nat * f < share - 0.01: vf.append(f"tpad=stop_mode=clone:stop_duration={share - nat * f:.3f}")
            elif mode == "holdstart":
                extra = max(0.0, share - nat)
                if extra > 0.01: vf.append(f"tpad=start_mode=clone:start_duration={extra:.3f}")
            else:
                use = min(nat, share)
                if share - use > 0.01: vf.append(f"tpad=stop_mode=clone:stop_duration={share - use:.3f}")
                nat = use
            vf.append(f"trim=duration={share:.3f},setpts=PTS-STARTPTS")
            run(["-ss", f"{t_in:.3f}", "-t", f"{nat:.3f}", "-i", os.path.join(CLIPS, name), "-vf", ",".join(vf),
                 "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", po])
        pieces.append(po)
    # join pieces, add caption (first 6 s) and a short fade in/out
    lst = os.path.join(TMP, sid + "_list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{x}'\n" for x in pieces)
    joined = os.path.join(TMP, sid + "_joined.mp4")
    run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    fade = f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0, target - 0.35):.3f}:d=0.35"
    if caption:
        cap = os.path.join(CARDS, caption + ".png")
        fc = (f"[1:v]format=rgba,fade=t=in:st=0.6:d=0.5:alpha=1,fade=t=out:st=6.0:d=0.6:alpha=1[c];"
              f"[0:v][c]overlay=0:0:shortest=1,{fade},trim=duration={target:.3f}[v]")
        run(["-i", joined, "-loop", "1", "-t", f"{target:.3f}", "-i", cap, "-filter_complex", fc, "-map", "[v]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out])
    else:
        run(["-i", joined, "-vf", f"{fade},trim=duration={target:.3f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out])
    print(f"{sid}: {probe(out):.1f}s (target {target}s)")
    return out


def main():
    timings = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}
    voice = sys.argv[2] if len(sys.argv) > 2 else None
    outs = [render_scene(sid, timings.get(sid, tgt), parts, cap) for sid, tgt, parts, cap in SCENES]
    lst = os.path.join(TMP, "all.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{x}'\n" for x in outs)
    video = os.path.join(TMP, "video_only.mp4")
    run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video])
    final = os.path.join(HERE, "FINAL.mp4" if voice else "ROUGH_CUT.mp4")
    if voice:
        run(["-i", video, "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-shortest", final])
    else:
        run(["-i", video, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-shortest", final])
    print("wrote", final, f"{probe(final):.1f}s")


if __name__ == "__main__":
    main()
