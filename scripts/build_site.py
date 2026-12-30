#!/usr/bin/env python3
"""
Build pipeline for the A1-Plot CoreXY GitHub Pages static site:
  1. Reads verified repository sources (bom/bom.csv, cad/bambu_a1/plates_manifest.json,
     cad/stl/*.stl, firmware/*.yaml, firmware/gcode_tests/*.gcode).
  2. Writes bilingual (EN + simple PL) assets/plotter-data.js with connected action goals,
     interactive 2-plate Bambu .3mf manifest, realistic wiring harnesses, and expanded v2 breakdown.
  3. Assembles a clean self-contained deployment bundle in _site/ for GitHub Pages.
"""

from __future__ import annotations

import csv
import json
import math
import shutil
import struct
from pathlib import Path

from axidraw_a2_data import build_axidraw_a2_bundle
from polargraph_a2_data import build_polargraph_a2_bundle

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "_site"


def load_stl_stats(path: Path) -> dict:
    data = path.read_bytes()
    tris = []
    if len(data) >= 84 and 84 + struct.unpack_from("<I", data, 80)[0] * 50 == len(data):
        n = struct.unpack_from("<I", data, 80)[0]
        off = 84
        for _ in range(n):
            v = struct.unpack_from("<12fH", data, off)
            off += 50
            tris.append((v[3:6], v[6:9], v[9:12]))
    else:
        verts = []
        for line in data.decode("utf-8").splitlines():
            s = line.strip()
            if s.startswith("vertex "):
                p = s.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
                if len(verts) == 3:
                    tris.append(tuple(verts))
                    verts = []
    mn = [math.inf] * 3
    mx = [-math.inf] * 3
    vol6 = 0.0
    for v0, v1, v2 in tris:
        for v in (v0, v1, v2):
            for i in range(3):
                mn[i] = min(mn[i], v[i])
                mx[i] = max(mx[i], v[i])
        vol6 += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        )
    return {
        "tris": len(tris),
        "vol_cm3": round(vol6 / 6000.0, 2),
        "dx": round(mx[0] - mn[0], 1),
        "dy": round(mx[1] - mn[1], 1),
        "dz": round(mx[2] - mn[2], 1),
        "size_kb": round(path.stat().st_size / 1024.0, 1),
    }


def snippet(rel_path: str, max_lines: int = 70) -> str:
    lines = (ROOT / rel_path).read_text(encoding="utf-8").splitlines()
    out = "\n".join(lines[:max_lines])
    if len(lines) > max_lines:
        out += f"\n\n; ... ({len(lines) - max_lines} more lines — download full file below)"
    return out


BOM_PL = {
    "HW-01": ("Profil aluminiowy 2020 V-Slot (X / mostek)", "3× 600 mm cięcie 90°, srebrny anodowany", "Tworzy szeroką bazę A3/A2 oraz sztywny mostek osi X — baza całej ramy."),
    "HW-02": ("Profil aluminiowy 2020 V-Slot (Y — A3)", "2× 500 mm cięcie 90°, srebrny anodowany", "Daje 320 mm ruchu Y pod arkusz A3 + miejsce na przyszły dok pisaków."),
    "HW-03": ("Kółka POM V-Slot z łożyskami 625ZZ", "9 szt. Ø23,9 mm (3 na wózek)", "Zapewniają cichy i płynny ruch wózków bez luzów bocznych."),
    "HW-04": ("Tuleja mimośrodowa M5 (6 mm)", "3 szt. (1 na każdy wózek)", "Pozwala wyregulować docisk kółka do profilu, żeby pisak nie drżał."),
    "HW-05": ("Tuleja dystansowa aluminiowa M5 (6 mm)", "6 szt. do kółek stałych", "Ustawia wszystkie 9 kółek dokładnie w jednej płaszczyźnie rowka V-Slot."),
    "HW-06": ("Pasek zębaty GT2 6 mm (z zapasem pod A2)", "8 m ciągłego paska z włóknem szklanym", "Ten sam zakup wystarczy teraz na A3 i później po zmianie szyn na A2."),
    "HW-07": ("Koło napędowe GT2 20T (otwór 5 mm)", "2 szt. na wały silników NEMA 17", "Zamienia obrót silnika na dokładny ruch 40 mm na pełny obrót."),
    "HW-08": ("Rolka gładka GT2 (otwór 5 mm)", "6 szt. z łożyskiem i kołnierzem", "Prowadzi gładką stronę paska w narożnikach i na wózkach Y."),
    "HW-09": ("Rolka zębata GT2 20T (otwór 5 mm)", "4 szt. z łożyskiem", "Prowadzi ząbkowaną stronę paska bez zgniatania zębów i luzu."),
    "HW-10": ("Silnik krokowy NEMA 17 (17HS4401)", "2 szt. 1,5 A + kable 100 cm", "Napędza oba paski CoreXY — dzięki nim silniki stoją nieruchomo na rogach."),
    "HW-11": ("Płyta główna MKS DLC32 v2.1 (ESP32)", "GRBL / FluidNC, USB + Wi-Fi, 3 gniazda", "Mózg plotera: tłumaczy G-code na ruch i ma wolne gniazdo Z pod v3."),
    "HW-12": ("Sterownik TMC2209 v2.0 + radiator", "2 szt. (cicha praca StealthChop2)", "Steruje płynnie silnikami w 1/16 mikrokroku (rozdzielczość 0,0125 mm)."),
    "HW-13": ("Mikroserwo MG90S (metalowe tryby)", "1 szt. 5V PWM, 180°", "Lekko podnosi i opuszcza pisak za pomocą krzywki na wózku X."),
    "HW-14": ("Wałek liniowy hartowany Ø6 × 80 mm", "2 szt. szlifowane h6/g6", "Prowadzi pionowy ruch pisaka bez chybotania na boki."),
    "HW-15": ("Łożysko liniowe LM6UU (6×12×19 mm)", "2 szt. do suwaka Z", "Pozwala suwakowi Z płynnie opadać pod własnym ciężarem na papier."),
    "HW-16": ("Krańcówka KW11 (dźwignia, tryb NC)", "2 szt. (X-Min i Y-Min)", "Wyznacza stały punkt bazowy (0,0), żeby rysunki zawsze trafiały w kartkę."),
    "HW-17": ("Zasilacz sieciowy 240V → 12V 5A (60W)", "Zamknięty CE, wtyk PL CEE 7/16, 5,5/2,1 (+)", "Bezpieczne zasilanie z polskiego gniazdka bez gołych kabli 230V."),
    "HW-18": ("Zestaw śrub M5 i nakrętek młoteczkowych", "M5×10/16/25/35 + wpusty do 2020", "Łączy profile, koła V-Slot, rolki i obudowę elektroniki."),
    "HW-19": ("Zestaw śrub M3 i M2,5 + nakrętki", "DIN 912 + nakrętki sześciokątne", "Mocuje silniki, serwo, zaciski wałków, pokrętło pisaka i pokrywę."),
    "HW-20": ("Magnesy neodymowe 6×3 mm (N35/N52)", "20 szt. niklowanych", "Trzymają wymienne uchwyty pisaków oraz pierwszy slot dokujący v2."),
    "HW-21": ("Przedłużacz serwa + przewody krańcówek + nóżki", "1× 100 cm JR + 2× 100 cm JST-XH 2-pin + gumki + opaski", "Sięga z tylnej obudowy aż do wózka X i stabilizuje ramę na stole."),
    "PR-01": ("Filament PETG 1,75 mm (zużycie z 3MF)", "653,4 g z pełnej szpuli 1 kg (Bambu PETG Basic)", "Wystarczy jedna szpula 1 kg na 2 ciasno upakowane płyty Bambu Lab A1."),
    "UP-01": ("Opcja v2: Profile 2020 V-Slot (800 mm)", "2 szt. zamiast szyn 500 mm", "Powiększa pole Y z A3 (320 mm) do pełnego A2 (620 mm)."),
    "UP-02": ("Opcja v2: Dodatkowe magnesy 6×3 mm", "12 szt. do 4-kolorowego doku", "Utrzymują zaparkowane pisaki na przedniej szynie podczas zmiany M6."),
    "UP-03": ("Opcja v2: Dodatkowe nakrętki M5 i śruby M3", "1 zestaw do 3 kolejnych slotów", "Przykręcają resztę gniazd dokujących do przedniego profilu 600 mm."),
}

BOM_GOAL_EN = {
    "HW-01": "Fixed 600 mm width → supports A3 now AND A2 later without re-buying rails.",
    "HW-02": "Sets v1 A3 travel depth (320 mm) → swap only these 2 cuts to reach A2.",
    "HW-03": "3 wheels per carriage × 3 carriages → smooth low-play rolling on 2020 V-Slot.",
    "HW-04": "Removes wheel wobble → unlocks sharp corners & repeatable circles.",
    "HW-05": "Centers wheels symmetrically in V-groove → prevents binding at frame ends.",
    "HW-06": "8 m roll covers A3 now + A2 later → no second belt purchase during upgrade.",
    "HW-07": "Locks onto NEMA 17 D-flats → gives exact 80.000 steps/mm motion scale.",
    "HW-08": "Guides flat belt backs cleanly without crushing GT2 teeth.",
    "HW-09": "Guides toothed belt inner sides without chatter or positioning backlash.",
    "HW-10": "Stationary CoreXY torque → keeps moving X-bridge ultra-light for crisp turns.",
    "HW-11": "Runs FluidNC GRBL 1.1 over USB/Wi-Fi + keeps Z socket free for v3 rotation.",
    "HW-12": "Silent 1/16 microstepping → 12.5 µm theoretical positioning per step.",
    "HW-13": "Lightweight metal-gear Z-lifter → lifts pen cleanly without heavy gantry mass.",
    "HW-14": "Rigid vertical rails → eliminates lateral pen flex when lines change direction.",
    "HW-15": "Low-friction linear bearings → smooth gravity-float pen pressure on paper.",
    "HW-16": "Repeatable NC homing switches → guarantees (0,0) aligns with paper corner every run.",
    "HW-17": "Safe CE Polish 240V→12V 5A brick → zero exposed mains terminals to wire.",
    "HW-18": "Primary structural fasteners → clamps frame corners, wheels, and front dock.",
    "HW-19": "Fine mechanical fasteners → holds motors, shaft clamps, thumbwheel & case lid.",
    "HW-20": "Quick-swap kinematic coupling → swap 90° and 55° holders in 1 second.",
    "HW-21": "Completes moving umbilical + frame grip → cables reach full X/Y travel safely.",
    "PR-01": "Single 1 kg spool covers both tight .3mf plates with ~345 g left for v2 tweaks.",
    "UP-01": "Swaps only Y-depth → turns A3 plotter into full A2 portrait (420×594 mm).",
    "UP-02": "Holds 3 additional docked pens firmly during automatic M6 pick/park moves.",
    "UP-03": "Bolts 3 extra passive dock slots onto the elevated front 600 mm rail.",
}

STL_META = [
    ("corner_motor_left.stl", "Rear-left NEMA 17 Motor A mount + foot + Y-Min switch ear", "Tylny-lewy narożnik silnika A + stopa + uchwyt krańcówki Y-Min", "corner_motor_mount.scad"),
    ("corner_motor_right.stl", "Rear-right NEMA 17 Motor B mount + foot", "Tylny-prawy narożnik silnika B + stopa", "corner_motor_mount.scad"),
    ("corner_idler_left.stl", "Front-left stacked dual-plane idler tower (14 mm slot)", "Przedni-lewy narożnik rolek GT2 (szczelina 14 mm na papier)", "corner_idler_tower.scad"),
    ("corner_idler_right.stl", "Front-right stacked dual-plane idler tower (14 mm slot)", "Przedni-prawy narożnik rolek GT2 (szczelina 14 mm na papier)", "corner_idler_tower.scad"),
    ("y_carriage_left.stl", "Left 3-wheel V-Slot carriage + X-bridge clamp + X-Min mount", "Lewy wózek Y (3 kółka) + mocowanie mostka X + krańcówka X-Min", "y_carriage.scad"),
    ("y_carriage_right.stl", "Right 3-wheel V-Slot carriage + X-bridge clamp + turning idlers", "Prawy wózek Y (3 kółka) + mocowanie mostka X + rolki zwrotne", "y_carriage.scad"),
    ("x_carriage.stl", "3-wheel X-carriage, M3 belt tensioners, shaft clamps & MG90S mount", "Wózek X: 3 kółka, napinacze pasków, zaciski wałków i gniazdo serwa", "x_carriage.scad"),
    ("z_slider_kinematic.stl", "Moving LM6UU slider, cam follower pin & magnetic dovetail", "Ruchomy suwak Z (LM6UU), popychacz krzywki i gniazdo magnetyczne", "z_slider_kinematic.scad"),
    ("servo_lift_cam.stl", "Iteratable involute Z-cam with 2 mm gravity-float deadband", "Wymienna krzywka podnoszenia serwa (2 mm luzu grawitacyjnego)", "servo_lift_cam.scad"),
    ("toolhead_pen_vertical.stl", "90° self-centering V-prism pen collet (6–20 mm diameters)", "Uchwyt pionowy 90° samocentrujący (pisaki 6–20 mm)", "toolhead_pen_vertical.scad"),
    ("pen_clamp_thumbwheel.stl", "Knurled tool-free M3 thumbwheel knob for pen collet", "Pokrętło radełkowane M3 do dokręcania pisaka bez klucza", "toolhead_pen_vertical.scad"),
    ("toolhead_pen_angled_45_60.stl", "55°/45° calligraphy & brush adapter w/ 15° azimuth ticks", "Uchwyt skośny 55°/45° do kaligrafii (podziałka co 15°)", "toolhead_pen_angled.scad"),
    ("pen_height_jig.stl", "Benchtop 14.0 mm pen-tip stick-out datum stand", "Przymiar stołowy ustawiający dokładnie 14,0 mm wysuwu pisaka", "pen_height_jig.scad"),
    ("v2_pen_dock_slot_poc.stl", "v2 POC passive magnetic dock fork for front 2020 rail", "Gniazdo dokujące v2 (1. testowy slot na przednią szynę 2020)", "v2_pen_dock_slot.scad"),
    ("v2_pen_collar_puck.stl", "Standardized pen collar puck mating with front dock fork", "Kołnierz mocujący pisak w doku magnetycznym v2", "v2_pen_dock_slot.scad"),
    ("electronics_case_base.stl", "MKS DLC32 v2.1 enclosure base (102×82 mm M3 pattern)", "Dolna część obudowy MKS DLC32 v2.1 (uchwyty pod szynę 2020)", "electronics_case.scad"),
    ("electronics_case_lid.stl", "Louvered passive-cooled lid with M3 countersunk corners", "Wentylowana pokrywa obudowy elektroniki (śruby M3)", "electronics_case.scad"),
    ("paper_corner_guide.stl", "Low-profile 3.5 mm surface paper L-guide (4× packed)", "Niski ogranicznik rogu kartki 3,5 mm (4 szt. w projekcie 3MF)", "paper_corner_guide.scad"),
]


