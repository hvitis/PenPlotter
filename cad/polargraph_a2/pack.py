"""Pack the Polargraph A2 parts onto two Bambu Lab A1 PETG plates: 1 = moving parts, 2 = brackets."""
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import pack_bambu_3mf as a1

PARTS = [
    ("chassis", 1, "Carriage deck with bearing post, ballast bays and servo cradle", "Płyta wózka z czopem łożysk, balastem i gniazdem serwa"),
    ("uno_tray", 1, "Front Arduino Uno + CNC Shield + 5V converter tray", "Przednia półka Arduino Uno + CNC Shield + przetwornica 5V"),
    ("mount", 2, "Front NEMA 17 motor bracket (same part left and right)", "Przedni uchwyt silnika NEMA 17 (ten sam lewy i prawy)"),
    ("swivel", 2, "Coaxial pivot arm with M3 GT2 clamp", "Ramię obrotowe z zaciskiem paska GT2"),
    ("sled", 2, "Counterweight shoe (for 40×40 PVC channel)", "Ślizg przeciwwagi (do kanału PVC 40×40)"),
    ("vholder", 1, "V holder for two pens, tips meet on the pivot axis", "Uchwyt V na dwa pisaki, końcówki w osi obrotu"),
    ("collar", 2, "Split pen lift collar with M3 clamp", "Dzielony kołnierz pisaka z zaciskiem M3"),
    ("sleeve", 2, "Zero-play 10 mm pen sleeve (V-lands + spring)", "Bezluzowa tuleja pisaka 10 mm (V + sprężyna)"),
    ("rocker", 1, "Two-ended pen rocker for the servo horn", "Dwustronna kołyska pisaków na ramię serwa"),
    ("dock", 1, "Index dock below the sheet", "Dok bazowania pod arkuszem"),
    ("mast", 1, "Servo-lead mast at the upper left (keeps cable off wet ink)", "Maszt przewodu serwa w lewym górnym rogu (kabel nad tuszem)"),
    ("spacer", 1, "6808 inner-race bearing spacer", "Dystans bieżni wewnętrznych 6808"),
]

# Slicer settings for single parts: the motor brackets get solid walls and a denser core.
SETTINGS = {"mount": {"wall_loops": "6", "sparse_infill_density": "40%"}}
BRACKETS = {"uno_tray", "mount", "mast"}  # plate 2; everything on the carriage stays on plate 1


def slice_stats(path):
    """Real grams and time from the Bambu Studio CLI (each run uses its own temp folder)."""
    if not a1.BAMBU_CLI.is_file():
        return {}
    with tempfile.TemporaryDirectory() as tmp:
        res = subprocess.run([str(a1.BAMBU_CLI), "--slice", "1", "--export-slicedata", tmp + "/sdata",
                              "--outputdir", tmp, str(path)], capture_output=True, text=True, timeout=90)
        if res.returncode:
            raise RuntimeError(f"{path.name}: Bambu Studio exit {res.returncode}\n{res.stdout[-400:]}{res.stderr[-400:]}")
        for gcode in Path(tmp).rglob("*.gcode"):
            head = gcode.read_text(encoding="utf-8", errors="ignore")[:8000]
            time = re.search(r"total estimated time:\s*([^\n]+)", head)
            grams = re.search(r"total filament weight \[g\]\s*:\s*([0-9.]+)", head)
            if time and grams:
                return dict(est_grams_petg=float(grams.group(1)), bambu_time=time.group(1).strip())
    return {}


def pack():
    output = HERE / "bambu_a1"
    output.mkdir(exist_ok=True)
    groups = ([], [])
    for key, qty, en, pl in PARTS:
        path = HERE / "stl" / (key + ".stl")
        raw = a1.load_stl(path)
        for i in range(qty):
            groups[key in BRACKETS].append(dict(
                id=key, stl=path.name, file=path.relative_to(ROOT).as_posix(), name=f"{key}_{i+1}",
                desc_en=en, desc_pl=pl, size=raw["size"], raw=raw, vol_cm3=raw["vol_cm3"],
                settings=SETTINGS.get(key, {})))
    bins = []
    for items in groups:
        items.sort(key=lambda p: -p["size"][0] * p["size"][1])
        # The packer is greedy: if largest-first does not fit, try other orders of the four largest parts.
        for head in permutations(items[:4]):
            packed = a1.pack_maxrects([*head, *items[4:]])
            if len(packed) == 1:
                break
        assert len(packed) == 1, f"Plate overflow: {len(packed)}"
        bins += packed
    # Use the tracked A1 preset on all machines, including clean checkouts.
    a1.REF_3MF = HERE.parent / "bambu_a1" / "Plate_1_A1_PETG.3mf"
    master = output / "Polargraph_A2_A1_PETG.3mf"
    a1.make_3mf(master, bins, "Polargraph A2 - 2 plates - Bambu Lab A1 PETG")
    files = [output / f"Polargraph_A2_Plate_{n}_A1_PETG.3mf" for n in (1, 2)]
    for path, one in zip(files, bins):
        a1.make_3mf(path, [one], "Polargraph A2 - " + path.stem)
    with ThreadPoolExecutor() as pool:
        stats = list(pool.map(slice_stats, files))
    plates = []
    for n, (path, one, info) in enumerate(zip(files, bins, stats), 1):
        parts = one["placed"]
        for p in parts:
            del p["raw"], p["size"], p["settings"]
        vol = sum(p["vol_cm3"] for p in parts)
        area = sum(p["w"] * p["h"] for p in parts)
        plates.append(dict(plate=n, parts=parts, parts_count=len(parts), file=path.relative_to(ROOT).as_posix(),
                           filename=path.name, size_kb=round(path.stat().st_size / 1024, 1),
                           utilization_pct=round(100 * area / 256**2, 1), est_grams_petg=round(vol * 0.8),
                           est_hours=round(vol / 16, 1)) | info)
        print(path.name, len(parts), "parts", info)
    data = dict(master_3mf=master.relative_to(ROOT).as_posix(),
                total_instances=sum(p["parts_count"] for p in plates),
                total_grams_petg=round(sum(p["est_grams_petg"] for p in plates), 2), plates=plates)
    (output / "plates_manifest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    pack()
