#!/usr/bin/env python3
"""
Bilingual (EN + simple PL) static site data bundle generator for
v3 · Polargraph A2 (dedicated low-cost wall-mounted A2 white-ink blueprint plotter).
Imported by scripts/build_site.py to produce assets/polargraph-a2-data.js.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from polargraph_a2_steps import build_steps

PG_GROUP_LABELS = {
    "frame": {"en": "BOARD", "pl": "PŁYTA"},
    "drive": {"en": "DRIVE", "pl": "NAPĘD"},
    "motors": {"en": "MOTORS", "pl": "SILNIKI"},
    "electronics": {"en": "ELEC", "pl": "ELEKTR."},
    "power": {"en": "POWER", "pl": "ZASIL."},
    "hardware": {"en": "BALLAST", "pl": "BALAST"},
    "wiring": {"en": "CABLES", "pl": "KABLE"},
    "consumables": {"en": "SKIDS", "pl": "ŚLIZGI"},
    "print": {"en": "PETG", "pl": "PETG"},
}

PG_GOAL = {
    "PG01": (
        "Dead-flat 12 mm surface prevents warping & keeps white pen pressure even edge-to-edge.",
        "Idealnie płaska płyta 12 mm nie wygina się i daje równy docisk białego pisaka na całym A2.",
    ),
    "PG02": (
        "Sets the 8° lean. Nothing sticks out behind the board, so 20 mm at the top edge is enough.",
        "Ustawia kąt 8°. Z tyłu płyty nic nie wystaje, więc u góry wystarczy 20 mm.",
    ),
    "PG03": (
        "Safely anchors the ~10 kg loaded panel — always match anchors to your actual wall.",
        "Bezpiecznie utrzymuje ok. 10 kg konstrukcji — zawsze dobierz kołki do swojej ściany.",
    ),
    "PG04": (
        "Ready-made snap-lid 40×40 mm PVC channels enclose both counterweights cleanly for 18 PLN.",
        "Gotowe korytko PVC 40×40 mm z pokrywą osłania i prowadzi obie przeciwwagi za 18 zł.",
    ),
    "PG05": (
        "Glass-fibre core: the small stretch that remains is calculated and corrected.",
        "Rdzeń z włókna szklanego: resztę rozciągania program oblicza i koryguje.",
    ),
    "PG06": (
        "40 mm of belt per turn, 160 steps/mm with these motors.",
        "40 mm paska na obrót, z tymi silnikami 160 kroków/mm.",
    ),
    "PG07": (
        "Both belts pull through the axis where the two pen tips meet. Wide enough for both pens to pass through.",
        "Oba paski ciągną przez oś, w której schodzą się końcówki pisaków. Otwór mieści oba pisaki.",
    ),
    "PG08": (
        "400 steps per turn and no gearbox, so no play. More than 20× the torque the plot needs.",
        "400 kroków na obrót i brak przekładni, więc brak luzu. Ponad 20× więcej momentu, niż potrzeba.",
    ),
    "PG09": (
        "Runs GRBL 1.1 over USB.",
        "Uruchamia GRBL 1.1 przez USB.",
    ),
    "PG10": (
        "TMC2209 runs the motors quietly and smoothly at 1/16 step.",
        "TMC2209 prowadzi silniki cicho i płynnie przy 1/16 kroku.",
    ),
    "PG11": (
        "One servo tilts the rocker: level is both pens up, left or right puts one pen down.",
        "Jedno serwo przechyla kołyskę: poziomo oba pisaki w górze, w bok jeden pisak na papierze.",
    ),
    "PG12": (
        "30 W is enough for two motors and the servo.",
        "30 W wystarcza na dwa silniki i serwo.",
    ),
    "PG13": (
        "A separate 5 V line for the servo, so it cannot reset the Uno.",
        "Osobne 5 V dla serwa, żeby nie resetowało Uno.",
    ),
    "PG14": (
        "Twelve large washers sit low in the carriage and keep it on the board. Nine more in each channel keep the belts tight.",
        "Dwanaście dużych podkładek nisko w wózku dociska go do płyty. Po dziewięć w każdym kanale napina paski.",
    ),
    "PG15": (
        "Non-cardinal PTFE skids + 754×580 flush surround let carriage cross all 4 A2 edges cleanly.",
        "Ślizgi PTFE poza osiami X/Y i równe obramowanie 754×580 pozwalają rysować po brzegi A2.",
    ),
    "PG16": (
        "17 parts on two plates, no supports, 17 h 10 min in total.",
        "17 części na dwóch płytach, bez podpór, razem 17 h 10 min.",
    ),
    "PG17": (
        "The motor and servo leads are too short for this board. The free servo loop needs thin silicone wire.",
        "Fabryczne przewody silników i serwa są za krótkie. Wolna pętla serwa wymaga cienkiego przewodu silikonowego.",
    ),
}

PG_STLS = [
    ("chassis.stl", "Carriage deck: bearing post, washer pockets, servo cradle, lead post", "Płyta wózka: czop łożysk, gniazda na podkładki, gniazdo serwa, słupek kabla"),
    ("vholder.stl", "V holder: two pens, tips meet on the pivot axis", "Uchwyt V: dwa pisaki, końcówki w osi obrotu"),
    ("rocker.stl", "Rocker on the servo horn, lifts one pen or both", "Kołyska na ramieniu serwa, unosi jeden pisak albo oba"),
    ("swivel.stl", "Belt arm for a 6808 bearing, M3 clamp (2×)", "Ramię paska na łożysko 6808, zacisk M3 (2 szt.)"),
    ("sleeve.stl", "Pen sleeve without play: V seat and sprung tongue, 10 mm (2×)", "Bezluzowa tuleja pisaka: gniazdo V i sprężysty język, 10 mm (2 szt.)"),
    ("collar.stl", "Split lift collar, clamped on the pen with M3×16 (2×)", "Dzielony kołnierz zaciskany na pisaku śrubą M3×16 (2 szt.)"),
    ("spacer.stl", "4 mm spacer between the two bearings", "Dystans 4 mm między łożyskami"),
    ("sled.stl", "Counterweight carrier for the 40×40 mm channel (2×)", "Nośnik przeciwwagi do kanału 40×40 mm (2 szt.)"),
    ("dock.stl", "Index dock: the carriage always starts from the same point", "Dok bazowania: wózek zawsze startuje z tego samego punktu"),
    ("mount.stl", "Front NEMA 17 motor bracket, same part left and right (2×)", "Przedni uchwyt silnika NEMA 17, ten sam lewy i prawy (2 szt.)"),
    ("mast.stl", "Servo lead mast for the upper left corner, 166 mm", "Maszt przewodu serwa w lewy górny róg, 166 mm"),
    ("uno_tray.stl", "Front tray for Uno, converter and two WAGO connectors", "Przednia tacka na Uno, przetwornicę i dwie złączki WAGO"),
]


def build_polargraph_a2_bundle(root: Path, load_stl_stats, snippet) -> dict:
    manifest = json.loads((root / "cad/polargraph_a2/bambu_a1/plates_manifest.json").read_text(encoding="utf-8"))

    bom_rows = []
    with (root / "bom/polargraph_a2/bom.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            pid = r["part_id"]
            grp = r["group"]
            tag = "PRINTED_BAMBU_A1" if grp == "print" else "CORE_UNCHANGING"
            g_en, g_pl = PG_GOAL[pid]
            bom_rows.append({
                "id": pid,
                "category": grp,
                "tag": tag,
                "groupLabel": PG_GROUP_LABELS[grp],
                "name": r["name"],
                "namePl": r["name_pl"],
                "spec": r["specification"],
                "specPl": r["specification_pl"],
                "goal": g_en,
                "goalPl": g_pl,
                "qty": float(r["qty"]),
                "unit": r["unit"],
                "unitPln": float(r["est_unit_pln"]),
                "totalPln": float(r["est_total_pln"]),
                "query": r["polish_search_query"],
                "vendors": "Allegro · Botland · Kamami · Leroy Merlin / Castorama",
            })

    total_pln = round(sum(r["totalPln"] for r in bom_rows), 2)
    core_pln = round(sum(r["totalPln"] for r in bom_rows if r["tag"] == "CORE_UNCHANGING"), 2)
    filament_pln = round(sum(r["totalPln"] for r in bom_rows if r["tag"] == "PRINTED_BAMBU_A1"), 2)

    plate_of = {x["stl"]: f"Plate {pl['plate']}" for pl in manifest["plates"] for x in pl["parts"]}
    stls = []
    for fn, d_en, d_pl in PG_STLS:
        st = load_stl_stats(root / "cad/polargraph_a2/stl" / fn)
        stls.append({
            "id": fn.replace(".stl", ""),
            "filename": fn,
            "file": f"cad/polargraph_a2/stl/{fn}",
            "scad": "cad/polargraph_a2/parts.py",
            "plate": plate_of[fn],
            "desc": d_en,
            "descPl": d_pl,
            **st,
        })

    firmware_files = [
        {
            "id": "pg-grbl-h",
            "label": "polargraph_a2_servo.patch",
            "file": "firmware/polargraph_a2/grbl_servo/polargraph_a2_servo.patch",
            "desc": "What changes in GRBL 1.1h (vankesteren/grbl-servo): rocker positions on D11, both pens up after every reset. A ready .hex is in the same folder.",
            "descPl": "Zmiany w GRBL 1.1h (vankesteren/grbl-servo): pozycje kołyski na D11, po każdym resecie oba pisaki w górze. Gotowy plik .hex jest w tym samym folderze.",
            "content": (root / "firmware/polargraph_a2/grbl_servo/polargraph_a2_servo.patch").read_text(encoding="utf-8"),
        },
        {
            "id": "pg-grbl-ee",
            "label": "grbl_settings_polargraph_a2.gcode",
            "file": "firmware/polargraph_a2/grbl_settings_polargraph_a2.gcode",
            "desc": "EEPROM setup ($1=255 always hold, $100=$101=160 steps/mm, $120=$121=180 mm/s², $32=0).",
            "descPl": "Ustawienia EEPROM ($1=255 trzymanie silników, $100=$101=160 kroków/mm, 180 mm/s², $32=0).",
            "content": (root / "firmware/polargraph_a2/grbl_settings_polargraph_a2.gcode").read_text(encoding="utf-8"),
        },
        {
            "id": "pg-plot",
            "label": "plot.py (SVG → Belt G-code)",
            "file": "firmware/polargraph_a2/plot.py",
            "desc": "Turns an SVG into belt moves: pulley tangents, belt sag and stretch, your calibration, wet-ink guard.",
            "descPl": "Zamienia SVG na ruchy pasków: styczne kół, zwis i rozciąganie, Twoja kalibracja, ochrona mokrego tuszu.",
            "content": snippet("firmware/polargraph_a2/plot.py", 90),
        },
        {
            "id": "pg-cal",
            "label": "calibrate.py (12 distances)",
            "file": "firmware/polargraph_a2/calibrate.py",
            "desc": "Works out the real wall geometry from distances.csv and writes machine.json for plot.py.",
            "descPl": "Wylicza prawdziwą geometrię ściany z distances.csv i zapisuje machine.json dla plot.py.",
            "content": snippet("firmware/polargraph_a2/calibrate.py", 70),
        },
        {
            "id": "pg-g1",
            "label": "01_dry.gcode (Edge +8 mm Dry Run)",
            "file": "firmware/polargraph_a2/gcode_tests/01_dry.gcode",
            "desc": "Pen-up clearance check around full 594×420 mm A2 sheet + 8 mm bleed.",
            "descPl": "Bezpieczny test bez pisaka: obrys całego A2 (594×420 mm) oraz +8 mm spadu.",
            "content": snippet("firmware/polargraph_a2/gcode_tests/01_dry.gcode", 60),
        },
        {
            "id": "pg-g2",
            "label": "02_grid.gcode (Calibration sheet)",
            "file": "firmware/polargraph_a2/gcode_tests/02_grid.gcode",
            "desc": "A2 border, square, crosses and nine numbered marks to measure for calibrate.py.",
            "descPl": "Ramka A2, kwadrat, krzyżyki i dziewięć ponumerowanych znaków do pomiaru dla calibrate.py.",
            "content": snippet("firmware/polargraph_a2/gcode_tests/02_grid.gcode", 60),
        },
        {
            "id": "pg-g4",
            "label": "04_detail.gcode (White-Ink Sheet)",
            "file": "firmware/polargraph_a2/gcode_tests/04_detail.gcode",
            "desc": "5-zone Lampetie technical lettering, dimension arrows, hatching, blank QR glue frames (0 smudges).",
            "descPl": "5 stref testowych pisma technicznego Lampetie, strzałki, kreskowanie, puste ramki pod wklejane QR.",
            "content": snippet("firmware/polargraph_a2/gcode_tests/04_detail.gcode", 60),
        },
        {
            "id": "pg-g5",
            "label": "05_pens.gcode (Two-pen scales)",
            "file": "firmware/polargraph_a2/gcode_tests/05_pens.gcode",
            "desc": "Two scales that show the offset between the pens to 0.1 mm, for calibrate.py --pen2.",
            "descPl": "Dwie podziałki, które pokazują przesunięcie między pisakami co 0,1 mm, dla calibrate.py --pen2.",
            "content": snippet("firmware/polargraph_a2/gcode_tests/05_pens.gcode", 60),
        },
        {
            "id": "pg-fluidnc",
            "label": "config.yaml (Optional FluidNC)",
            "file": "firmware/polargraph_a2/config.yaml",
            "desc": "Optional MKS DLC32 v2.1 FluidNC config if you already own a DLC32 (use plot.py --controller fluidnc).",
            "descPl": "Opcjonalna konfiguracja FluidNC dla MKS DLC32 v2.1 (użyj plot.py --controller fluidnc).",
            "content": (root / "firmware/polargraph_a2/config.yaml").read_text(encoding="utf-8"),
        },
    ]

    slides = build_steps([r["id"] for r in bom_rows], [x["id"] for x in stls], total_pln, manifest)

    pln, pln_pl = f"{total_pln:.2f} PLN", f"{total_pln:.2f} zł".replace(".", ",")
    grams = manifest["total_grams_petg"]
    comparison = {
        "comparison": [
            {"feature": "Drawing area", "featurePl": "Pole rysowania", "v1": "A2 landscape 610×440 (v2)", "v1Pl": "A2 poziomo 610×440 (v2)", "v2": "Full A2 594×420, edge to edge", "v2Pl": "Pełne A2 594×420, od brzegu do brzegu"},
            {"feature": "Space needed", "featurePl": "Zajmowane miejsce", "v1": "Desk, 900×760 mm", "v1Pl": "Stół, 900×760 mm", "v2": "Wall, 1080×890 mm, 8° lean, all on the front", "v2Pl": "Ściana, 1080×890 mm, kąt 8°, wszystko z przodu"},
            {"feature": "Pens", "featurePl": "Pisaki", "v1": "One, changed by hand", "v1Pl": "Jeden, zmiana ręczna", "v2": "Two, changed by the servo", "v2Pl": "Dwa, przełączane serwem"},
            {"feature": "Motors and drivers", "featurePl": "Silniki i sterowniki", "v1": "2× 17HS4401, 1.8° + TMC2209", "v1Pl": "2× 17HS4401, 1,8° + TMC2209", "v2": "2× 17HM15-0904S, 0.9° + TMC2209", "v2Pl": "2× 17HM15-0904S, 0,9° + TMC2209"},
            {"feature": "Step size", "featurePl": "Wielkość kroku", "v1": "0.0125 mm (80 steps/mm)", "v1Pl": "0,0125 mm (80 kroków/mm)", "v2": "0.00625 mm (160 steps/mm)", "v2Pl": "0,00625 mm (160 kroków/mm)"},
            {"feature": "Printed parts", "featurePl": "Druk 3D", "v1": "3 plates, 682 g (v2)", "v1Pl": "3 płyty, 682 g (v2)", "v2": f"2 plates, {grams:.0f} g", "v2Pl": f"2 płyty, {grams:.0f} g"},
            {"feature": "Parts cost, new", "featurePl": "Koszt nowych części", "v1": "779.30 PLN (v2) / 653.25 PLN (v1)", "v1Pl": "779,30 zł (v2) / 653,25 zł (v1)", "v2": pln, "v2Pl": pln_pl},
        ],
        "unchanged": {
            "en": ["Motors drive the belts directly, without a gearbox", "GT2 belt with glass-fibre core on 20T pulleys", "Both belts pull through the pen axis on two bearings",
                   "1000 mm motor spacing, 300 mm above the sheet", "Sealed 12 V supply, no mains wiring"],
            "pl": ["Silniki napędzają paski bezpośrednio, bez przekładni", "Pasek GT2 z włóknem szklanym na kołach 20T", "Oba paski ciągną przez oś pisaka na dwóch łożyskach",
                   "Rozstaw silników 1000 mm, 300 mm nad arkuszem", "Zamknięty zasilacz 12 V, bez kabli 230 V"],
        },
        "changed": [
            {"code": "2.12 → 0.36 mm", "title": "Calibration from 12 ruler readings", "titlePl": "Kalibracja z 12 pomiarów linijką",
             "desc": "calibrate.py finds the real motor spacing and sheet position. Median worst-point error of 120 simulated builds.", "descPl": "calibrate.py znajduje prawdziwy rozstaw silników i położenie arkusza. Mediana największego błędu ze 120 symulowanych maszyn."},
            {"code": "0.36 → 0 mm", "title": "Belt sag and stretch are calculated", "titlePl": "Zwis i rozciąganie pasków są liczone",
             "desc": "On A2 the free belt is up to about 1.07 m long. plot.py now corrects every point for its weight and stretch.", "descPl": "Na A2 wolny pasek ma do ok. 1,07 m. plot.py koryguje teraz każdy punkt o jego ciężar i rozciąganie."},
            {"code": "0.30 → 0 mm", "title": "Pen sleeve without play", "titlePl": "Tuleja bez luzu",
             "desc": "A sprung tongue presses the pen into a V, so the tip does not jump when the direction changes.", "descPl": "Sprężysty język dociska pisak do V, więc końcówka nie przeskakuje przy zmianie kierunku."},
            {"code": "DOCK", "title": "Printed index dock", "titlePl": "Drukowany dok bazowania",
             "desc": "The carriage starts from the same point every time, instead of being placed on a cross by eye.", "descPl": "Wózek startuje zawsze z tego samego punktu, a nie z krzyżyka ustawianego na oko."},
        ],
        "whatsNew": {
            "en": ["3D build guide with a cable mode: follow each of the 19 wires and tick it off", "Two pens that meet at one point, switched by one servo", "Motors, electronics and cables all on the front, board without cut-outs", "Servo lead from the upper left corner: 26 mm above the paper, 30 mm clear of the pens",
                   "0.9° motors and TMC2209: 0.00625 mm steps", "Wet-ink guard: waits before a foot crosses fresh white ink"],
            "pl": ["Instrukcja 3D z trybem kabli: prześledź i odhacz każdy z 19 przewodów", "Dwa pisaki schodzące się w jednym punkcie, przełączane jednym serwem", "Silniki, elektronika i kable z przodu, płyta bez wycięć", "Przewód serwa z lewego górnego rogu: 26 mm nad papierem, 30 mm od pisaków",
                   "Silniki 0,9° i TMC2209: krok 0,00625 mm", "Ochrona mokrego tuszu: czeka, zanim ślizg przejedzie po świeżej bieli"],
        },
    }

    i18n = {
        "en": {
            "brandSub": f"Wall A2 · Framed Wood · {total_pln:.0f} PLN",
            "verGantry": "Flat · CoreXY Gantry",
            "verAxiDraw": "Flat · AxiDraw A2",
            "verPolargraph": "Wall · Polargraph A2",
            "navOverview": "Overview",
            "navInstructions": "Instructions ▸",
            "nav3dGuide": "3D Guide",
            "navFilm": "Film",
            "navGallery": "Gallery",
            "nav3mf": "3MF",
            "navBom": "BOM",
            "navWiring": "Wiring",
            "navFirmware": "Firmware",
            "navV2": "Compare",
            "heroKicker": "Framed Wall Drawing Robot · Full ISO A2 · Bambu Lab A1",
            "heroTitle": "A drawing robot built like framed art.",
            "heroLead": "Hangs on your wall in a warm birch and oak frame and draws edge to edge on A2 (594 × 420 mm). It switches between two pens by itself, hides its weight channels cleanly along the sides, and corrects belt sag, stretch, and your real wall geometry automatically.",
            "statTravel": "Drawing Area",
            "statRes": "Step size",
            "statCore": "Parts, new",
            "statPrint": "Printed parts",
            "ctaWatchFilm": "Watch the build film ↓",
            "cta3dGuide": "Open 3D build guide",
            "ctaCables3d": "Follow cables in 3D",
            "ctaOpenChecklist": "Checklist →",
            "filmKicker": "Rendered in Blender · Warm Wood Edition · EN / PL",
            "ctaStart": "Build checklist →",
            "ctaSwitchAxiDraw": "Compare Flat AxiDraw A2 ▸",
            "ctaBom": f"Parts list ({total_pln:.0f} PLN)",
            "cta3mf": "Download .3mf",
            "ctaManual": "POLARGRAPH_A2_MANUAL.md",
            "galleryKicker": "Blender renders · Warm Birch & Oak",
            "galleryTitle": "How it looks and how it is wired",
            "galleryHint": "Click any image to zoom",
            "specsKicker": "Calculated and checked in tests/verify_polargraph.py",
            "specsTitle": "What decides accuracy on A2",
            "stlsKicker": f"2 plates · 17 parts · {grams:.0f} g PETG · no supports",
            "stlsTitle": "Bambu Lab A1 plates",
            "plateDlAll": f"Download both plates ({grams:.0f} g)",
            "plateDlOne": "Download this plate",
            "plateViewTop": "Top 256×256 Bed",
            "plateViewIso": "3D Isometric Bed",
            "plateTip": "Click or hover any part on the bed or list to inspect size & check off your print.",
            "stlTableTitle": "12 STL files, 17 printed parts",
            "bomKicker": "Estimated Polish prices, December 2026",
            "bomTitle": f"Parts list ({pln})",
            "bomTip": "Matches the parts you chose: 17HM15-0904S, TMC2209, LM2596S with display, 12 V 2.5 A. PG17 is the cable kit. Prices are estimates without postage.",
            "filterAll": "All (17)",
            "filterCore": "Hardware & Board",
            "filterPrint": "PETG Filament",
            "searchBom": "Search part or Polish query...",
            "searchStl": "Search STL...",
            "elecKicker": "12 V 2.5 A → Uno + CNC Shield V3 + 2× TMC2209 + 5 V converter",
            "elecTitle": "Wiring",
            "fwKicker": "GRBL 1.1 on the Uno, Python on the computer",
            "fwTitle": "Firmware, calibration and test plots",
            "v2Kicker": "What changed for the A2 size",
            "v2Title": "Accuracy and cost",
            "v2UnchangedTitle": "Kept, because it already worked",
            "v2ChangedTitle": "Changed: largest error on the sheet, before → now (calculated)",
            "v2NewTitle": "New",
            "ctaBannerTitle": "Ready to build? Open the checklist",
            "ctaBannerSub": "Ten steps with a tick box for every task, from cutting the board to the first white plot.",
            "goalLabel": "Why this step matters → Next:",
            "itemGoalPrefix": "Goal →",
            "checkAll": "Check All on Page",
            "uncheckAll": "Uncheck Page",
            "prevStep": "← Previous Step",
            "nextStep": "Next Step →",
            "finished": "All Steps Viewed!",
            "notesLabel": "Personal Builder Notes (auto-saved in localStorage)",
            "notesPlaceholder": "Motor colours and coil pairs, Vref, servo angles, carriage weight...",
            "nextIncomplete": "Next Incomplete Step",
            "exportJson": "Export JSON",
            "importJson": "Import JSON",
            "resetBtn": "Reset",
            "copyBtn": "Copy",
            "copyPlBtn": "Copy PL",
            "colDone": "Done", "colItem": "Part / Description", "colPlate": "Plate", "colSize": "Size (mm)", "colVol": "Vol", "colFiles": "Files",
            "colId": "ID", "colTag": "Group", "colQty": "Qty", "colTotal": "PLN", "colSearch": "Search",
            "colFeat": "Feature", "colV1": "v1 / v2 CoreXY", "colV2": "v3 Polargraph A2",
        },
        "pl": {
            "brandSub": f"Ścienny A2 · Rama Dębowa · {total_pln:.0f} zł",
            "verGantry": "Płaski · Brama CoreXY",
            "verAxiDraw": "Płaski · AxiDraw A2",
            "verPolargraph": "Ścienny · Polargraph A2",
            "navOverview": "Przegląd",
            "navInstructions": "Instrukcja ▸",
            "nav3dGuide": "Widok 3D",
            "navFilm": "Film",
            "navGallery": "Galeria",
            "nav3mf": "3MF",
            "navBom": "Zakupy",
            "navWiring": "Kable",
            "navFirmware": "Firmware",
            "navV2": "Porównanie",
            "heroKicker": "Oprawiony ścienny robot rysujący · Pełne A2 · Bambu Lab A1",
            "heroTitle": "Robot rysujący jak oprawiony obraz.",
            "heroLead": "Wisi na ścianie w ciepłej brzozowo-dębowej ramie i rysuje od brzegu do brzegu A2 (594 × 420 mm). Sam przełącza dwa pisaki, chowa przeciwwagi w bocznych kanałach i koryguje zwis, rozciąganie pasków oraz geometrię Twojej ściany.",
            "statTravel": "Pole rysowania",
            "statRes": "Wielkość kroku",
            "statCore": "Części, nowe",
            "statPrint": "Druk 3D",
            "ctaWatchFilm": "Obejrzyj film z montażu ↓",
            "cta3dGuide": "Otwórz instrukcję 3D",
            "ctaCables3d": "Śledź kable w 3D",
            "ctaOpenChecklist": "Lista →",
            "filmKicker": "Render Blender · Edycja Drewniana · EN / PL",
            "ctaStart": "Lista montażu →",
            "ctaSwitchAxiDraw": "Porównaj z płaskim AxiDraw A2 ▸",
            "ctaBom": f"Lista zakupów ({total_pln:.0f} zł)",
            "cta3mf": "Pobierz .3mf",
            "ctaManual": "POLARGRAPH_A2_MANUAL.md",
            "galleryKicker": "Rendery Blender · Ciepła brzoza i dąb",
            "galleryTitle": "Jak wygląda i jak jest połączony",
            "galleryHint": "Kliknij zdjęcie, aby powiększyć",
            "specsKicker": "Obliczone i sprawdzone w tests/verify_polargraph.py",
            "specsTitle": "Co decyduje o dokładności na A2",
            "stlsKicker": f"2 płyty · 17 części · {grams:.0f} g PETG · bez podpór",
            "stlsTitle": "Płyty Bambu Lab A1",
            "plateDlAll": f"Pobierz obie płyty ({grams:.0f} g)",
            "plateDlOne": "Pobierz tę płytę",
            "plateViewTop": "Widok z góry 256×256",
            "plateViewIso": "Widok 3D izo",
            "plateTip": "Kliknij część na stole lub na liście, żeby sprawdzić wymiar i odhaczyć wydruk.",
            "stlTableTitle": "12 plików STL, 17 drukowanych części",
            "bomKicker": "Szacunkowe ceny w Polsce, grudzień 2026",
            "bomTitle": f"Lista zakupów ({pln_pl})",
            "bomTip": "Zgadza się z wybranymi częściami: 17HM15-0904S, TMC2209, LM2596S z wyświetlaczem, 12 V 2,5 A. PG17 to zestaw kabli. Ceny szacunkowe, bez wysyłki.",
            "filterAll": "Wszystkie (17)",
            "filterCore": "Części i płyta",
            "filterPrint": "Filament PETG",
            "searchBom": "Szukaj części lub frazy PL...",
            "searchStl": "Szukaj pliku STL...",
            "elecKicker": "12 V 2,5 A → Uno + CNC Shield V3 + 2× TMC2209 + przetwornica 5 V",
            "elecTitle": "Okablowanie",
            "fwKicker": "GRBL 1.1 na Uno, Python na komputerze",
            "fwTitle": "Firmware, kalibracja i wydruki testowe",
            "v2Kicker": "Co zmieniono pod format A2",
            "v2Title": "Dokładność i koszt",
            "v2UnchangedTitle": "Bez zmian, bo działało",
            "v2ChangedTitle": "Zmienione: największy błąd na arkuszu, przed → teraz (obliczenia)",
            "v2NewTitle": "Nowe",
            "ctaBannerTitle": "Gotowy do budowy? Otwórz listę montażu",
            "ctaBannerSub": "Dziesięć kroków z polem do odhaczenia przy każdym zadaniu, od cięcia płyty do pierwszego białego rysunku.",
            "goalLabel": "Po co jest ten krok i co dalej:",
            "itemGoalPrefix": "Cel →",
            "checkAll": "Zaznacz stronę",
            "uncheckAll": "Odznacz stronę",
            "prevStep": "← Poprzedni krok",
            "nextStep": "Następny krok →",
            "finished": "Koniec instrukcji!",
            "notesLabel": "Twoje notatki z budowy (zapisywane w localStorage)",
            "notesPlaceholder": "Kolory i pary cewek, Vref, kąty serwa, masa wózka...",
            "nextIncomplete": "Pierwszy niedokończony krok",
            "exportJson": "Eksport JSON",
            "importJson": "Import JSON",
            "resetBtn": "Resetuj",
            "copyBtn": "Copy",
            "copyPlBtn": "Kopiuj PL",
            "colDone": "Gotowe", "colItem": "Część / opis", "colPlate": "Płyta", "colSize": "Wymiar (mm)", "colVol": "Obj.", "colFiles": "Pliki",
            "colId": "ID", "colTag": "Grupa", "colQty": "Ilość", "colTotal": "PLN", "colSearch": "Szukaj",
            "colFeat": "Cecha", "colV1": "v1 / v2 CoreXY", "colV2": "v3 Polargraph A2",
        },
    }

    return {
        "meta": {
            "variant": "polargraph_a2",
            "storageKey": "polargraph_a2_state_v1",
            "name": "Polargraph A2",
            "version": "v3 · Wall A2",
            "totalCorePln": total_pln,
            "coreOnlyPln": core_pln,
            "totalFilamentPln": filament_pln,
            "totalV1Pln": total_pln,
            "totalSpoolPln": round(core_pln + 55.0, 2),
            "totalSlicedGrams": grams,
        },
        "geometry": {
            "panelW": 1080, "panelH": 890, "span": 1000, "drop": 300, "axisY": 45,
            "sheetW": 594, "sheetH": 420, "surroundW": 754, "surroundH": 580,
            "homeTail": 425, "gondolaR": 58, "gondolaKg": 0.375, "cwKg": 0.135,
            "leanDeg": 8, "motorTorqueNcm": 36.0,
            "ptfe": [[16, -43], [32, 40], [-32, 40]],
        },
        "i18n": i18n,
        "bambu3mf": manifest,
        "bom": bom_rows,
        "stls": stls,
        "firmware": firmware_files,
        "gallery": [
            {"img": f"docs/images/polargraph_a2/{f}", "title": t, "titlePl": tp, "sub": u, "subPl": up}
            for f, t, tp, u, up in (
                ("wall.jpg", "On the wall", "Na ścianie", "1080×890 mm board, everything on the front", "Płyta 1080×890 mm, wszystko z przodu"),
                ("carriage.jpg", "Carriage with two pens", "Wózek z dwoma pisakami", "One servo, both tips at the same point", "Jedno serwo, obie końcówki w tym samym punkcie"),
                ("two_pens.jpg", "Two pens in one plot", "Dwa pisaki na jednym rysunku", "White first, then the second colour", "Najpierw biały, potem drugi kolor"),
                ("power.jpg", "Cable 1: 12 V", "Kabel 1: 12 V", "Two WAGO connectors split + and −", "Dwie złączki WAGO rozdzielają + i −"),
                ("motor_x.jpg", "Cable 2: left motor to X", "Kabel 2: lewy silnik do X", "Black, green, red, blue from the top", "Od góry: czarny, zielony, czerwony, niebieski"),
                ("motor_y.jpg", "Cable 3: right motor to Y", "Kabel 3: prawy silnik do Y", "Same order", "Ta sama kolejność"),
                ("servo.jpg", "Cable 4: servo", "Kabel 4: serwo", "5 V from the converter, signal on Z+", "5 V z przetwornicy, sygnał na Z+"),
                ("dock.jpg", "Index dock", "Dok bazowania", "The same start point every time", "Zawsze ten sam punkt startu"),
                ("layout.svg", "Board sizes", "Wymiary płyty", "All positions in millimetres", "Wszystkie pozycje w milimetrach"),
                ("detail_preview.png", "White-ink test sheet", "Arkusz testowy białego tuszu", "04_detail.svg", "04_detail.svg"),
            )
        ],
        "pinout": [
            ["Left motor", "D2 step, D5 direction", "X", "M0 + M1 on, M2 off. Vref 1.05 V. Black, green, red, blue on pins 1–4", "Lewy silnik", "M0 + M1 założone, M2 pusta. Vref 1,05 V. Czarny, zielony, czerwony, niebieski na pinach 1–4"],
            ["Right motor", "D3 step, D6 direction", "Y", "Same order. If it runs backwards change $3, not the wires", "Prawy silnik", "Ta sama kolejność. Gdy kręci się odwrotnie, zmień $3, nie przewody"],
            ["Motor enable", "D8", "EN", "$1=255 keeps the motors holding the carriage", "Włączanie silników", "$1=255: silniki stale trzymają wózek"],
            ["Servo signal, orange", "D11", "Z+ signal", "Check that the pin beeps to D11. M3 S136 both up, S72 pen 1, S199 pen 2", "Sygnał serwa, pomarańczowy", "Sprawdź przejście pinu do D11. M3 S136 oba w górze, S72 pisak 1, S199 pisak 2"],
            ["Servo power, red and brown", "none", "LM2596S OUT+ / OUT−", "Set 5.00 V before connecting", "Zasilanie serwa, czerwony i brązowy", "Ustaw 5,00 V przed podłączeniem"],
            ["12 V", "none", "12–36 V terminal and LM2596S IN", "Through two WAGO connectors. Plug in last", "Zasilanie 12 V", "Przez dwie złączki WAGO. Podłącz na końcu"],
        ],
        "v2Upgrade": comparison,
        "slides": slides,
    }