def build_data_bundle() -> dict:
    manifest = json.loads((ROOT / "cad/bambu_a1/plates_manifest.json").read_text(encoding="utf-8"))
    # Map STL filename -> plate label
    stl_to_plate = {}
    for p in manifest["plates"]:
        for part in p["parts"]:
            stl_to_plate[part["stl"]] = f"Plate {p['plate']}"

    bom_rows = []
    with (ROOT / "bom/bom.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            pid = r["part_id"]
            n_pl, s_pl, g_pl = BOM_PL[pid]
            bom_rows.append({
                "id": pid,
                "category": r["category"],
                "tag": r["lifecycle_tag"],
                "name": r["item_name"],
                "namePl": n_pl,
                "spec": r["specification"],
                "specPl": s_pl,
                "goal": BOM_GOAL_EN[pid],
                "goalPl": g_pl,
                "qty": float(r["qty"]),
                "unit": r["unit"],
                "unitPln": float(r["est_unit_pln"]),
                "totalPln": float(r["est_total_pln"]),
                "query": r["polish_search_query"],
                "vendors": r["recommended_vendors"],
            })

    stls = []
    for fn, d_en, d_pl, scad in STL_META:
        st = load_stl_stats(ROOT / "cad/stl" / fn)
        stls.append({
            "id": fn.replace(".stl", ""),
            "filename": fn,
            "file": f"cad/stl/{fn}",
            "scad": f"cad/parts/{scad}",
            "plate": stl_to_plate.get(fn, "Plate 1"),
            "desc": d_en,
            "descPl": d_pl,
            **st,
        })

    firmware_files = [
        {"id": "cfg-a3", "label": "fluidnc_config_a3.yaml", "file": "firmware/fluidnc_config_a3.yaml",
         "desc": "Production A3 POC config (440×320 mm, CoreXY, 80 steps/mm, rc_servo Z, M6 dock macros).",
         "descPl": "Gotowy plik startowy dla A3 (440×320 mm, CoreXY, 80 kroków/mm, serwo Z, szablony makr M6).",
         "content": (ROOT / "firmware/fluidnc_config_a3.yaml").read_text(encoding="utf-8")},
        {"id": "cfg-a2", "label": "fluidnc_config_a2_upgrade.yaml", "file": "firmware/fluidnc_config_a2_upgrade.yaml",
         "desc": "Drop-in A2 expansion config (440×620 mm Y travel) for 800 mm Y-rails.",
         "descPl": "Konfiguracja po rozbudowie do A2 (440×620 mm ruchu Y dla szyn 800 mm).",
         "content": (ROOT / "firmware/fluidnc_config_a2_upgrade.yaml").read_text(encoding="utf-8")},
        {"id": "g1", "label": "01_homing_and_z_servo_sweep.gcode", "file": "firmware/gcode_tests/01_homing_and_z_servo_sweep.gcode",
         "desc": "Safe mid-air first-run test (no pen): homing, 3× Z-cam sweeps, A3 perimeter.",
         "descPl": "Bezpieczny pierwszy test w powietrzu (bez pisaka): bazowanie, 3 ruchy serwa Z i obrys A3.",
         "content": (ROOT / "firmware/gcode_tests/01_homing_and_z_servo_sweep.gcode").read_text(encoding="utf-8")},
        {"id": "g2", "label": "02_calibration_square_100mm.gcode", "file": "firmware/gcode_tests/02_calibration_square_100mm.gcode",
         "desc": "100.00 mm square, 141.42 mm diagonals, 10 mm ticks & 50 mm roundness circle.",
         "descPl": "Kwadrat 100,00 mm, przekątne 141,42 mm, podziałki co 10 mm i okrąg 50 mm do pomiaru.",
         "content": snippet("firmware/gcode_tests/02_calibration_square_100mm.gcode", 70)},
        {"id": "g3", "label": "03_precision_repeatability_target.gcode", "file": "firmware/gcode_tests/03_precision_repeatability_target.gcode",
         "desc": "Double-traced concentric circles, 0.5 mm hatch & 8-ray center closure check.",
         "descPl": "Podwójnie rysowane okręgi, kreskowanie co 0,5 mm i gwiazda — wykrywa luz pasków lub kółek.",
         "content": snippet("firmware/gcode_tests/03_precision_repeatability_target.gcode", 55)},
        {"id": "g4", "label": "04_poc_a3_showcase_plot.gcode", "file": "firmware/gcode_tests/04_poc_a3_showcase_plot.gcode",
         "desc": "Full-sheet A3 geometric rosette & architectural border (X=25..415, Y=30..295).",
         "descPl": "Pokazowy rysunek na cały arkusz A3: ramka architektoniczna i rozeta harmoniczna.",
         "content": snippet("firmware/gcode_tests/04_poc_a3_showcase_plot.gcode", 55)},
    ]

    wiring_harnesses = [
        {
            "id": "W1", "checkId": "wire_W1", "shortLabel": "W1 Power", "shortLabelPl": "W1 Zasilanie",
            "title": "W1 · 240V Polish Mains → Sealed 12V 5A Brick → MKS DLC32 DC IN",
            "titlePl": "W1 · Gniazdko 240V PL → Zamknięty zasilacz 12V 5A → DC IN",
            "connectorSpec": "CEE 7/16 Europlug → IEC C7 Brick → 5.5×2.1 mm Barrel (Center +)",
            "connectorSpecPl": "Wtyczka PL CEE 7/16 → Zasilacz CE → Wtyk baryłkowy 5,5×2,1 mm (+ w środku)",
            "lengthA3": "120 cm AC + 120 cm DC", "lengthA2": "120 cm AC + 120 cm DC",
            "route3dDesc": "Brick rests flat beside rear-left corner; 12V barrel cable enters right/rear DC IN jack of the rear-rail MKS DLC32 enclosure.",
            "route3dDescPl": "Zasilacz leży na stole obok tylnego-lewego rogu. Przewód 12V idzie bezpiecznie prosto do gniazda DC IN w tylnej obudowie.",
            "shoppingNote": "Included with HW-17 (sealed CE 12V 5A 60W adapter).",
            "shoppingNotePl": "W zestawie z HW-17 — nie kupujesz osobnego kabla ani gołego zasilacza.",
            "safetyTip": "Never open the brick or unplug TMC2209/motors while 12V is connected.",
            "safetyTipPl": "Zawsze odłączaj wtyk 12V zanim włożysz lub wyjmiesz sterowniki TMC2209 lub kable silników.",
            "wires": [
                {"code": "W1-AC-L", "colorName": "Brown", "colorNamePl": "Brązowy", "colorHex": "#b45309", "gauge": "0.75 mm²", "signal": "230–240V AC Live (L)", "signalPl": "Faza 230–240V AC (L)", "fromPin": "CEE 7/16 Pin L", "toPin": "Brick IEC C7 L"},
                {"code": "W1-AC-N", "colorName": "Blue", "colorNamePl": "Niebieski", "colorHex": "#2563eb", "gauge": "0.75 mm²", "signal": "230–240V AC Neutral (N)", "signalPl": "Neutralny 230–240V AC (N)", "fromPin": "CEE 7/16 Pin N", "toPin": "Brick IEC C7 N"},
                {"code": "W1-DC+", "colorName": "Red", "colorNamePl": "Czerwony", "colorHex": "#dc2626", "gauge": "18 AWG", "signal": "+12V DC Power (5A max)", "signalPl": "+12V DC zasilanie główne", "fromPin": "Brick +12V (Center +)", "toPin": "DLC32 DC IN (+)"},
                {"code": "W1-DC-", "colorName": "Black", "colorNamePl": "Czarny", "colorHex": "#334155", "gauge": "18 AWG", "signal": "DC Ground (0V)", "signalPl": "Masa DC (0V)", "fromPin": "Brick GND (Sleeve)", "toPin": "DLC32 DC IN (−)"},
            ],
        },
        {
            "id": "W2", "checkId": "wire_W2", "shortLabel": "W2 USB", "shortLabelPl": "W2 USB",
            "title": "W2 · Host PC / Laptop ↔ MKS DLC32 USB (CH340 Serial)",
            "titlePl": "W2 · Komputer / Laptop ↔ MKS DLC32 USB (wgrywanie i sterowanie)",
            "connectorSpec": "USB-A/C (Host) ↔ USB-C / Type-B (MKS DLC32 v2.1)",
            "connectorSpecPl": "USB-A/C (komputer) ↔ gniazdo USB płyty MKS DLC32",
            "lengthA3": "150 cm data cable", "lengthA2": "150 cm data cable",
            "route3dDesc": "Exits right side portal of rear electronics enclosure toward laptop (needed for initial FluidNC flash; afterwards Wi-Fi WebUI works wirelessly).",
            "route3dDescPl": "Wychodzi z prawego boku tylnej obudowy do komputera. Potrzebny do wgrania FluidNC; potem możesz wysyłać rysunki przez Wi-Fi.",
            "shoppingNote": "Use a true data USB cable (not charge-only). Usually ships with HW-11.",
            "shoppingNotePl": "Użyj kabla do transmisji danych (nie samego ładowania) — często jest w pudełku z HW-11.",
            "safetyTip": "Unplug USB before adjusting Vref trimpots on grounded metal laptops.",
            "safetyTipPl": "Odłącz USB podczas regulacji Vref, jeśli laptop ma metalową obudowę podłączoną do uziemienia.",
            "wires": [
                {"code": "W2-VBUS", "colorName": "Red", "colorNamePl": "Czerwony", "colorHex": "#dc2626", "gauge": "24 AWG", "signal": "USB +5V VBUS", "signalPl": "+5V zasilanie logiki USB", "fromPin": "Host USB Pin 1", "toPin": "DLC32 USB VBUS"},
                {"code": "W2-DM", "colorName": "White", "colorNamePl": "Biały", "colorHex": "#cbd5e1", "gauge": "28 AWG", "signal": "USB Data− (D−)", "signalPl": "Dane USB D−", "fromPin": "Host USB Pin 2", "toPin": "CH340 UD−"},
                {"code": "W2-DP", "colorName": "Green", "colorNamePl": "Zielony", "colorHex": "#16a34a", "gauge": "28 AWG", "signal": "USB Data+ (D+)", "signalPl": "Dane USB D+", "fromPin": "Host USB Pin 3", "toPin": "CH340 UD+"},
                {"code": "W2-GND", "colorName": "Black", "colorNamePl": "Czarny", "colorHex": "#334155", "gauge": "24 AWG", "signal": "USB GND + Shield", "signalPl": "Masa i ekran USB", "fromPin": "Host USB Pin 4", "toPin": "DLC32 USB GND"},
            ],
        },
        {
            "id": "U1_U2", "checkId": "wire_U1_U2", "shortLabel": "U1/U2 TMC", "shortLabelPl": "U1/U2 TMC",
            "title": "U1_U2 · On-PCB Microstep Jumpers & 2× TMC2209 v2.0 Drivers",
            "titlePl": "U1_U2 · Zworki mikrokroku i 2× sterowniki TMC2209 na płycie",
            "connectorSpec": "2.54 mm Shunts + 2× SilentStepStick Sockets (Z Empty for v3)",
            "connectorSpecPl": "Zworki 2,54 mm + 2 gniazda X i Y (gniazdo Z puste pod v3)",
            "lengthA3": "On-PCB stack", "lengthA2": "On-PCB stack",
            "route3dDesc": "Gold MS1/MS2 shunts plug underneath sockets X & Y; TMC2209 modules seat vertically with blue heatsinks up and EN pin facing top-left.",
            "route3dDescPl": "Zworki MS1/MS2 siedzisz pod gniazdami X i Y. Sterowniki wkładasz radiatorami do góry, pinem EN w lewy górny róg.",
            "shoppingNote": "Included with HW-11 & HW-12.",
            "shoppingNotePl": "W zestawie z HW-11 i HW-12 (radiatory przyklej przed startem).",
            "safetyTip": "Reversed TMC2209 insertion destroys the driver immediately! Check EN silkscreen twice.",
            "safetyTipPl": "Odwrotne włożenie TMC2209 spali układ w sekundę — sprawdź napis EN na płytce i sterowniku.",
            "wires": [
                {"code": "JMP-X", "colorName": "Gold", "colorNamePl": "Złoty", "colorHex": "#eab308", "gauge": "Shunt", "signal": "X 1/16 microstep (80 steps/mm)", "signalPl": "Mikrokrok X 1/16 (80 kroków/mm)", "fromPin": "MS1=ON · MS2=ON", "toPin": "MS3=OFF (open)"},
                {"code": "JMP-Y", "colorName": "Gold", "colorNamePl": "Złoty", "colorHex": "#eab308", "gauge": "Shunt", "signal": "Y 1/16 microstep (80 steps/mm)", "signalPl": "Mikrokrok Y 1/16 (80 kroków/mm)", "fromPin": "MS1=ON · MS2=ON", "toPin": "MS3=OFF (open)"},
                {"code": "U-X", "colorName": "Blue", "colorNamePl": "Niebieski", "colorHex": "#2563eb", "gauge": "Module", "signal": "Motor A Driver (Vref=0.85 V / 0.95 A)", "signalPl": "Napęd silnika A (0,85 V / 0,95 A)", "fromPin": "i2so.1 / i2so.2", "toPin": "Socket X (EN top-left)"},
                {"code": "U-Y", "colorName": "Indigo", "colorNamePl": "Indygo", "colorHex": "#4f46e5", "gauge": "Module", "signal": "Motor B Driver (Vref=0.85 V / 0.95 A)", "signalPl": "Napęd silnika B (0,85 V / 0,95 A)", "fromPin": "i2so.5 / i2so.6", "toPin": "Socket Y (EN top-left)"},
                {"code": "U-Z", "colorName": "Slate", "colorNamePl": "Szary", "colorHex": "#94a3b8", "gauge": "Spare", "signal": "EMPTY — Reserved for v3 rotary axis", "signalPl": "PUSTE — rezerwa pod v3 (obrót pisaka)", "fromPin": "i2so.3 / i2so.4", "toPin": "Socket Z (open)"},
            ],
        },
        {
            "id": "W4", "checkId": "wire_W4", "shortLabel": "W4 Motor A", "shortLabelPl": "W4 Silnik A",
            "title": "W4 · CoreXY Motor A (Rear-Left NEMA 17) ↔ MKS DLC32 J-X",
            "titlePl": "W4 · Silnik CoreXY A (tylny-lewy) ↔ gniazdo J-X",
            "connectorSpec": "6-pin JST-PH 2.0 mm (Motor) ↔ 4-pin JST-XH 2.54 mm (J-X)",
            "connectorSpecPl": "6-pin JST-PH (silnik) ↔ 4-pin JST-XH (płyta J-X)",
            "lengthA3": "100 cm stock (45 cm min)", "lengthA2": "100 cm stock (45 cm min)",
            "route3dDesc": "Exits rear-left corner inward, sits tucked inside the left-rear 2020 V-Slot groove under 2 zip-tie clips into the enclosure cable notch.",
            "route3dDescPl": "Wychodzi z tylnego-lewego rogu, leży w rowku profilu 2020 pod opaskami i wchodzi prosto do tylnej obudowy.",
            "shoppingNote": "Included with HW-10 (17HS4401 ships with 100 cm detachable cable).",
            "shoppingNotePl": "W zestawie z silnikiem HW-10 — długość z dużym zapasem.",
            "safetyTip": "Verify coil pairs with multimeter (~1.8–2.5 Ω) before plugging in.",
            "safetyTipPl": "Sprawdź pary cewek multimetrem (ok. 1,8–2,5 Ω), żeby nie ufać samym kolorom kabli.",
            "wires": [
                {"code": "W4-1", "colorName": "Blue", "colorNamePl": "Niebieski", "colorHex": "#2563eb", "gauge": "22 AWG", "signal": "Coil 2B (B−)", "signalPl": "Cewka B− (2B)", "fromPin": "NEMA 17 #A P1", "toPin": "J-X Pin 1 [2B]"},
                {"code": "W4-2", "colorName": "Red", "colorNamePl": "Czerwony", "colorHex": "#dc2626", "gauge": "22 AWG", "signal": "Coil 2A (B+)", "signalPl": "Cewka B+ (2A)", "fromPin": "NEMA 17 #A P4", "toPin": "J-X Pin 2 [2A]"},
                {"code": "W4-3", "colorName": "Green", "colorNamePl": "Zielony", "colorHex": "#16a34a", "gauge": "22 AWG", "signal": "Coil 1A (A−)", "signalPl": "Cewka A− (1A)", "fromPin": "NEMA 17 #A P3", "toPin": "J-X Pin 3 [1A]"},
                {"code": "W4-4", "colorName": "Black", "colorNamePl": "Czarny", "colorHex": "#334155", "gauge": "22 AWG", "signal": "Coil 1B (A+)", "signalPl": "Cewka A+ (1B)", "fromPin": "NEMA 17 #A P6", "toPin": "J-X Pin 4 [1B]"},
            ],
        },
        {
            "id": "W5", "checkId": "wire_W5", "shortLabel": "W5 Motor B", "shortLabelPl": "W5 Silnik B",
            "title": "W5 · CoreXY Motor B (Rear-Right NEMA 17) ↔ MKS DLC32 J-Y",
            "titlePl": "W5 · Silnik CoreXY B (tylny-prawy) ↔ gniazdo J-Y",
            "connectorSpec": "6-pin JST-PH 2.0 mm (Motor) ↔ 4-pin JST-XH 2.54 mm (J-Y)",
            "connectorSpecPl": "6-pin JST-PH (silnik) ↔ 4-pin JST-XH (płyta J-Y)",
            "lengthA3": "100 cm stock (65 cm min)", "lengthA2": "100 cm stock (65 cm min)",
            "route3dDesc": "Runs flat inside the stationary rear 600 mm 2020 V-Slot groove from rear-right corner to the enclosure cable portal (3 retention clips).",
            "route3dDescPl": "Biegnie w rowku tylnej nieruchomej szyny 600 mm od prawego rogu aż do obudowy elektroniki (przypięty 3 opaskami).",
            "shoppingNote": "Included with HW-10. Tuck slack neatly inside rear V-slot.",
            "shoppingNotePl": "W zestawie z silnikiem HW-10 — nadmiar schowaj w rowku tylnej szyny.",
            "safetyTip": "If X/Y moves diagonally on first jog, swap J-X & J-Y or flip YAML direction_pin.",
            "safetyTipPl": "Jeśli przy pierwszym ruchu wózek jedzie na skos, zamień wtyczki J-X z J-Y lub kierunek w pliku YAML.",
            "wires": [
                {"code": "W5-1", "colorName": "Blue", "colorNamePl": "Niebieski", "colorHex": "#2563eb", "gauge": "22 AWG", "signal": "Coil 2B (B−)", "signalPl": "Cewka B− (2B)", "fromPin": "NEMA 17 #B P1", "toPin": "J-Y Pin 1 [2B]"},
                {"code": "W5-2", "colorName": "Red", "colorNamePl": "Czerwony", "colorHex": "#dc2626", "gauge": "22 AWG", "signal": "Coil 2A (B+)", "signalPl": "Cewka B+ (2A)", "fromPin": "NEMA 17 #B P4", "toPin": "J-Y Pin 2 [2A]"},
                {"code": "W5-3", "colorName": "Green", "colorNamePl": "Zielony", "colorHex": "#16a34a", "gauge": "22 AWG", "signal": "Coil 1A (A−)", "signalPl": "Cewka A− (1A)", "fromPin": "NEMA 17 #B P3", "toPin": "J-Y Pin 3 [1A]"},
                {"code": "W5-4", "colorName": "Black", "colorNamePl": "Czarny", "colorHex": "#334155", "gauge": "22 AWG", "signal": "Coil 1B (A+)", "signalPl": "Cewka A+ (1B)", "fromPin": "NEMA 17 #B P6", "toPin": "J-Y Pin 4 [1B]"},
            ],
        },
        {
            "id": "W6", "checkId": "wire_W6", "shortLabel": "W6 Servo", "shortLabelPl": "W6 Serwo Z",
            "title": "W6 · MG90S Z-Lifter Servo Umbilical ↔ MKS DLC32 Probe/Servo",
            "titlePl": "W6 · Ruchomy przewód serwa MG90S ↔ Probe/Servo (+5V/GND/GPIO22)",
            "connectorSpec": "3-pin JR Female → +100 cm JR Ext → 3× 1-pin Dupont",
            "connectorSpecPl": "Wtyk JR 3-pin → przedłużacz 100 cm (HW-21) → 3× Dupont",
            "lengthA3": "125 cm (25 + 100 cm ext)", "lengthA2": "155 cm (25 + 130 cm ext)",
            "route3dDesc": "Dual-arch overhead umbilical: exits MG90S on X-carriage → catenary arch above X-bridge → zip-tie strain-relief on left Y-carriage → catenary arch along left Y-rail → rear case.",
            "route3dDescPl": "Podwójny łuk nad ramą: z serwa na wózku X łukiem nad mostkiem do opaski na lewym wózku Y, potem drugim łukiem wzdłuż lewej szyny do tylnej obudowy.",
            "shoppingNote": "BUY 1× 100 cm JR servo extension in HW-21 (130 cm for A2).",
            "shoppingNotePl": "Koniecznie kup przedłużacz JR 100 cm z HW-21 (krótki kabel z serwa ma tylko 25 cm!).",
            "safetyTip": "Verify S / +5V / GND pin order on PCB silkscreen before powering on.",
            "safetyTipPl": "Zawsze sprawdź kolejność pinów S / +5V / GND na płytce, bo niektóre klony DLC32 ją odwracają.",
            "wires": [
                {"code": "W6-1", "colorName": "Orange", "colorNamePl": "Pomarańczowy", "colorHex": "#ea580c", "gauge": "24 AWG", "signal": "PWM 50 Hz (1000–1950 µs)", "signalPl": "Sygnał PWM 50 Hz (góra/dół)", "fromPin": "MG90S Orange (SIG)", "toPin": "Probe S [GPIO22]"},
                {"code": "W6-2", "colorName": "Red", "colorNamePl": "Czerwony", "colorHex": "#dc2626", "gauge": "24 AWG", "signal": "+5V Regulated Supply", "signalPl": "Zasilanie +5V DC", "fromPin": "MG90S Red (Vcc)", "toPin": "Probe + [+5V]"},
                {"code": "W6-3", "colorName": "Brown", "colorNamePl": "Brązowy", "colorHex": "#78350f", "gauge": "24 AWG", "signal": "Ground (0V)", "signalPl": "Masa (0V)", "fromPin": "MG90S Brown (GND)", "toPin": "Probe − [GND]"},
            ],
        },
        {
            "id": "W7", "checkId": "wire_W7", "shortLabel": "W7 X-Min", "shortLabelPl": "W7 X-Min",
            "title": "W7 · X-Min Homing Microswitch (Left Y-Carriage) ↔ X- Header",
            "titlePl": "W7 · Krańcówka X-Min (lewy wózek Y) ↔ gniazdo X-",
            "connectorSpec": "KW11 NC/COM (NO insulated) ↔ 3-pin JST-XH (V pin EMPTY!)",
            "connectorSpecPl": "KW11 styki NC i COM (NO wolny) ↔ JST-XH 3-pin (środkowy V PUSTY!)",
            "lengthA3": "90 cm twisted pair", "lengthA2": "120 cm twisted pair",
            "route3dDesc": "Bundled tightly inside the left-side umbilical loop right beside W6 from left Y-carriage back to rear-left corner clip and into header X-.",
            "route3dDescPl": "Związany opaskami razem z kablem serwa W6 — porusza się jednym płynnym łukiem nad lewą szyną Y do obudowy.",
            "shoppingNote": "Extend short KW11 lead using 100 cm 2-pin JST-XH cable from HW-21.",
            "shoppingNotePl": "Przedłuż krótki przewód krańcówki kablem 100 cm JST-XH z HW-21.",
            "safetyTip": "LEAVE MIDDLE V (+5V) PIN EMPTY! Connecting +5V to NC/COM shorts the 5V rail.",
            "safetyTipPl": "ŚRODKOWY PIN V (+5V) MUSI BYĆ PUSTY — inaczej zwarcie spali regulator 5V.",
            "wires": [
                {"code": "W7-1", "colorName": "White", "colorNamePl": "Biały", "colorHex": "#e2e8f0", "gauge": "24 AWG", "signal": "X-Min Limit (NC fail-safe)", "signalPl": "Sygnał X-Min (NC bezpieczny)", "fromPin": "KW11 #X NC", "toPin": "X- Pin S [GPIO36]"},
                {"code": "W7-2", "colorName": "Black", "colorNamePl": "Czarny", "colorHex": "#334155", "gauge": "24 AWG", "signal": "Limit Ground", "signalPl": "Masa krańcówki", "fromPin": "KW11 #X COM", "toPin": "X- Pin G [GND]"},
            ],
        },
        {
            "id": "W8", "checkId": "wire_W8", "shortLabel": "W8 Y-Min", "shortLabelPl": "W8 Y-Min",
            "title": "W8 · Y-Min Homing Microswitch (Rear-Left Corner) ↔ Y- Header",
            "titlePl": "W8 · Krańcówka Y-Min (tylny-lewy róg) ↔ gniazdo Y-",
            "connectorSpec": "KW11 NC/COM (NO insulated) ↔ 3-pin JST-XH (V pin EMPTY!)",
            "connectorSpecPl": "KW11 styki NC i COM (NO wolny) ↔ JST-XH 3-pin (środkowy V PUSTY!)",
            "lengthA3": "50 cm stationary", "lengthA2": "50 cm stationary",
            "route3dDesc": "Stationary pair tucked inside rear 600 mm 2020 groove from rear-left motor mount inboard ear directly to header Y-.",
            "route3dDescPl": "Leży nieruchomo w rowku tylnego profilu 600 mm razem z kablem silnika A prosto do gniazda Y-.",
            "shoppingNote": "Use 2nd 100 cm 2-pin JST-XH lead from HW-21 (trim excess to 50 cm).",
            "shoppingNotePl": "Użyj drugiego przewodu JST-XH z HW-21 (nadmiar skróć do ok. 50 cm).",
            "safetyTip": "Keep middle V (+5V) pin EMPTY and sleeve the unused NO lug with heat-shrink.",
            "safetyTipPl": "Zostaw środkowy pin V pusty i zaizoluj wolną nóżkę NO koszulką termokurczliwą.",
            "wires": [
                {"code": "W8-1", "colorName": "Green", "colorNamePl": "Zielony", "colorHex": "#16a34a", "gauge": "24 AWG", "signal": "Y-Min Limit (NC fail-safe)", "signalPl": "Sygnał Y-Min (NC bezpieczny)", "fromPin": "KW11 #Y NC", "toPin": "Y- Pin S [GPIO35]"},
                {"code": "W8-2", "colorName": "Black", "colorNamePl": "Czarny", "colorHex": "#334155", "gauge": "24 AWG", "signal": "Limit Ground", "signalPl": "Masa krańcówki", "fromPin": "KW11 #Y COM", "toPin": "Y- Pin G [GND]"},
            ],
        },
    ]

    slides = [
        {
            "id": "step-1", "animKey": "step-1",
            "short": "Safety", "shortPl": "Start",
            "phase": "Preparation", "phasePl": "Przygotowanie",
            "time": "15 min", "timePl": "15 min",
            "title": "Workspace, 240V Safety & Required Hand Tools",
            "titlePl": "Stanowisko, bezpieczeństwo 240V i proste narzędzia",
            "summary": "Clear a flat surface larger than 700 × 650 mm and gather basic tools before ordering or printing. This plotter keeps every bought part unchanged forever — only cheap 3D-printed modules iterate in future versions.",
            "summaryPl": "Przygotuj płaski stół (min. 700 × 650 mm) i podstawowe narzędzia. Wszystkie kupowane części zostają z Tobą na stałe — w kolejnych wersjach możesz zmieniać tylko tanie wydruki 3D.",
            "stepGoal": "Sets up a safe, flat work area and tools so frame squaring and electrical checks later are fast and accurate.",
            "stepGoalPl": "Przygotowuje płaską bazę i narzędzia — dzięki temu w krokach 5–9 bez problemu ustawisz kąty proste i sprawdzisz napięcia.",
            "image": "docs/images/poc_assembly_a3_iso.png",
            "caption": "A1-Plot CoreXY v1 — 600 × 540 mm desk footprint with 14 mm front paper pass-through slot.",
            "captionPl": "A1-Plot CoreXY v1 — zajmuje 600 × 540 mm na stole; pod przednią szyną zostaje 14 mm luzu na duży papier.",
            "callout": {"type": "danger", "title": "240V Polish Grid Safety", "text": "Use ONLY a sealed CE 100–240V AC (CEE 7/16 Europlug) → 12V DC 5A (60W) desktop brick with center-positive 5.5×2.1 mm plug. Zero exposed 230V wiring.",
                        "titlePl": "Bezpieczeństwo 240V (polskie gniazdko)", "textPl": "Używaj WYŁĄCZNIE zamkniętego zasilacza CE 230–240V → 12V DC 5A (wtyk 5,5×2,1 mm, plus w środku). Zero gołych kabli 230V."},
            "animPhases": [
                {"en": "1/3 · Clear flat 700 × 650 mm desk zone (zero bow)", "pl": "1/3 · Płaska strefa robocza 700 × 650 mm bez przechyłu"},
                {"en": "2/3 · Place sealed 12V 5A brick outside frame edge", "pl": "2/3 · Zamknięty zasilacz 12V 5A stawiamy z boku poza ramą"},
                {"en": "3/3 · Slide A3 paper through 14 mm front clearance slot", "pl": "3/3 · Arkusz A3 wchodzi swobodnie pod przednią szyną (14 mm luzu)"},
            ],
            "downloads": [{"label": "USER_MANUAL.md", "file": "docs/USER_MANUAL.md"}, {"label": "README.md", "file": "README.md"}],
            "items": [
                {"id": "prep_surface", "title": "Clear a flat, rigid surface (≥ 700 × 650 mm)", "sub": "An uneven desk twists the lightweight 2020 frame.", "goal": "Unlocks accurate frame squaring in Step 5.",
                 "titlePl": "Oczyść płaski, sztywny blat (min. 700 × 650 mm)", "subPl": "Krzywy stół wygnie lekką ramę aluminiową i pogorszy precyzję.", "goalPl": "Dzięki temu w kroku 5 łatwo złapiesz idealny kąt prosty ramy."},
                {"id": "prep_tools", "title": "Gather hex keys (M2.5 / M3 / M5 + 2.0 mm grub key) & 10 mm wrench", "sub": "10 mm wrench dials the eccentric V-wheel spacers.", "goal": "Used across mechanical Steps 5–8.",
                 "titlePl": "Przygotuj imbusy (M2,5 / M3 / M5 + 2 mm do kółek) i klucz 10 mm", "subPl": "Kluczem 10 mm wyregulujesz luz kółek na profilach.", "goalPl": "Tych samych narzędzi użyjesz w całym montażu (kroki 5–8)."},
                {"id": "prep_measure", "title": "Grab tape measure, digital calipers & multimeter", "sub": "Checks frame diagonals, coil pairs & Vref = 0.85 V DC.", "goal": "Guarantees square geometry (Step 5) and safe electronics (Step 9).",
                 "titlePl": "Przygotuj miarkę, suwmiarkę i multimetr", "subPl": "Potrzebne do przekątnych ramy, cewek silników i ustawienia Vref.", "goalPl": "Zapewnia idealnie równe kwadraty (krok 5) i bezpieczne uruchomienie (krok 9)."},
                {"id": "prep_safety", "title": "Confirm sealed CE 12V 5A brick (no exposed 240V terminals)", "sub": "Check CEE 7/16 Europlug and center-positive (+) marking.", "goal": "Keeps all DIY wiring at safe extra-low voltage ≤ 12V DC.",
                 "titlePl": "Sprawdź, że masz zamknięty zasilacz CE 12V 5A", "subPl": "Zwróć uwagę na polską wtyczkę i znak „+” w środku wtyku 5,5/2,1 mm.", "goalPl": "Cała elektronika, którą łączysz ręcznie, pracuje bezpiecznie na ≤ 12V DC."},
            ],
        },
        {
            "id": "step-2", "animKey": "step-2",
            "short": "Buy Frame", "shortPl": "Zakupy 1",
            "phase": "Shopping List (1/2)", "phasePl": "Zakupy — część 1",
            "time": "Order PL", "timePl": "Sklepy PL",
            "title": "What to Buy — Part 1: Frame, V-Wheels & Belt Drive",
            "titlePl": "Co kupić (1/2): Rama 2020 V-Slot, kółka i paski GT2",
            "summary": "Order the unchanging aluminum frame, V-wheels, spacers, pulleys, and an 8 m continuous GT2 belt roll (already long enough for a future A2 upgrade!). Checkboxes sync live with the Overview BOM.",
            "summaryPl": "Zamów stały szkielet plotera: profile 2020 V-Slot, kółka, rolki i 8 m paska GT2 (taki zapas starczy nawet później na format A2!). Zaznaczenia zapisują się same w przeglądarce.",
            "stepGoal": "Locks in the unchanging mechanical core once — you won't re-buy these parts when printing v2 upgrades or switching to A2.",
            "stepGoalPl": "Kupujesz raz solidny rdzeń mechaniczny — przy przyszłych ulepszeniach v2 (albo zmianie na A2) nie wyrzucasz żadnej z tych części.",
            "image": "docs/images/poc_assembly_top_corexy.png",
            "caption": "Top view: 3× 600 mm X/bridge rails, 2× 500 mm Y-rails, orthogonal CoreXY GT2 belt planes.",
            "captionPl": "Widok z góry: 3× szyny 600 mm (szerokość) + 2× szyny 500 mm (głębokość A3) i dwa poziomy pasków GT2.",
            "callout": {"type": "info", "title": "V-Slot Polska Cut Note (Copy into Order Comment)", "text": "Proszę o cięcie prostopadłe pod kątem 90° z dokładnością ±0.2 mm.",
                        "titlePl": "Notatka do zamówienia w V-Slot Polska (skopiuj)", "textPl": "Proszę o cięcie prostopadłe pod kątem 90° z dokładnością ±0.2 mm."},
            "copySnippet": {"label": "Copy V-Slot Polska Note", "labelPl": "Kopiuj notatkę do V-Slot PL", "text": "Proszę o cięcie prostopadłe pod kątem 90° z dokładnością ±0.2 mm."},
            "animPhases": [
                {"en": "1/3 · Unpack 3× 600 mm + 2× 500 mm 2020 V-Slot rails", "pl": "1/3 · Rozłóż 3× 600 mm i 2× 500 mm profile 2020 V-Slot"},
                {"en": "2/3 · Group 9× POM V-wheels, 3× eccentric & 6× solid spacers", "pl": "2/3 · Posegreguj 9 kółek V-Slot, 3 tuleje mimośrodowe i 6 zwykłych"},
                {"en": "3/3 · Preview how rails, pulleys & 8 m GT2 belt form the frame", "pl": "3/3 · Zobacz jak profile, rolki i pasek 8 m łączą się w gotową ramę"},
            ],
            "downloads": [{"label": "BOM_Poland.md", "file": "bom/BOM_Poland.md"}, {"label": "bom.csv", "file": "bom/bom.csv"}],
            "bomIds": ["HW-01", "HW-02", "HW-03", "HW-04", "HW-05", "HW-06", "HW-07", "HW-08", "HW-09"],
            "items": [],
        },
        {
            "id": "step-3", "animKey": "step-3", "wiring3d": True,
            "short": "Buy Elec", "shortPl": "Zakupy 2",
            "phase": "Shopping List (2/2)", "phasePl": "Zakupy — część 2",
            "time": "Order PL", "timePl": "Sklepy PL",
            "title": "What to Buy — Part 2: Electronics, Cables & 3D Wire Plan",
            "titlePl": "Co kupić (2/2): Elektronika, przewody i plan połączeń 3D",
            "summary": "Review every plug, jumper, pin, and cable length in the interactive 3D wire-by-wire workbench before placing your order. Tick off electronics, 12V brick, linear Z-slide parts, magnets, and 1 kg PETG.",
            "summaryPl": "Zanim klikniesz „zamów”, obejrzyj w 3D jak dokładnie połączysz każdą wtyczkę, zworkę i pojedynczy kabel. Dzięki temu na pewno nie zabraknie Ci przedłużacza serwa ani kabli do krańcówek.",
            "stepGoal": "Verifies every single wire and connector before checkout so you don't get stuck mid-build missing a cable.",
            "stepGoalPl": "Sprawdza każdy kabelek i wtyczkę przed zakupem — unikasz sytuacji, w której w połowie składania brakuje przedłużacza lub śrubki.",
            "image": "electronics/wiring_schematic.svg",
            "caption": "2D schematic companion to the interactive 3D pin-to-pin workbench above.",
            "captionPl": "Schemat 2D uzupełniający interaktywny widok 3D połączeń powyżej.",
            "callout": {"type": "warn", "title": "Cable & Fastener Check", "text": "Ensure HW-21 includes 1× 100 cm 3-pin JR servo extension + 2× 100 cm 2-pin JST-XH endstop leads, and HW-18 includes 4× M5×35/40, 8× M5×25, 18× M5×10 mm bolts.",
                        "titlePl": "Sprawdź kable i długości śrub", "textPl": "Upewnij się, że masz przedłużacz serwa 100 cm, 2 kable do krańcówek 100 cm oraz śruby M5: 4× 35/40 mm, 8× 25 mm i 18× 10 mm."},
            "animPhases": [
                {"en": "1/5 · Seat gold MS1=ON / MS2=ON shunts & 2× TMC2209 (EN top-left)", "pl": "1/5 · Zworki MS1/MS2 ON oraz 2 sterowniki TMC2209 (EN w lewy górny róg)"},
                {"en": "2/5 · Plug 4-wire NEMA 17 Motor A (J-X) & Motor B (J-Y)", "pl": "2/5 · Wpięcie 4-żyłowych kabli silników A (J-X) i B (J-Y)"},
                {"en": "3/5 · Join MG90S + 100 cm JR ext → GPIO22 / +5V / GND", "pl": "3/5 · Serwo MG90S + przedłużacz 100 cm → GPIO22 / +5V / GND"},
                {"en": "4/5 · Connect KW11 X-Min & Y-Min (NC/COM — V pin EMPTY!)", "pl": "4/5 · Krańcówki X-Min i Y-Min (NC/COM — środkowy pin V PUSTY!)"},
                {"en": "5/5 · Plug sealed 12V 5A barrel jack & host USB data cable", "pl": "5/5 · Wpięcie bezpiecznego zasilacza 12V 5A i kabla USB do laptopa"},
            ],
            "downloads": [{"label": "bom.csv", "file": "bom/bom.csv"}, {"label": "pinout_reference.md", "file": "electronics/pinout_reference.md"}],
            "bomIds": ["HW-10", "HW-11", "HW-12", "HW-13", "HW-14", "HW-15", "HW-16", "HW-17", "HW-18", "HW-19", "HW-20", "HW-21", "PR-01", "UP-01", "UP-02", "UP-03"],
            "items": [],
        },
        {
            "id": "step-4", "animKey": "step-4", "plate3mf": True,
            "short": "3D Print", "shortPl": "Druk 3MF",
            "phase": "Bambu Lab A1", "phasePl": "Bambu Lab A1",
            "time": "2 plates (.3mf)", "timePl": "2 płyty (.3mf)",
            "title": "Print 2 Tightly Packed Bambu Lab A1 .3mf Plates (0 Supports)",
            "titlePl": "Wydrukuj 2 ciasno ułożone płyty .3mf na Bambu Lab A1",
            "summary": "All 21 part instances fit tightly onto just 2 Bambu Lab A1 plates (256 × 256 mm, ≥ 4 mm clearance, zero overlaps, zero supports). Select Plate 1 or Plate 2 below to inspect every part sitting on that exact bed before slicing.",
            "summaryPl": "Wszystkie 21 części zmieściliśmy ciasno na zaledwie 2 płytach Bambu Lab A1 (min. 4 mm odstępu, bez podpór!). Kliknij Płytę 1 albo Płytę 2 poniżej, żeby zobaczyć dokładnie, co na niej leży i pobrać gotowy plik .3mf.",
            "stepGoal": "Produces every structural corner, carriage, Z-slide, toolhead, jig & electronics case flat on the bed ready for assembly in Step 5.",
            "stepGoalPl": "Daje komplet wszystkich plastikowych części dokładnie pod wymiar — prosto do skręcenia ramy w kroku 5.",
            "image": "docs/images/bambu_a1_print_plates.png",
            "caption": "2 tightly packed Bambu Lab A1 plates (Plate 1: 9 parts / 72.3% area; Plate 2: 12 parts / 55.8% area).",
            "captionPl": "2 ciasno upakowane płyty Bambu Lab A1 (Płyta 1: 9 części; Płyta 2: 12 części — zero kolizji).",
            "callout": {"type": "info", "title": "Embedded .3mf Profile (Ready to Print)", "text": "Bambu Lab A1 0.4 mm · Bambu PETG Basic · 0.20 mm Strength · 4 walls · 25% Gyroid · 5 top / 4 bottom · Supports: OFF · Textured PEI (70 °C).",
                        "titlePl": "Gotowy profil zapisany wewnątrz plików .3mf", "textPl": "Bambu Lab A1 0,4 mm · PETG Basic · warstwa 0,20 mm · 4 obrysy · 25% wypełnienia gyroid · BEZ podpór · płyta Textured PEI."},
            "animPhases": [
                {"en": "1/3 · Drop all tightly packed parts flat at Z = 0 (0 supports)", "pl": "1/3 · Części leżą płasko na stole Z = 0 — nie trzeba żadnych podpór"},
                {"en": "2/3 · Sweep 0.20 mm PETG layers upward to Z_max = 78.5 mm", "pl": "2/3 · Druk warstwa po warstwie 0,20 mm aż do wysokości 78,5 mm"},
                {"en": "3/3 · Cool plate, pop parts off & test-fit one 6×3 mm magnet", "pl": "3/3 · Po ostygnięciu zdejmij wydruki i przymierz jeden magnes 6×3 mm"},
            ],
            "downloads": [
                {"label": "Complete 2-Plate .3mf", "file": "cad/bambu_a1/A1_Plot_CoreXY_Complete_A1_PETG.3mf"},
                {"label": "Plate_1_A1_PETG.3mf", "file": "cad/bambu_a1/Plate_1_A1_PETG.3mf"},
                {"label": "Plate_2_A1_PETG.3mf", "file": "cad/bambu_a1/Plate_2_A1_PETG.3mf"},
            ],
            "stlIds": [s["id"] for s in stls],
            "items": [
                {"id": "print_profile_ok", "title": "Open A1_Plot_CoreXY_Complete_A1_PETG.3mf in Bambu Studio", "sub": "Confirm A1 0.4 mm, PETG, 4 walls, 25% gyroid & 0 supports are active.", "goal": "Prevents weak carriage walls around eccentric M5 wheel bores.",
                 "titlePl": "Otwórz A1_Plot_CoreXY_Complete_A1_PETG.3mf w Bambu Studio", "subPl": "Sprawdź, że masz wybraną drukarkę A1, PETG, 4 ściany, 25% gyroid i wyłączone podpory.", "goalPl": "Mocne ścianki sprawią, że wózki nie pękną przy dokręcaniu kółek i śrub M5."},
                {"id": "print_deburr", "title": "Test-fit 1× LM6UU bearing & 1× 6×3 mm magnet after Plate 1/2", "sub": "Clean any tiny brim/elephant foot rim lightly with a knife.", "goal": "Avoids fighting tight bores during Z-slider assembly in Step 8.",
                 "titlePl": "Przymierz jedno łożysko LM6UU i jeden magnes 6×3 mm", "subPl": "Delikatnie zetnij ewentualny zadzior z pierwszej warstwy.", "goalPl": "Dzięki temu suwak Z i uchwyty magnetyczne w kroku 8 wejdą płynnie bez siłowania."},
            ],
        },
        {
            "id": "step-5", "animKey": "step-5",
            "short": "Frame", "shortPl": "Rama",
            "phase": "Mechanical (1/4)", "phasePl": "Mechanika (1/4)",
            "time": "25 min", "timePl": "25 min",
            "title": "Assemble the 2020 V-Slot Frame & Square Diagonals",
            "titlePl": "Skręć ramę 2020 V-Slot i wyrównaj przekątne (< 0,5 mm)",
            "summary": "Seat rubber pads into the 4 corner blocks, slide in the two 500 mm Y-rails and two 600 mm front/rear tie-bars at Z_center = 24 mm, square both diagonals within 0.5 mm, and mount the two KW11 homing switches.",
            "summaryPl": "Wklej gumowe stopki, wsuń profile 500 i 600 mm w 4 narożniki (pod przednią szyną powstaje szczelina 14 mm na duży papier), wyrównaj przekątne miarką i przykręć dwie krańcówki KW11.",
            "stepGoal": "A truly square, non-sliding perimeter guarantees plotted rectangles have exact 90° corners instead of crooked parallelograms.",
            "stepGoalPl": "Prosta i stabilna rama gwarantuje, że narysowane kwadraty będą miały równe kąty 90°, a nie rozjadą się w romb.",
            "image": "docs/images/poc_assembly_top_corexy.png",
            "caption": "Measure inner diagonals D1 and D2 corner-to-corner until |D1 − D2| ≤ 0.5 mm.",
            "captionPl": "Mierz przekątne D1 i D2 od rogu do rogu, aż różnica będzie mniejsza niż 0,5 mm.",
            "calculator": "diagonal",
            "animPhases": [
                {"en": "1/4 · Press 4× rubber anti-slip pads into corner recesses", "pl": "1/4 · Wklej 4 gumowe nóżki w wgłębienia pod narożnikami"},
                {"en": "2/4 · Slide 2× 500 mm Y & 2× 600 mm X rails (14 mm front slot)", "pl": "2/4 · Wsuń profile 500 mm i 600 mm (z przodu 14 mm szczeliny pod papier)"},
                {"en": "3/4 · Equalize inner diagonals D1 & D2 until |D1 − D2| ≤ 0.5 mm", "pl": "3/4 · Porównaj przekątne D1 i D2, aż różnica spadnie poniżej 0,5 mm"},
                {"en": "4/4 · Lock M5 T-nuts & mount Y-Min KW11 switch at rear-left", "pl": "4/4 · Dokręć śruby M5 i przykręć krańcówkę Y-Min w tylnym-lewym rogu"},
            ],
            "items": [
                {"id": "asm_feet", "title": "Stick 20×3 mm rubber feet into all 4 corner underside recesses", "sub": "Prevents frame creep during fast rapids.", "goal": "Keeps (0,0) paper registration fixed on smooth desks.",
                 "titlePl": "Wklej gumowe nóżki 20×3 mm w spód wszystkich 4 narożników", "subPl": "Blokują ślizganie się lekkiej ramy po blacie.", "goalPl": "Rysunek nie przesunie się względem kartki podczas szybkich przejazdów."},
                {"id": "asm_rails_loose", "title": "Slide 2× 500 mm Y + 2× 600 mm X rails into corners loosely", "sub": "Leave rear corner open until Step 6 slips Y-carriages on, or tighten lightly first.", "goal": "Lets Y-carriages enter the V-Slot groove effortlessly in Step 6.",
                 "titlePl": "Wsuń profile 500 mm i 600 mm lekko w narożniki (bez mocnego dokręcania)", "subPl": "Jedną stronę zostaw lekko odkręconą, aby w kroku 6 wsunąć wózki Y.", "goalPl": "Ułatwia szybkie założenie wózków Y w następnym kroku bez rozkręcania ramy."},
                {"id": "asm_square", "title": "Measure & match diagonals D1 and D2 within 0.5 mm", "sub": "Record both values in the calculator below.", "goal": "Guarantees geometric 90° precision before tightening belts.",
                 "titlePl": "Zmierz przekątne D1 i D2 — różnica max 0,5 mm", "subPl": "Wpisz oba wyniki w kalkulator poniżej i sprawdź zielone PASS.", "goalPl": "Masz pewność, że rama tworzy idealny prostokąt zanim założysz paski."},
                {"id": "asm_switches", "title": "Mount KW11 Y-Min switch (rear-left corner) with M2.5 screws", "sub": "Prepare X-Min switch for left Y-carriage in Step 6.", "goal": "Gives FluidNC a repeatable rear-left homing stop in Step 10.",
                 "titlePl": "Przykręć krańcówkę Y-Min śrubkami M2,5 w tylnym-lewym rogu", "subPl": "Drugą krańcówkę (X-Min) założysz na lewy wózek Y w kolejnym kroku.", "goalPl": "Daje stały punkt zero, do którego ploter wraca przed każdym rysowaniem."},
                {"id": "asm_paper_slot", "title": "Slide an A3 sheet underneath the front 600 mm rail", "sub": "Verify clear 14.0 mm pass-through gap.", "goal": "Lets oversized posters & sketchbooks lay flat without lifting the plotter.",
                 "titlePl": "Wsuń testowo kartkę A3 pod przednią szynę 600 mm", "subPl": "Powinna przejść swobodnie w szczelinie 14 mm.", "goalPl": "Nawet duże plakaty i szkicowniki wsuniesz bez podnoszenia całego plotera."},
            ],
        },
        {
            "id": "step-6", "animKey": "step-6",
            "short": "Carriages", "shortPl": "Wózki Y+X",
            "phase": "Mechanical (2/4)", "phasePl": "Mechanika (2/4)",
            "time": "30 min", "timePl": "30 min",
            "title": "Y-Carriages, 600 mm X-Bridge & Eccentric V-Wheel Preload",
            "titlePl": "Wózki Y, mostek X 600 mm i regulacja docisku kółek",
            "summary": "Hit Animate below to watch the exact 5-step sequence: outer fixed V-wheels → inner eccentric spacer + turning idlers → sliding carriages onto the 500 mm rails → clamping the 600 mm X-bridge 2.0 mm above the rails → dialing eccentric preload to zero wobble.",
            "summaryPl": "Kliknij „Pokaż animację kroku”, aby zobaczyć powoli w 3D jak po kolei składa się wózki Y: 2 kółka stałe → 1 kółko mimośrodowe i rolki → wsuwanie na szyny 500 mm → montaż mostka 600 mm → likwidacja luzu kluczem 10 mm.",
            "stepGoal": "Creates a rigid, zero-wobble sliding bridge ready to carry CoreXY belts (Step 7) and the pen lifter head (Step 8).",
            "stepGoalPl": "Buduje sztywny, lekko sunący mostek bez luzu — gotowy pod paski napędowe (krok 7) i głowicę z pisakiem (krok 8).",
            "image": "docs/images/poc_assembly_a3_iso.png",
            "caption": "Slow 3D animation above shows exact wheel, eccentric spacer, idler & X-bridge placement.",
            "captionPl": "Powolna animacja 3D powyżej pokazuje każdy etap zakładania kółek, mimośrodu, rolek i mostka X.",
            "callout": {"type": "warn", "title": "Correct Eccentric Feel", "text": "Zero side-to-side wobble, smooth glide, and you should barely spin a V-wheel against the rail with two fingers.",
                        "titlePl": "Jak mocno dokręcić tuleję mimośrodową?", "textPl": "Brak luzu na boki i płynny ruch. Pojedyncze kółko powinno dać się z lekkim oporem przekręcić dwoma palcami przy nieruchomej szynie."},
            "animPhases": [
                {"en": "1/5 · Assemble 2× outer fixed V-wheels (M5×25 + 6 mm solid spacer)", "pl": "1/5 · Przykręć po 2 zewnętrzne kółka stałe (M5×25 + dystans 6 mm)"},
                {"en": "2/5 · Insert inner eccentric spacer (7.2 mm bore) + stacked GT2 idlers", "pl": "2/5 · Włóż tuleję mimośrodową + rolki zwrotne pasków GT2"},
                {"en": "3/5 · Slide Left & Right Y-carriages cleanly onto the 500 mm rails", "pl": "3/5 · Wsuń oba wózki Y na szyny 500 mm (od otwartego końca ramy)"},
                {"en": "4/5 · Lower 600 mm X-bridge into both saddles (2 mm gap) & lock M5", "pl": "4/5 · Połóż mostek 600 mm w gniazda (2 mm nad szyną Y) i dokręć M5"},
                {"en": "5/5 · Turn eccentric spacer with 10 mm wrench → zero play + smooth glide", "pl": "5/5 · Obróć mimośród kluczem 10 mm → brak luzu i płynny testowy przejazd"},
            ],
            "items": [
                {"id": "car_fixed_wheels", "title": "Mount 2× outer POM V-wheels on each Y-carriage (M5×25 + 6 mm spacer)", "sub": "Use the 5.12 mm fixed bores on the outside edge.", "goal": "Establishes the straight reference rail line for the whole gantry.",
                 "titlePl": "Zamontuj po 2 zewnętrzne kółka POM (M5×25 + tuleja 6 mm)", "subPl": "Wchodzą w mniejsze, stałe otwory 5,12 mm po zewnętrznej stronie.", "goalPl": "Tworzą prostą linię prowadzenia, po której jedzie cały mostek X."},
                {"id": "car_ecc_wheels", "title": "Install 1× inner V-wheel with the 6 mm hexagonal eccentric spacer", "sub": "Seats inside the larger 7.20 mm bore.", "goal": "Lets you eliminate 100% of rail play in Phase 5 without shims.",
                 "titlePl": "Zamontuj wewnętrzne kółko na tulei mimośrodowej 6 mm", "subPl": "Wchodzi w większy otwór 7,20 mm od wewnętrznej strony wózka.", "goalPl": "Pozwala jednym ruchem klucza 10 mm skasować każdy luz boczny."},
                {"id": "car_idlers", "title": "Stack GT2 turning idlers on inner Y-carriage posts + mount X-Min switch", "sub": "Toothed idler on tooth side; smooth idler on flat back.", "goal": "Prepares orthogonal 90° belt corners for Step 7.",
                 "titlePl": "Załóż rolki zwrotne GT2 na wózkach Y oraz krańcówkę X-Min", "subPl": "Rolka zębata idzie pod zęby paska, gładka pod płaski grzbiet.", "goalPl": "Przygotowuje idealny kąt 90° dla pasków CoreXY w kroku 7."},
                {"id": "car_xbridge", "title": "Slide Y-carriages on rails & clamp the 600 mm X-bridge", "sub": "Maintain ~2.0 mm vertical clearance above Y-rail tops.", "goal": "Connects both Y sides into one rigid, torsion-free portal.",
                 "titlePl": "Wsuń wózki na szyny Y i przykręć mostek X (600 mm)", "subPl": "Sprawdź, czy mostek jest ok. 2 mm nad górą bocznych profili.", "goalPl": "Łączy obie strony w jeden sztywny mostek, który nie wygina się na rogach."},
                {"id": "car_preload", "title": "Tune both eccentrics (10 mm wrench) & close rear corner tightly", "sub": "Verify zero rack/wobble across full 320 mm Y stroke.", "goal": "Delivers smooth, backlash-free lines ready for Step 7 belts.",
                 "titlePl": "Wyreguluj oba mimośrody (klucz 10 mm) i dokręć narożnik ramy", "subPl": "Przesuń mostek ręką od przodu do tyłu — ma chodzić gładko bez szarpania.", "goalPl": "Eliminuje falowanie cienkich linii przed założeniem pasków w kroku 7."},
            ],
        },
        {
            "id": "step-7", "animKey": "step-7",
            "short": "CoreXY Belts", "shortPl": "Paski GT2",
            "phase": "Mechanical (3/4)", "phasePl": "Mechanika (3/4)",
            "time": "35 min", "timePl": "35 min",
            "title": "NEMA 17 Motors & Dual-Plane CoreXY Belt Lacing (Z=62 & Z=70)",
            "titlePl": "Silniki NEMA 17 i dwa poziomy pasków CoreXY (Z=62 i Z=70 mm)",
            "summary": "Bolt both stationary motors into the rear corners, set Motor A pulley at Z=62 mm and Motor B pulley at Z=70 mm (2.0 mm air gap — zero belt rub!), route both orthogonal loops, and pluck-match tension to ~80–90 Hz.",
            "summaryPl": "Przykręć oba silniki w tylnych rogach, ustaw kółko silnika A na wysokości Z=62 mm, a silnika B na Z=70 mm (2 mm przerwy — paski nigdy o siebie nie trą!), przeciągnij pętle i naciągnij na identyczny dźwięk.",
            "stepGoal": "Equal-tension CoreXY belts turn motor microsteps into exact straight horizontal/vertical moves and crisp 90° corners.",
            "stepGoalPl": "Równo naciągnięte paski CoreXY sprawiają, że linie poziome i pionowe są proste, a okręgi nie robią się jajowate.",
            "image": "docs/images/poc_assembly_top_corexy.png",
            "caption": "Blue = Belt A (Z=62 mm, left motor). Violet/Slate = Belt B (Z=70 mm, right motor).",
            "captionPl": "Niebieski = pasek A (niższy, Z=62 mm). Drugi = pasek B (wyższy, Z=70 mm — zero krzyżowania).",
            "calculator": "belt",
            "animPhases": [
                {"en": "1/5 · Seat NEMA 17 Motor A (left) & Motor B (right) inside rear corners", "pl": "1/5 · Włóż silniki NEMA 17 A (lewy) i B (prawy) w tylne narożniki"},
                {"en": "2/5 · Lock GT2 20T pulleys: Left Z = 62 mm, Right Z = 70 mm (on D-flat)", "pl": "2/5 · Zablokuj kółka 20T na ścięciu wału: lewe Z=62, prawe Z=70 mm"},
                {"en": "3/5 · Route Belt A (lower plane Z=62 mm) sequentially around idlers", "pl": "3/5 · Poprowadź pasek A (dolny poziom Z=62 mm) wokół rolek do wózka X"},
                {"en": "4/5 · Route Belt B (upper plane Z=70 mm — 2 mm clear gap above A!)", "pl": "4/5 · Poprowadź pasek B (górny poziom Z=70 mm — 2 mm nad paskiem A!)"},
                {"en": "5/5 · Tighten M3 belt clamps & pluck-match both spans (~80–90 Hz)", "pl": "5/5 · Naciągnij śrubkami M3 i porównaj dźwięk obu pasków (~80–90 Hz)"},
            ],
            "items": [
                {"id": "belt_motors", "title": "Bolt Motor A (left) & Motor B (right) with 4× M3×8 mm each", "sub": "Face connector sockets inward toward the rear enclosure.", "goal": "Shortens wire runs along the rear 2020 V-slot in Step 9.",
                 "titlePl": "Przykręć silniki A i B (po 4 śrubki M3×8 mm)", "subPl": "Gniazda wtyczek skieruj do środka ramy.", "goalPl": "Kable wygodnie schowasz w rowku tylnej szyny podczas podłączania w kroku 9."},
                {"id": "belt_pulleys", "title": "Set pulleys at Z = 62.0 mm (Left) and Z = 70.0 mm (Right)", "sub": "Tighten one grub screw squarely onto the motor D-flat first.", "goal": "Prevents pulley slip and guarantees 2.0 mm air gap between belts.",
                 "titlePl": "Ustaw kółka 20T na Z=62 mm (lewe) i Z=70 mm (prawe)", "subPl": "Pierwszą śrubkę robaczkową dokręć dokładnie na płaskie ścięcie wału.", "goalPl": "Kółko się nie obróci na wale, a paski nie będą o siebie ocierać."},
                {"id": "belt_front_idlers", "title": "Install stacked dual-plane GT2 idlers in both front corner towers", "sub": "Use M5×35/40 mm bolts into captive M5 hex nuts.", "goal": "Provides double-shear stiffness so tight belts don't bend towers.",
                 "titlePl": "Załóż podwójne rolki GT2 w obu przednich narożnikach", "subPl": "Użyj długich śrub M5×35/40 mm z nakrętką na dole.", "goalPl": "Rolki stoją prosto nawet przy mocnym naciągu pasków."},
                {"id": "belt_lace_ab", "title": "Lace Belt A (Z=62) & Belt B (Z=70) orthogonal loops", "sub": "Leave ~40 mm tail past X-carriage clamps for re-tensioning.", "goal": "Completes the zero-crossing CoreXY drive kinematics.",
                 "titlePl": "Przeciągnij oba paski (A niżej, B wyżej) bez skręcenia", "subPl": "Zostaw ok. 4 cm zapasu przy zaciskach wózka X.", "goalPl": "Tworzy pełny napęd CoreXY — teraz oba silniki współdziałają nad ruchem X i Y."},
                {"id": "belt_tune", "title": "Match Belt A & B pluck frequency (~80–90 Hz, Δ ≤ 3 Hz)", "sub": "Use any free guitar tuner app + calculator below.", "goal": "Eliminates diagonal skew before plotting the 100 mm square (Step 11).",
                 "titlePl": "Wyrównaj naciąg pasków A i B (ok. 80–90 Hz, różnica ≤ 3 Hz)", "subPl": "Użyj darmowego stroika gitarowego w telefonie i wpisz wyniki poniżej.", "goalPl": "Gwarantuje równe przekątne kwadratu w teście kalibracyjnym (krok 11)."},
            ],
        },
        {
            "id": "step-8", "animKey": "step-8",
            "short": "Z-Lifter", "shortPl": "Głowica Z",
            "phase": "Mechanical (4/4)", "phasePl": "Mechanika (4/4)",
            "time": "25 min", "timePl": "25 min",
            "title": "X-Carriage, Fixed 6 mm Shafts & Kinematic Magnetic Toolhead",
            "titlePl": "Wózek X, pionowe wałki 6 mm i magnetyczny uchwyt pisaka",
            "summary": "Mount the X-carriage onto the 600 mm X-bridge, press 2× LM6UU bearings into z_slider_kinematic, clamp the twin 6×80 mm shafts, test pure gravity drop, glue matching 6×3 mm magnets, and screw in MG90S (cam stays off until Step 10!).",
            "summaryPl": "Załóż wózek X na mostek, wciśnij łożyska LM6UU w suwak Z, zamontuj dwa wałki 6×80 mm, sprawdź swobodne opadanie grawitacyjne, wklej magnesy i przykręć serwo MG90S (bez krzywki do kroku 10!).",
            "stepGoal": "Builds the frictionless gravity-float Z-axis so pen tip pressure stays constant even on slightly wavy paper.",
            "stepGoalPl": "Buduje płynny suwak grawitacyjny — dzięki niemu pisak dociska do kartki z równą siłą i nie drży od pracy serwa.",
            "image": "docs/images/poc_toolhead_z_lifter.png",
            "caption": "Close-up of twin 6 mm shafts, LM6UU slider, MG90S servo, yellow cam (installed in Step 10) & 90° V-prism pen collet.",
            "captionPl": "Zbliżenie na wałki 6 mm, suwak LM6UU, serwo MG90S i magnetyczny uchwyt pisaka 90° (krzywkę założysz w kroku 10).",
            "callout": {"type": "warn", "title": "Match Magnet Polarity First!", "text": "Always dry-fit magnets in z_slider_kinematic AND both pen holders (90° & 55°) before adding glue so all toolheads attract cleanly.",
                        "titlePl": "Sprawdź bieguny magnesów przed klejeniem!", "textPl": "Zanim dasz kroplę kleju, sprawdź czy magnesy w suwaku Z i obu uchwytach (90° i 55°) na pewno się przyciągają."},
            "animPhases": [
                {"en": "1/5 · Slide 3-wheel x_carriage onto X-bridge & tune bottom eccentric", "pl": "1/5 · Wsuń wózek X na mostek 600 mm i wyreguluj dolny mimośród"},
                {"en": "2/5 · Press 2× LM6UU bearings into z_slider_kinematic", "pl": "2/5 · Wciśnij 2 łożyska LM6UU w lekki suwak Z"},
                {"en": "3/5 · Drop twin 6×80 mm shafts through clamps & test gravity fall", "pl": "3/5 · Wsuń oba wałki 6×80 mm i sprawdź płynne opadanie suwaka"},
                {"en": "4/5 · Glue 6×3 mm magnets & snap on 90° V-prism pen collet", "pl": "4/5 · Wklej magnesy 6×3 mm i wsuń magnetyczny uchwyt pisaka 90°"},
                {"en": "5/5 · Mount MG90S servo (M2.5) — leave yellow cam OFF until Step 10", "pl": "5/5 · Przykręć serwo MG90S — krzywkę założysz po wyzerowaniu w kroku 10"},
            ],
            "items": [
                {"id": "z_xcar_wheels", "title": "Mount 3× V-wheels on x_carriage & dial bottom eccentric", "sub": "2 top fixed M5 + 1 bottom eccentric spacer.", "goal": "Prevents pen wobble along the X axis during rapid turns.",
                 "titlePl": "Załóż 3 kółka na wózek X i wyreguluj dolny mimośród", "subPl": "2 górne stałe + 1 dolne na tulei mimośrodowej.", "goalPl": "Pisak nie buja się przy nagłym hamowaniu na ostrych narożnikach."},
                {"id": "z_lm6uu", "title": "Press 2× LM6UU bearings into z_slider_kinematic", "sub": "Add a tiny drop of PTFE/sewing oil onto the 6 mm steel rods.", "goal": "Eliminates stick-slip friction when lowering the pen tip.",
                 "titlePl": "Wciśnij 2 łożyska LM6UU w suwak Z", "subPl": "Przeszlifowane wałki przetrzyj kropelką lekkiego oleju maszynowego.", "goalPl": "Pisak miękko i równo ląduje na papierze bez zacinania."},
                {"id": "z_drop_test", "title": "Clamp both 6×80 mm rods & verify free gravity fall", "sub": "If it sticks, slightly loosen the top M3 pinch screw & re-align.", "goal": "Proves gravity-float pressure will be light and consistent.",
                 "titlePl": "Zaciśnij oba wałki 6×80 mm i zrób test swobodnego spadku", "subPl": "Suwak Z musi sam opaść na dół pod własnym ciężarem.", "goalPl": "Gwarantuje równy nacisk na kartkę bez dociskania silnikiem serwa."},
                {"id": "z_magnets", "title": "Glue 6×3 mm magnets into dovetail receiver & both pen collets", "sub": "Check same polarity across 90° and 55° holders.", "goal": "Enables 1-second toolhead swaps without tools.",
                 "titlePl": "Wklej magnesy 6×3 mm (zgodne bieguny!) w suwak i uchwyty", "subPl": "Ten sam układ pasuje do uchwytu 90° oraz skośnego 55°/45°.", "goalPl": "Zmieniasz kąt pisaka jednym ruchem ręki bez żadnych śrubek."},
                {"id": "z_servo_mount", "title": "Mount MG90S servo (M2.5) — keep yellow cam detached", "sub": "You will zero the horn electronically at G0 Z0 in Step 10.", "goal": "Avoids stripping metal gears or breaking the cam on first boot.",
                 "titlePl": "Przykręć serwo MG90S śrubkami M2,5 (bez zakładania krzywki!)", "subPl": "Najpierw ustawimy serwo w pozycji zero prądem w kroku 10.", "goalPl": "Chroni tryby serwa i krzywkę przed zablokowaniem przy pierwszym włączeniu."},
            ],
        },
        {
            "id": "step-9", "animKey": "step-9", "wiring3d": True, "wiringModeDefault": "frame",
            "short": "Wiring", "shortPl": "Okablowanie",
            "phase": "Electronics", "phasePl": "Elektronika i kable",
            "time": "30 min", "timePl": "30 min",
            "title": "Realistic In-Plotter Cable Routing, Drivers & Vref = 0.85 V",
            "titlePl": "Prowadzenie kabli na złożonym ploterze i ustawienie Vref",
            "summary": "See every cable placed in its real physical location on the assembled 600 × 500 mm plotter: W4/W5/W8 tucked inside the rear 2020 V-Slot channels under clips, and W6+W7 bundled in a dual-arch overhead umbilical that flexes smoothly as X and Y move!",
            "summaryPl": "Zobacz realistyczne ułożenie wszystkich przewodów na złożonej maszynie: kable silników i Y-Min leżą w rowku tylnego profilu 2020, a wiązka serwa i X-Min idzie podwójnym elastycznym łukiem nad ramą i pracuje razem z głowicą.",
            "stepGoal": "Protects moving cables from belts and V-wheels and calibrates driver current so NEMA 17 coils run cool and skip-free.",
            "stepGoalPl": "Chroni przewody przed wkręceniem w paski i kółka oraz ustawia prąd sterowników tak, by silniki były chłodne i nie gubiły kroków.",
            "image": "electronics/wiring_schematic.svg",
            "caption": "2D schematic reference alongside the realistic 3D in-frame cable layout above.",
            "captionPl": "Schemat 2D uzupełniający realistyczną prezentację 3D kabli na ramie powyżej.",
            "calculator": "vref",
            "animPhases": [
                {"en": "1/5 · Seat MKS DLC32 case on rear 2020 rail & plug MS1/MS2 + 2× TMC2209", "pl": "1/5 · Przykręć obudowę MKS DLC32 do tylnej szyny i włóż 2× TMC2209"},
                {"en": "2/5 · Tuck W4 (Motor A) & W8 (Y-Min) inside left-rear 2020 V-slot groove", "pl": "2/5 · Schowaj W4 (silnik A) i W8 (Y-Min) w lewym tylnym rowku 2020"},
                {"en": "3/5 · Tuck W5 (Motor B) along rear 600 mm V-slot under 3 retention clips", "pl": "3/5 · Schowaj W5 (silnik B) w tylnej szynie 600 mm pod 3 opaskami"},
                {"en": "4/5 · Bundle W6+W7 into dual-arch umbilical → tie on left Y-carriage post", "pl": "4/5 · Zepnij W6+W7 w podwójny łuk nad ramą (opaska na lewym wózku Y)"},
                {"en": "5/5 · Plug 12V brick + USB & flex gantry live to check zero cable snag!", "pl": "5/5 · Podepnij 12V i USB, potem zobacz płynną pracę kabla podczas ruchu X/Y"},
            ],
            "downloads": [{"label": "wiring_schematic.svg", "file": "electronics/wiring_schematic.svg"}, {"label": "pinout_reference.md", "file": "electronics/pinout_reference.md"}],
            "items": [
                {"id": "el_case_mount", "title": "Mount MKS DLC32 case onto rear 600 mm 2020 rail", "sub": "Leave ventilated lid off until Vref & homing succeed.", "goal": "Anchors the PCB firmly where rear rail wires converge.",
                 "titlePl": "Przykręć obudowę MKS DLC32 do tylnej szyny 600 mm", "subPl": "Pokrywę załóż dopiero po regulacji Vref i pierwszym bazowaniu.", "goalPl": "Zbiera wszystkie kable w jednym nieruchomym miejscu z dala od papieru."},
                {"id": "el_jumpers", "title": "Set MS1=ON, MS2=ON, MS3=OFF under X & Y sockets", "sub": "1/16 microstep × 20T pulley = exact 80.000 steps/mm.", "goal": "Matches the firmware steps_per_mm math in Step 10.",
                 "titlePl": "Ustaw zworki MS1=ON, MS2=ON, MS3=OFF pod gniazdami X i Y", "subPl": "Daje 1/16 mikrokroku, czyli dokładnie 80,000 kroków na 1 mm.", "goalPl": "Rozmiar rysunku z G-code'u będzie zgadzać się 1:1 z linijką w kroku 11."},
                {"id": "el_drivers", "title": "Insert 2× TMC2209 (EN top-left!) + heatsinks; keep Z socket empty", "sub": "Double-check EN/GND/VM silkscreen before powering 12V.", "goal": "Protects drivers & preserves Z socket for future v3 axis.",
                 "titlePl": "Włóż 2× TMC2209 (EN w lewy górny róg) + radiatory; Z zostaw puste", "subPl": "Odwrotne włożenie niszczy sterownik — sprawdź napisy dwa razy.", "goalPl": "Zapewnia cichą pracę silników i zostawia miejsce pod ulepszenie v3."},
                {"id": "el_vref", "title": "Power 12V (motors unplugged) & tune both Vref pots to 0.85 V DC", "sub": "Use the Vref calculator below (~0.95 A RMS).", "goal": "Delivers strong holding torque while steppers stay cool.",
                 "titlePl": "Z zasilaniem 12V (bez silników!) ustaw oba potencjometry na 0,85 V DC", "subPl": "Użyj kalkulatora Vref obok — to ok. 0,95 A RMS.", "goalPl": "Silniki nie przegrzewają się i nie gubią kroków na szybkich łukach."},
                {"id": "el_coils", "title": "Unplug 12V, route W4/W5/W8 in rear slot & zip-tie W6/W7 umbilical", "sub": "Confirm V (+5V) pin stays EMPTY on both X- and Y- endstop plugs.", "goal": "Guarantees zero wire snags, shorts, or belt rubbing during homing (Step 10).",
                 "titlePl": "Odłącz 12V, ułóż kable W4/W5/W8 w szynie i zepnij łuk W6+W7", "subPl": "Upewnij się, że środkowy pin V na gniazdach X- i Y- jest PUSTY.", "goalPl": "Zero zwarć i zero zahaczania kabli podczas pierwszego bazowania w kroku 10."},
            ],
        },
        {
            "id": "step-10", "animKey": "step-10",
            "short": "FluidNC", "shortPl": "FluidNC",
            "phase": "Firmware & GRBL", "phasePl": "Firmware GRBL",
            "time": "20 min", "timePl": "20 min",
            "title": "Flash FluidNC GRBL, Upload Config & Zero the Servo Cam",
            "titlePl": "Wgraj FluidNC GRBL i wyzeruj krzywkę serwa Z",
            "summary": "Install FluidNC v3.x from Chrome/Edge, upload fluidnc_config_a3.yaml, index servo_lift_cam.stl at G0 Z0 leaving 2.0 mm clearance beneath the follower pin, verify CoreXY directions, and run the safe air test.",
            "summaryPl": "Wgraj darmowy system FluidNC przez przeglądarkę, prześlij plik konfiguracyjny A3, załóż krzywkę przy komendzie G0 Z0 (zostawiając 2 mm luzu pod popychaczem!) i puść pierwszy bezpieczny test bez pisaka.",
            "stepGoal": "Wakes up GRBL G-code control, confirms safe homing & pen lift so calibration plots in Step 11 cannot crash.",
            "stepGoalPl": "Uruchamia standardowy G-code GRBL i potwierdza, że pisak podnosi się i bazuje zanim dotkniesz pierwszego arkusza w kroku 11.",
            "image": "docs/images/poc_toolhead_z_lifter.png",
            "caption": "At G0 Z0 (1000 µs), leave 2.0 mm vertical gap between cam low lobe & follower lug.",
            "captionPl": "Przy komendzie G0 Z0 (1000 µs) zostaw 2 mm przerwy między dolną stroną krzywki a popychaczem suwaka.",
            "callout": {"type": "info", "title": "CoreXY Direction Quick Fix", "text": "Diagonal instead of straight X/Y? Swap J-X and J-Y plugs (or flip one direction_pin). Backwards axis? Flip both direction_pins in YAML.",
                        "titlePl": "Jeśli osie jadą krzywo lub odwrotnie", "textPl": "Ruch po skosie zamiast prosto X/Y? Zamień wtyczki J-X i J-Y. W przeciwną stronę? Zmień :high ↔ :low w pliku YAML."},
            "animPhases": [
                {"en": "1/4 · Send G0 Z0 (1000 µs) & seat yellow cam 2.0 mm clear below lug", "pl": "1/4 · Wyślij G0 Z0 i załóż krzywkę 2 mm pod popychaczem suwaka Z"},
                {"en": "2/4 · Send G0 Z10 (1950 µs) → cam rotates & lifts pen +11 mm cleanly", "pl": "2/4 · Wyślij G0 Z10 → krzywka obraca się i unosi suwak o +11 mm"},
                {"en": "3/4 · Jog +X 10 / +Y 10 mid-frame to confirm orthogonal CoreXY", "pl": "3/4 · Przetestuj +X 10 / +Y 10 na środku — ruch musi być idealnie prosty"},
                {"en": "4/4 · Run $H homing seek → touches Y-Min & X-Min cleanly at (0,0)", "pl": "4/4 · Uruchom bazowanie $H → głowica miękko dotyka obu krańcówek (0,0)"},
            ],
            "downloads": [
                {"label": "fluidnc_config_a3.yaml", "file": "firmware/fluidnc_config_a3.yaml"},
                {"label": "01_homing_and_z_servo_sweep.gcode", "file": "firmware/gcode_tests/01_homing_and_z_servo_sweep.gcode"},
            ],
            "copySnippet": {"label": "Copy FluidNC Installer URL", "labelPl": "Kopiuj link FluidNC", "text": "https://install.fluidnc.com"},
            "items": [
                {"id": "fw_flash", "title": "Flash FluidNC v3.x (Wi-Fi) at https://install.fluidnc.com", "sub": "Use Chrome or Edge over USB cable.", "goal": "Replaces blank ESP32 memory with GRBL 1.1 + Wi-Fi WebUI.",
                 "titlePl": "Wgraj FluidNC v3.x (Wi-Fi) ze strony install.fluidnc.com", "subPl": "Wystarczy Chrome lub Edge i zwykły kabel USB.", "goalPl": "Wgrywa gotowy system GRBL z obsługą Wi-Fi bez instalowania programów."},
                {"id": "fw_upload_yaml", "title": "Upload fluidnc_config_a3.yaml as config.yaml & restart ($Bye)", "sub": "AP Wi-Fi: FluidNC / pass 12345678.", "goal": "Activates CoreXY kinematics, 80 steps/mm & rc_servo Z.",
                 "titlePl": "Prześlij fluidnc_config_a3.yaml jako config.yaml i zrestartuj", "subPl": "Sieć Wi-Fi plotera: FluidNC, hasło 12345678.", "goalPl": "Włącza kinematykę CoreXY, pole A3 i obsługę serwa przez zwykłe G0 Z10 / Z0."},
                {"id": "fw_cam_zero", "title": "Send G0 Z0, attach cam w/ 2 mm deadband & test G0 Z10", "sub": "Tighten center M2.5 horn screw lightly.", "goal": "Decouples servo vibration so lines stay crisp under gravity.",
                 "titlePl": "Wyślij G0 Z0, załóż krzywkę z luzem 2 mm i sprawdź G0 Z10", "subPl": "Dokręć centralną śrubkę M2,5 na osi serwa.", "goalPl": "Pisak opada pod własnym ciężarem — zero drgań silnika na cienkich liniach."},
                {"id": "fw_jog_dir", "title": "Test +X 10 and +Y 10 mid-workspace before first homing", "sub": "Verify straight orthogonal movement.", "goal": "Prevents running into the wrong wall during $H.",
                 "titlePl": "Wypróbuj ruch +X 10 i +Y 10 na środku pola", "subPl": "Sprawdź, czy głowica jedzie prosto w prawo i w głąb.", "goalPl": "Zapobiega uderzeniu w zły koniec ramy przy pierwszym bazowaniu."},
                {"id": "fw_air_test", "title": "Run 01_homing_and_z_servo_sweep.gcode (NO pen)", "sub": "Confirms $H, 3× Z sweeps & outer safe perimeter.", "goal": "Final green light before touching ink to A3 paper in Step 11.",
                 "titlePl": "Puść test 01_homing_and_z_servo_sweep.gcode (BEZ pisaka)", "subPl": "Sprawdza bazowanie, 3 podniesienia Z i obrys A3 w powietrzu.", "goalPl": "Ostatni bezpieczny test zanim włożysz pierwszy prawdziwy pisak w kroku 11."},
            ],
        },
        {
            "id": "step-11", "animKey": "step-11",
            "short": "Calibrate", "shortPl": "Kalibracja",
            "phase": "Testing & Plotting", "phasePl": "Testy i rysunek",
            "time": "30 min", "timePl": "30 min",
            "title": "14 mm Pen Jig, Calibration Plots & SVG → GRBL Pipeline",
            "titlePl": "Przymiar 14 mm, testy precyzji i własne rysunki SVG",
            "summary": "Set consistent 14.0 mm pen stick-out using pen_height_jig.stl, plot the 100.00 mm vernier square and repeatability rings, then launch the full A3 showcase plot or convert any SVG via vpype-gcode.",
            "summaryPl": "Ustaw pisak w przymiarze na równe 14,0 mm, narysuj kwadrat kalibracyjny 100,00 mm i podwójne okręgi, a na koniec puść efektowny rysunek na pełne A3 lub własny plik SVG.",
            "stepGoal": "Verifies real-world millimeter accuracy on paper and gives you the exact recipe to plot any SVG artwork forever.",
            "stepGoalPl": "Potwierdza prawdziwą dokładność na papierze i daje prostą metodę przerabiania dowolnej grafiki SVG na G-code.",
            "image": "docs/images/poc_assembly_a3_iso.png",
            "caption": "Measure the plotted 100.00 mm square & 141.42 mm diagonals to verify zero skew.",
            "captionPl": "Zmierz narysowany kwadrat 100,00 mm i obie przekątne 141,42 mm suwmiarką.",
            "calculator": "steps",
            "copySnippet": {"label": "Copy vpype-gcode Command", "labelPl": "Kopiuj komendę vpype", "text": "vpype read artwork.svg linemerge --tolerance 0.1mm linesort reloop gwrite --profile fluidnc_plotter output.gcode"},
            "animPhases": [
                {"en": "1/4 · Set pen tip to 14.0 mm stick-out using pen_height_jig.stl", "pl": "1/4 · Ustaw wysuw pisaka na 14,0 mm w przymiarze stołowym"},
                {"en": "2/4 · Snap collet onto Z-slider magnets (1-second click)", "pl": "2/4 · Kliknij magnetyczny uchwyt na suwak Z (1 sekunda)"},
                {"en": "3/4 · Plot 100.00 mm square & equal 141.42 mm diagonals", "pl": "3/4 · Rysuj kwadrat 100 mm i obie przekątne 141,42 mm"},
                {"en": "4/4 · Trace 50 mm circle & A3 guilloche rosette (0.000 mm drift)", "pl": "4/4 · Rysuj okrąg 50 mm i pełną rozetę A3 (idealne zamknięcie linii)"},
            ],
            "downloads": [
                {"label": "02_calibration_square_100mm.gcode", "file": "firmware/gcode_tests/02_calibration_square_100mm.gcode"},
                {"label": "03_precision_repeatability_target.gcode", "file": "firmware/gcode_tests/03_precision_repeatability_target.gcode"},
                {"label": "04_poc_a3_showcase_plot.gcode", "file": "firmware/gcode_tests/04_poc_a3_showcase_plot.gcode"},
                {"label": "pen_height_jig.stl", "file": "cad/stl/pen_height_jig.stl"},
            ],
            "items": [
                {"id": "cal_jig", "title": "Set pen tip stick-out to 14.0 mm in pen_height_jig.stl", "sub": "Rest collar on shoulders, touch tip to dimple, tighten thumbwheel.", "goal": "Every future pen matches the same Z height for v2 multi-pen swaps.",
                 "titlePl": "Ustaw pisak na równe 14,0 mm w przymiarze pen_height_jig.stl", "subPl": "Kołnierz oprzyj na progach, końcówkę w dołek i dokręć pokrętłem.", "goalPl": "Każdy pisak ma identyczną wysokość — baza pod automatyczną zmianę kolorów v2."},
                {"id": "cal_square", "title": "Plot 02_calibration_square_100mm.gcode & measure X/Y/diagonals", "sub": "Enter X/Y measurements in the Steps/mm tuner if off > 0.25 mm.", "goal": "Proves dimensional accuracy & CoreXY belt symmetry.",
                 "titlePl": "Narysuj 02_calibration_square_100mm.gcode i zmierz linijką", "subPl": "Jeśli bok ma np. 99,7 mm, wpisz wynik w kalkulator poniżej.", "goalPl": "Daje idealnie skalowane rysunki architektoniczne i mapy."},
                {"id": "cal_repeat", "title": "Plot 03_precision_repeatability_target.gcode (2-pass circles)", "sub": "Both ink passes must land as a single crisp line.", "goal": "Confirms zero backlash & tight eccentric preload.",
                 "titlePl": "Narysuj 03_precision_repeatability_target.gcode (podwójne okręgi)", "subPl": "Dwa przejazdy po tym samym torze powinny wyglądać jak jedna linia.", "goalPl": "Potwierdza brak luzów na paskach i kółkach V-Slot."},
                {"id": "cal_showcase", "title": "Plot 04_poc_a3_showcase_plot.gcode on full A3 sheet!", "sub": "Safe margin X=25..415, Y=30..295.", "goal": "Validates full working area without hitting edges or stalling.",
                 "titlePl": "Narysuj pokazowy 04_poc_a3_showcase_plot.gcode na całym A3!", "subPl": "Marginesy X=25..415, Y=30..295 mieszczą się bezpiecznie na kartce.", "goalPl": "Testuje cały zakres roboczy i zamyka etap Proof-of-Concept v1."},
                {"id": "cal_vpype", "title": "Try your own SVG via Inkscape → vpype-gcode → WebUI", "sub": "Use G0 Z10.000 pen-up, G1 Z0.000 F1500 pen-down.", "goal": "Unlocks unlimited custom vector plots, cards & generative art.",
                 "titlePl": "Przerób własne SVG (Inkscape → vpype → WebUI)", "subPl": "G0 Z10 podnosi pisak, G1 Z0 F1500 opuszcza na papier.", "goalPl": "Od teraz drukujesz dowolną własną grafikę, kaligrafię czy plakaty."},
            ],
        },
        {
            "id": "step-12", "animKey": "step-12", "v2Section": True,
            "short": "v2 Upgrades", "shortPl": "Wersja v2",
            "phase": "Future Expansion", "phasePl": "Rozbudowa v2",
            "time": "+70.80 PLN", "timePl": "+70,80 zł",
            "title": "v2 Upgrades: What Changes, What Stays & What's New",
            "titlePl": "Wersja v2: co zostaje, co się zmienia i co jest nowe",
            "summary": "Zero core motors, electronics, wheels, pulleys, X-bridge, or corner mounts ever get replaced. Discover the exact delta to reach ISO A2 (420 × 594 mm), 4-color automatic M6 magnetic pen switching, and 55°/45° calligraphy plotting.",
            "summaryPl": "Nie wyrzucasz ani jednego silnika, kółka, elektroniki, zasilacza ani mostka X! Poniżej widzisz dokładnie co zostaje, co dokupujesz za ok. 70,80 zł i jakie nowe możliwości daje v2.",
            "stepGoal": "Protects your v1 investment while letting you grow into multi-color A2 posters and calligraphy on demand.",
            "stepGoalPl": "Chroni cały budżet v1 i pozwala w 20 minut rozbudować ploter do wielokolorowego formatu A2.",
            "image": "docs/images/poc_v2_a2_multipen_upgrade.png",
            "caption": "v2 configuration: 600 × 800 mm rails (A2 sheet), 4-pen front M6 dock, 55° calligraphy holder.",
            "captionPl": "Wersja v2: szyny 800 mm pod arkusz A2, 4-kolorowy dok magnetyczny M6 i uchwyt kaligraficzny 55°.",
            "animPhases": [
                {"en": "1/4 · Keep 100% of core parts & swap ONLY 2× Y-rails (500 → 800 mm)", "pl": "1/4 · Wszystkie części bazowe zostają — zmieniasz TYLKO 2 szyny Y (500 → 800 mm)"},
                {"en": "2/4 · Clip 4× passive magnetic dock forks onto front 600 mm rail", "pl": "2/4 · Przypinasz 4 gniazda magnetyczne do przedniej szyny 600 mm"},
                {"en": "3/4 · Watch automatic M6 park-and-pick color swap (0 extra motors!)", "pl": "3/4 · Automatyczna wymiana pisaka M6 samym ruchem X/Y/Z (zero dodatkowych silników!)"},
                {"en": "4/4 · Snap on 55°/45° calligraphy cradle w/ 15° nib angle ticks", "pl": "4/4 · Zakładasz uchwyt kaligraficzny 55°/45° z podziałką kąta co 15°"},
            ],
            "downloads": [
                {"label": "fluidnc_config_a2_upgrade.yaml", "file": "firmware/fluidnc_config_a2_upgrade.yaml"},
                {"label": "toolhead_pen_angled_45_60.stl", "file": "cad/stl/toolhead_pen_angled_45_60.stl"},
                {"label": "v2_pen_dock_slot_poc.stl", "file": "cad/stl/v2_pen_dock_slot_poc.stl"},
                {"label": "v2_pen_collar_puck.stl", "file": "cad/stl/v2_pen_collar_puck.stl"},
            ],
            "items": [
                {"id": "v2_angled", "title": "Test toolhead_pen_angled_45_60.stl with brush/chisel pens", "sub": "Already included on Plate 2 — rotate using 15° ticks.", "goal": "Unlocks authentic italic calligraphy & brush strokes.",
                 "titlePl": "Przetestuj uchwyt skośny 55°/45° (już wydrukowany na Płycie 2!)", "subPl": "Obracaj pisak co 15° według nacięć na kołnierzu.", "goalPl": "Pozwala pisać prawdziwym piórem, markerem ściętym i pędzelkiem."},
                {"id": "v2_dock_bank", "title": "Print 3× more dock slots & collar pucks for 4-color M6 rack", "sub": "Mount at 70 mm spacing on elevated front rail; tune macro0..macro3.", "goal": "Automates multi-color plots with zero manual pen changes.",
                 "titlePl": "Dodrukuj 3 kolejne gniazda dokujące i kołnierze (razem 4 kolory)", "subPl": "Przykręć co 70 mm na przedniej szynie i ustaw współrzędne macro0..3.", "goalPl": "Ploter sam odkłada i pobiera kolejne kolory bez Twojej pomocy."},
                {"id": "v2_a2_rails", "title": "Swap 2× 500 mm Y-rails for 800 mm cuts & load A2 YAML", "sub": "Re-use your 8 m GT2 belt and keep +30 cm servo/X-Min umbilical slack.", "goal": "Doubles drawing area from A3 (420×297) to A2 (420×594 mm).",
                 "titlePl": "Podmień 2 szyny Y (500 → 800 mm) i wgraj konfigurację A2 YAML", "subPl": "Używasz tego samego paska 8 m — zostaw tylko 30 cm zapasu kabla serwa.", "goalPl": "Podwaja pole robocze z A3 (420×297) do wielkiego A2 (420×594 mm)!"},
                {"id": "v2_git_note", "title": "Keep spare Z driver socket noted for future v3 motorized rotation", "sub": "i2so.3 / i2so.4 ready on MKS DLC32 v2.1.", "goal": "Leaves room for automatic tangential nib turning in v3.",
                 "titlePl": "Zachowaj wolne gniazdo Z na płycie pod przyszłe v3", "subPl": "Piny i2so.3 / i2so.4 czekają na dodatkowy silnik.", "goalPl": "W v3 możesz dodać silnikowy obrót kąta pisaka w trakcie rysowania."},
            ],
        },
    ]

    v2_upgrade = {
        "comparison": [
            {"feature": "Plot Format / Travel", "featurePl": "Format / Pole robocze", "v1": "A3 Landscape (440 × 320 mm)", "v1Pl": "A3 poziomo (440 × 320 mm)", "v2": "A2 Portrait (440 × 620 mm)", "v2Pl": "A2 pionowo (440 × 620 mm)"},
            {"feature": "External Frame", "featurePl": "Wymiar zewnętrzny ramy", "v1": "600 × 540 mm", "v1Pl": "600 × 540 mm", "v2": "600 × 840 mm (only Y-rails grow)", "v2Pl": "600 × 840 mm (rosną tylko szyny Y)"},
            {"feature": "Color / Pen Switching", "featurePl": "Zmiana koloru / pisaka", "v1": "1-sec manual magnetic swap (+1 POC dock)", "v1Pl": "Ręczna na magnes (1 s) + 1 testowy dok", "v2": "Automatic 4-pen passive M6 front dock", "v2Pl": "Automatyczny dok 4 pisaków (makra M6)"},
            {"feature": "Pen Diameters & Angles", "featurePl": "Średnice i kąty pisaków", "v1": "6–20 mm vertical 90° + 55°/45° cradle", "v1Pl": "6–20 mm pion 90° + uchwyt 55°/45°", "v2": "Same + 15° azimuth nib tuning + 4 collars", "v2Pl": "To samo + 4 kołnierze pod różne grubości"},
            {"feature": "Motors, Board & PSU", "featurePl": "Silniki, płyta i zasilacz", "v1": "2× NEMA 17, DLC32, TMC2209, MG90S, 12V 5A", "v1Pl": "2× NEMA 17, DLC32, TMC2209, MG90S, 12V 5A", "v2": "100% identical (0 replacements)", "v2Pl": "100% bez zmian (zero wymian!)"},
            {"feature": "Firmware Config", "featurePl": "Plik konfiguracyjny", "v1": "fluidnc_config_a3.yaml", "v1Pl": "fluidnc_config_a3.yaml", "v2": "fluidnc_config_a2_upgrade.yaml + macro0..3", "v2Pl": "fluidnc_config_a2_upgrade.yaml + macro0..3"},
            {"feature": "Incremental Cost (PL)", "featurePl": "Koszt dopłaty (PL)", "v1": "653.25 PLN consumed (core 617.50)", "v1Pl": "653,25 zł zużyte (rdzeń 617,50 zł)", "v2": "+70.80 PLN (UP-01 + UP-02 + UP-03)", "v2Pl": "+70,80 zł (UP-01 + UP-02 + UP-03)"},
        ],
        "unchanged": {
            "en": [
                "3× 600 mm 2020 V-Slot extrusions (front tie, rear tie, moving X-bridge)",
                "All 9× POM V-wheels, 3× eccentric spacers, 6× aluminum spacers",
                "8 m GT2 6 mm belt roll (pre-sized for A2!), 2× 20T pulleys, 10× idlers",
                "2× NEMA 17 (17HS4401), MKS DLC32 v2.1, 2× TMC2209, MG90S servo, 12V 5A brick",
                "2× 6×80 mm steel shafts, 2× LM6UU bearings, 2× KW11 homing switches",
                "All 4 printed corner blocks, Y-carriages, X-carriage, Z-slider & electronics case",
            ],
            "pl": [
                "3× profile 600 mm 2020 V-Slot (przód, tył i ruchomy mostek X)",
                "Wszystkie 9 kółek V-Slot, 3 tuleje mimośrodowe i 6 zwykłych",
                "Pasek GT2 6 mm (rolka 8 m kupiona od razu z zapasem pod A2!) + wszystkie rolki",
                "2× silniki NEMA 17, płyta MKS DLC32 v2.1, 2× TMC2209, serwo MG90S i zasilacz 12V 5A",
                "2× wałki stalowe 6×80 mm, 2× łożyska LM6UU i obie krańcówki KW11",
                "Wszystkie 4 wydrukowane narożniki, wózki Y, wózek X, suwak Z i obudowa elektroniki",
            ],
        },
        "changed": [
            {"code": "UP-01", "title": "2× 800 mm 2020 V-Slot Y-Rails (+50.00 PLN)", "titlePl": "2× szyny boczne Y 800 mm (+50,00 zł)",
             "desc": "Replaces only the two 500 mm side rails. Doubles usable plotting height to 620 mm for full ISO A2 sheets.",
             "descPl": "Zastępują wyłącznie dwie boczne szyny 500 mm — reszta ramy i mostek zostają nietknięte. Pole Y rośnie do 620 mm (A2)."},
            {"code": "UP-02 + UP-03", "title": "3× Extra Dock Slots + Magnets & T-Nuts (+20.80 PLN)", "titlePl": "3 dodatkowe sloty dokujące + magnesy i śruby (+20,80 zł)",
             "desc": "Bolt 3 more v2_pen_dock_slot_poc.stl onto the elevated front 600 mm rail (70 mm pitch) for a 4-color automatic rack.",
             "descPl": "Dodrukowujesz 3 kolejne gniazda i kołnierze, przykręcasz co 70 mm na przedniej szynie — razem masz 4 kolory."},
            {"code": "W6 / W7", "title": "+30 cm Umbilical Slack (155 cm servo / 120 cm X-Min)", "titlePl": "+30 cm zapasu w wiązce (155 cm serwo / 120 cm X-Min)",
             "desc": "Buy a 130 cm JR servo extension (instead of 100 cm) if you know you will expand to A2 later.",
             "descPl": "Jeśli planujesz szybkie przejście na A2, od razu weź przedłużacz serwa 130 cm zamiast 100 cm."},
            {"code": "YAML", "title": "fluidnc_config_a2_upgrade.yaml + macro0..macro3", "titlePl": "Konfiguracja A2 YAML + makra zmiany kolorów",
             "desc": "Raises y.max_travel_mm from 320.0 to 620.0 and activates tested park/pick coordinates for all 4 pens.",
             "descPl": "Zmienia limit osi Y z 320 na 620 mm oraz uruchamia gotowe ruchy parkowania i pobierania 4 pisaków."},
        ],
        "whatsNew": {
            "en": [
                "Hands-free 4-color automatic M6 swapping using pure X-Y-Z motions (zero extra servos or motors).",
                "Full ISO A2 architectural/poster sheets (420 × 594 mm) with 14 mm front pass-through still intact.",
                "Calibrated angled calligraphy & brush plotting (45°/55°) with repeatable 15° nib orientation ticks.",
                "Open v3 upgrade hook: empty Z driver socket (i2so.3 / i2so.4) ready for motorized tangential nib rotation.",
            ],
            "pl": [
                "Automatyczna zmiana 4 kolorów (M6) samym ruchem osi X, Y i Z — bez żadnych dodatkowych silników.",
                "Pełne plakaty i rysunki architektoniczne A2 (420 × 594 mm) z wciąż otwartą szczeliną 14 mm z przodu.",
                "Kaligrafia pod kątem 45°/55° (pióra, markery ścięte, pędzelki) ze stałym kątem co 15°.",
                "Otwarta ścieżka pod v3: puste gniazdo sterownika Z czeka na silnikowy obrót kąta stalówki.",
            ],
        },
    }

    i18n = {
        "en": {
            "brandSub": "v1.0 POC · A3 → A2 · GRBL",
            "verGantry": "v1 · CoreXY Gantry",
            "verAxiDraw": "v2 · AxiDraw A2 Arm",
            "ctaSwitchAxiDraw": "AxiDraw A2 Cantilever Version ▸",
            "navOverview": "Overview",
            "navInstructions": "Instructions ▸",
            "navGallery": "Renders",
            "nav3mf": "3MF Plates",
            "navBom": "Polish BOM",
            "navWiring": "Wiring",
            "navFirmware": "Firmware",
            "navV2": "v2",
            "heroKicker": "Open-Hardware Architectural Plotter · Bambu Lab A1",
            "heroLead": "Precision 2-Axis CoreXY + decoupled gravity-float Z-lifter surface pen plotter. Tightly packed onto 2 zero-support Bambu Lab A1 .3mf plates, powered safely by a sealed 240V→12V 5A Polish grid brick, speaking GRBL 1.1 (FluidNC).",
            "statTravel": "v1 Travel (A3 → A2)",
            "statRes": "Step Resolution",
            "statCore": "Core Hardware (PL)",
            "statPrint": "Bambu A1 .3mf Pack",
            "ctaStart": "Start Step-by-Step Guide →",
            "ctaBom": "Polish BOM",
            "cta3mf": "Download .3mf Plates",
            "ctaManual": "USER_MANUAL.md",
            "galleryKicker": "OpenSCAD 2026.10 Manifold Renders",
            "galleryTitle": "Proof-of-Concept CAD Views",
            "galleryHint": "Click any image to zoom",
            "specsKicker": "Verified Engineering · tests/verify_poc.py",
            "specsTitle": "Specifications & Immutable Core Boundary",
            "stlsKicker": "Tightly Packed · 21 Part Instances · 0 Supports · PETG Basic",
            "stlsTitle": "Bambu Lab A1 .3mf Plates & Interactive Bed Preview",
            "plateDlAll": "Download Complete 2-Plate .3mf",
            "plateDlOne": "Download Selected Plate .3mf",
            "plateViewTop": "Top 256×256 Bed",
            "plateViewIso": "3D Isometric Bed",
            "plateTip": "Hover or click a part on the bed or list to inspect coordinates, size & mark it printed.",
            "bomKicker": "2026 Polish Retail · V-Slot PL · Botland · EBMiA · Allegro",
            "bomTitle": "Interactive Polish Bill of Materials",
            "bomTip": "Tip: 8 m GT2 belt is pre-sized for both A3 and future A2 — buy once.",
            "filterAll": "All (25)",
            "filterCore": "Core Unchanging",
            "filterPrint": "PETG Filament",
            "filterV2": "Optional v2",
            "searchBom": "Search part or Polish query...",
            "searchStl": "Search STL...",
            "elecKicker": "230–240V AC PL → Sealed 12V 5A DC Brick → MKS DLC32 v2.1",
            "elecTitle": "Wiring Schematic & Pinout",
            "fwKicker": "FluidNC v3.x · GRBL 1.1 Protocol · USB & Wi-Fi",
            "fwTitle": "Firmware & Verification G-Code",
            "v2Kicker": "Zero Core Parts Replaced · +70.80 PLN Delta",
            "v2Title": "v2 Upgrade: What Stays, What Changes & What's New",
            "v2UnchangedTitle": "Stays 100% Unchanged (v1 Core Protected)",
            "v2ChangedTitle": "Exact Changes Required for v2",
            "v2NewTitle": "What's New in Capabilities",
            "ctaBannerTitle": "Ready to build? Open the 12-Step Interactive Carousel",
            "ctaBannerSub": "Slow 3D action animations on every step, live PL/EN explanations of why each action connects to the next, realistic in-plotter wiring, and localStorage checklists.",
            "animPlay": "▶ Animate Step Actions",
            "animPause": "⏸ Pause Animation",
            "animReplay": "↺ Replay",
            "animView3d": "3D Plan",
            "animViewTop": "Top",
            "animViewZoom": "Detail",
            "animModeBench": "Workbench Pin-to-Pin",
            "animModeFrame": "Real In-Plotter Routing",
            "goalLabel": "Why this step matters → Next:",
            "itemGoalPrefix": "Goal →",
            "checkAll": "Check All on Page",
            "uncheckAll": "Uncheck Page",
            "prevStep": "← Previous Step",
            "nextStep": "Next Step →",
            "finished": "All Steps Viewed!",
            "notesLabel": "Personal Builder Notes (auto-saved in localStorage)",
            "notesPlaceholder": "Record measurements, seller order numbers, belt Hz, or filament notes...",
            "nextIncomplete": "Next Incomplete Step",
            "exportJson": "Export JSON",
            "importJson": "Import JSON",
            "resetBtn": "Reset",
            "allHarnesses": "All (8 Groups)",
            "fullWireTitle": "Full Wire-by-Wire Schedule (Click row to spotlight in 3D · synced with localStorage)",
            "copyBtn": "Copy",
            "copyPlBtn": "Copy PL",
            "colDone": "Done", "colItem": "Part / Description", "colPlate": "Plate", "colSize": "Size (mm)", "colVol": "Vol", "colFiles": "Files",
            "colId": "ID", "colTag": "Tag", "colQty": "Qty", "colTotal": "PLN", "colSearch": "Search",
            "colFeat": "Feature", "colV1": "v1 A3 POC", "colV2": "v2 A2 + Multi-Pen",
        },
        "pl": {
            "brandSub": "v1.0 POC · A3 → A2 · GRBL",
            "verGantry": "v1 · Brama CoreXY",
            "verAxiDraw": "v2 · Ramię AxiDraw A2",
            "ctaSwitchAxiDraw": "Wersja AxiDraw A2 (ramię) ▸",
            "navOverview": "Przegląd",
            "navInstructions": "Instrukcja ▸",
            "navGallery": "Rendery",
            "nav3mf": "Płyty 3MF",
            "navBom": "Lista zakupów",
            "navWiring": "Okablowanie",
            "navFirmware": "Firmware",
            "navV2": "v2",
            "heroKicker": "Otwarty ploter architektoniczny DIY · Bambu Lab A1",
            "heroLead": "Precyzyjny ploter CoreXY (2 osie + podnoszenie pisaka Z). Wszystkie części spakowane ciasno na 2 płytach .3mf dla Bambu Lab A1 (bez podpór). Bezpieczne zasilanie z polskiego gniazdka 240V przez zamknięty zasilacz 12V 5A. Standardowy G-code GRBL (FluidNC).",
            "statTravel": "Pole v1 (A3 → A2)",
            "statRes": "Rozdzielczość",
            "statCore": "Rdzeń kupowany (PL)",
            "statPrint": "Paczka .3mf Bambu A1",
            "ctaStart": "Otwórz instrukcję krok po kroku →",
            "ctaBom": "Lista zakupów PL",
            "cta3mf": "Pobierz płyty .3mf",
            "ctaManual": "USER_MANUAL.md",
            "galleryKicker": "Rendery z OpenSCAD 2026.10",
            "galleryTitle": "Widoki techniczne POC",
            "galleryHint": "Kliknij zdjęcie, aby powiększyć",
            "specsKicker": "Zweryfikowane testami · tests/verify_poc.py",
            "specsTitle": "Specyfikacja i zasada stałego rdzenia",
            "stlsKicker": "Ciasno ułożone · 21 części · 0 podpór · PETG Basic",
            "stlsTitle": "Pliki .3mf Bambu Lab A1 i interaktywny podgląd płyt",
            "plateDlAll": "Pobierz cały projekt 2-płytowy (.3mf)",
            "plateDlOne": "Pobierz wybraną płytę (.3mf)",
            "plateViewTop": "Widok z góry 256×256",
            "plateViewIso": "Widok 3D izo",
            "plateTip": "Najedź lub kliknij część na stole albo na liście, żeby zobaczyć jej wymiar i odhaczyć wydruk.",
            "bomKicker": "Ceny PL 2026 · V-Slot PL · Botland · EBMiA · Allegro",
            "bomTitle": "Interaktywna lista zakupów (Polska)",
            "bomTip": "Wskazówka: pasek GT2 8 m od razu starcza na A3 i przyszłe A2 — kupujesz raz.",
            "filterAll": "Wszystkie (25)",
            "filterCore": "Stały rdzeń",
            "filterPrint": "Filament PETG",
            "filterV2": "Opcja v2",
            "searchBom": "Szukaj części lub frazy PL...",
            "searchStl": "Szukaj pliku STL...",
            "elecKicker": "Gniazdko 230–240V → Zasilacz 12V 5A → MKS DLC32 v2.1",
            "elecTitle": "Schemat elektryczny i wyprowadzenia pinów",
            "fwKicker": "FluidNC v3.x · GRBL 1.1 · USB i Wi-Fi",
            "fwTitle": "Pliki konfiguracyjne i testy G-code",
            "v2Kicker": "Zero wymienianego rdzenia · dopłata +70,80 zł",
            "v2Title": "Rozbudowa v2: co zostaje, co się zmienia i co jest nowe",
            "v2UnchangedTitle": "Zostaje w 100% bez zmian (chronisz cały budżet v1)",
            "v2ChangedTitle": "Dokładnie to zmieniasz w wersji v2",
            "v2NewTitle": "Co nowego zyskujesz w v2",
            "ctaBannerTitle": "Gotowy do składania? Otwórz karuzelę 12 prostych kroków",
            "ctaBannerSub": "Powolne animacje 3D w każdym kroku, prosty opis po polsku po co robisz każdą czynność, realistyczne kable na ramie i zapamiętywanie postępu w localStorage.",
            "animPlay": "▶ Pokaż animację kroku",
            "animPause": "⏸ Pauza animacji",
            "animReplay": "↺ Od nowa",
            "animView3d": "Plan 3D",
            "animViewTop": "Góra",
            "animViewZoom": "Zbliżenie",
            "animModeBench": "Stół — pin po pinie",
            "animModeFrame": "Realne kable na ploterze",
            "goalLabel": "Po co jest ten krok i co dalej:",
            "itemGoalPrefix": "Cel →",
            "checkAll": "Zaznacz stronę",
            "uncheckAll": "Odznacz stronę",
            "prevStep": "← Poprzedni krok",
            "nextStep": "Następny krok →",
            "finished": "Koniec instrukcji!",
            "notesLabel": "Twoje notatki z budowy (zapisywane w localStorage)",
            "notesPlaceholder": "Zapisz pomiary przekątnych, numery zamówień, Hz pasków lub uwagi...",
            "nextIncomplete": "Pierwszy niedokończony krok",
            "exportJson": "Eksport JSON",
            "importJson": "Import JSON",
            "resetBtn": "Resetuj",
            "allHarnesses": "Wszystkie (8 wiązek)",
            "fullWireTitle": "Pełna tabela przewodów (kliknij wiersz, aby podświetlić w 3D · zapisywane w localStorage)",
            "copyBtn": "Kopiuj",
            "copyPlBtn": "Kopiuj PL",
            "colDone": "Gotowe", "colItem": "Część / opis", "colPlate": "Płyta", "colSize": "Wymiar (mm)", "colVol": "Obj.", "colFiles": "Pliki",
            "colId": "ID", "colTag": "Typ", "colQty": "Ilość", "colTotal": "PLN", "colSearch": "Szukaj",
            "colFeat": "Cecha", "colV1": "v1 A3 POC", "colV2": "v2 A2 + 4 pisaki",
        },
    }

    for p in manifest.get("plates", []):
        p["ref_stl"] = f"cad/stl/plate_{p['plate']}_tight.stl"

    return {
        "meta": {
            "name": "A1-Plot CoreXY",
            "version": "v1.0 POC",
            "frameA3": "600 × 540 mm",
            "travelA3": "440 × 320 mm",
            "frameA2": "600 × 840 mm",
            "travelA2": "440 × 620 mm",
            "stepResMm": 0.0125,
            "stepsPerMm": 80.0,
            "deflectionMm": 0.0189,
            "beltGapMm": 2.0,
            "paperSlotMm": 14.0,
            "totalCorePln": 617.50,
            "totalFilamentPln": 35.75,
            "totalV1Pln": 653.25,
            "totalSpoolPln": 672.50,
            "totalV2Pln": 70.80,
            "totalSlicedGrams": manifest.get("total_grams_petg", 653.4),
        },
        "i18n": i18n,
        "bambu3mf": manifest,
        "bom": bom_rows,
        "stls": stls,
        "firmware": firmware_files,
        "gallery": [
            {"img": "docs/images/poc_assembly_a3_iso.png", "title": "A3 POC Isometric Assembly", "titlePl": "Złożenie A3 POC (izometria)", "sub": "600×500 mm 2020 V-Slot · 440×320 mm travel", "subPl": "Rama 600×500 mm V-Slot · pole 440×320 mm"},
            {"img": "docs/images/poc_assembly_top_corexy.png", "title": "Top View — Orthogonal CoreXY", "titlePl": "Widok z góry — paski CoreXY", "sub": "Dual-plane GT2 belts (Z=62 / Z=70 mm)", "subPl": "Dwa poziomy pasków GT2 bez krzyżowania"},
            {"img": "docs/images/poc_toolhead_z_lifter.png", "title": "Toolhead & Gravity-Float Z-Slide", "titlePl": "Głowica i suwak grawitacyjny Z", "sub": "Twin 6 mm shafts, LM6UU, MG90S cam & 90° collet", "subPl": "Wałki 6 mm, LM6UU, krzywka MG90S i uchwyt 90°"},
            {"img": "docs/images/poc_v2_a2_multipen_upgrade.png", "title": "v2 A2 + Passive 4-Pen Dock", "titlePl": "Rozbudowa v2: A2 + dok 4 pisaków", "sub": "Swap only 2× Y-rails (500→800 mm) + angled head", "subPl": "Wymiana tylko 2 szyn Y (500→800 mm) + uchwyt 55°"},
            {"img": "docs/images/bambu_a1_print_plates.png", "title": "2 Tightly Packed Bambu A1 Plates", "titlePl": "2 ciasno ułożone płyty Bambu A1", "sub": "21 part instances · 0 supports · PETG Basic", "subPl": "Wszystkie 21 części · 0 podpór · PETG Basic"},
        ],
        "pinout": [
            ["I2SO Bus (BCK/DATA/WS)", "gpio.16 / 21 / 17", "Internal 74HC595", "Fixed on MKS DLC32 v2.1 PCB", "Szyna I2SO (wewnętrzna)", "Stałe połączenie na płycie"],
            ["Shared Enable (EN)", "i2so.0:high", "All Driver Sockets", "Verify motors hold torque after $X", "Wspólne włączenie (EN)", "Sprawdź opór silników po $X"],
            ["Motor A (Rear-Left, X)", "i2so.1 / i2so.2:high", "J-X (TMC2209 1/16)", "Lower GT2 belt plane (Z = 62 mm)", "Silnik A (tylny-lewy)", "Dolny pasek GT2 (Z = 62 mm)"],
            ["Motor B (Rear-Right, Y)", "i2so.5 / i2so.6:high", "J-Y (TMC2209 1/16)", "Upper GT2 belt plane (Z = 70 mm)", "Silnik B (tylny-prawy)", "Górny pasek GT2 (Z = 70 mm)"],
            ["Spare Z Socket", "i2so.3 / i2so.4", "J-Z (EMPTY in v1)", "Reserved for v3 rotary nib / turret", "Wolne gniazdo Z", "Rezerwa pod v3 (obrót pisaka)"],
            ["MG90S Servo PWM", "gpio.22 (50 Hz)", "Probe/Servo (5V/GND/S)", "1000–1950 µs maps Z = 0..14 mm", "Serwo podnoszenia Z", "1000–1950 µs = ruch 0..14 mm"],
            ["X-Min / Y-Min Limits", "gpio.36:low / 35:low", "X- / Y- headers", "Wire COM → GND, NC → SIG (V EMPTY!)", "Krańcówki X-Min / Y-Min", "COM→GND, NC→SIG (V PUSTY!)"],
        ],
        "wiringHarnesses": wiring_harnesses,
        "v2Upgrade": v2_upgrade,
        "slides": slides,
    }


def assemble_site_dir():
    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)
    SITE_DIR.mkdir(parents=True, exist_ok=True)

    copy_files = [
        ".nojekyll",
        "index.html",
        "instructions.html",
        "404.html",
        "privacy.html",
        "terms.html",
        "corexy-gantry.html",
        "corexy-gantry-instructions.html",
        "axidraw-a2.html",
        "axidraw-a2-instructions.html",
        "polargraph-a2.html",
        "polargraph-a2-instructions.html",
        "README.md",
    ]
    for fn in copy_files:
        src = ROOT / fn
        if src.is_file():
            shutil.copy2(src, SITE_DIR / fn)

    copy_dirs = [
        "assets",
        "bom",
        "docs",
        "electronics",
        "firmware",
        "cad/bambu_a1",
        "cad/stl",
        "cad/parts",
        "cad/axidraw_a2",
        "cad/polargraph_a2",
    ]
    for rel in copy_dirs:
        src = ROOT / rel
        if src.is_dir():
            shutil.copytree(src, SITE_DIR / rel)

    for scad in (ROOT / "cad").glob("*.scad"):
        shutil.copy2(scad, SITE_DIR / "cad" / scad.name)
    for extra in ("cad/build_cad.sh", "cad/pack_bambu_3mf.py", "tests/verify_poc.py", "tests/verify_polargraph.py"):
        src = ROOT / extra
        if src.is_file():
            dst = SITE_DIR / extra
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def main():
    bundle = build_data_bundle()
    out_js = (
        "// Auto-generated by scripts/build_site.py — zero fetch() needed for GitHub Pages.\n"
        "window.PLOTTER_DATA = " + json.dumps(bundle, ensure_ascii=False, indent=2) + ";\n"
    )
    (ROOT / "assets/plotter-data.js").write_text(out_js, encoding="utf-8")

    ax_bundle = build_axidraw_a2_bundle(ROOT, load_stl_stats, snippet)
    ax_js = (
        "// Auto-generated by scripts/build_site.py — A2-AxiDraw CoreXY Cantilever data bundle.\n"
        "window.PLOTTER_DATA = " + json.dumps(ax_bundle, ensure_ascii=False, indent=2) + ";\n"
    )
    (ROOT / "assets/axidraw-a2-data.js").write_text(ax_js, encoding="utf-8")

    pg_bundle = build_polargraph_a2_bundle(ROOT, load_stl_stats, snippet)
    pg_js = (
        "// Auto-generated by scripts/build_site.py — v3 Polargraph A2 data bundle.\n"
        "window.PLOTTER_DATA = " + json.dumps(pg_bundle, ensure_ascii=False, indent=2) + ";\n"
    )
    (ROOT / "assets/polargraph-a2-data.js").write_text(pg_js, encoding="utf-8")

    assemble_site_dir()
    print(
        f"Built assets/plotter-data.js ({len(out_js):,} bytes), "
        f"assets/axidraw-a2-data.js ({len(ax_js):,} bytes), "
        f"assets/polargraph-a2-data.js ({len(pg_js):,} bytes) and assembled _site/ "
        f"({sum(1 for _ in SITE_DIR.rglob('*') if _.is_file())} files)."
    )


if __name__ == "__main__":
    main()
