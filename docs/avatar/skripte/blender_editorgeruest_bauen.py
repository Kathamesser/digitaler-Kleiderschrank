# Sharely: Baut aus avatar_shapekeys.blend (alle 547 Shape Keys)
#   1. Avatar_Editorgeruest.glb  -> Auswahl für den Web-Editor (siehe regler-auswahl.md)
#   2. Avatar_Aussehen_spaeter/  -> alle übrigen Shape Keys als .blend für später
# Linke/rechte Regler (l-/r-) werden im Editorgerüst zu einem Key zusammengelegt.
# Aufruf in Blender (Scripting-Tab: Open > diese Datei > Run Script) oder:
#   blender -b --python docs/avatar/skripte/blender_editorgeruest_bauen.py
# Die Pfade ergeben sich aus dem Repo, das Skript läuft also auf jedem Rechner mit
# einem Clone. Erklärung der Dateien: Sharely_programm/assets/avatar/README.md

import bpy
import os
import re
import numpy as np

SKRIPT_NAME = "blender_editorgeruest_bauen.py"


def repo_ordner():
    """Sucht den Repo-Ordner über den Speicherort dieses Skripts."""
    kandidaten = []
    for t in bpy.data.texts:   # Start aus dem Scripting-Tab
        if t.filepath and os.path.basename(bpy.path.abspath(t.filepath)) == SKRIPT_NAME:
            kandidaten.append(bpy.path.abspath(t.filepath))
    try:                       # Start mit blender --python
        kandidaten.append(os.path.abspath(__file__))
    except NameError:
        pass
    for k in kandidaten:
        repo = os.path.normpath(os.path.join(os.path.dirname(k), "..", "..", ".."))
        if os.path.isdir(os.path.join(repo, "Sharely_programm", "assets", "avatar")):
            return repo
    raise RuntimeError("Repo nicht gefunden. Bitte das Skript aus docs/avatar/skripte/ im Repo-Clone öffnen.")


ASSET_DIR = os.path.join(repo_ordner(), "Sharely_programm", "assets", "avatar")
WERKSTATT = os.path.join(ASSET_DIR, "werkstatt")
SOURCE = os.path.join(WERKSTATT, "avatar_shapekeys.blend")
GLB_PATH = os.path.join(ASSET_DIR, "Avatar_Editorgeruest.glb")
LATER_DIR = os.path.join(WERKSTATT, "Avatar_Aussehen_spaeter")   # nicht im Repo (.gitignore)
LATER_BLEND = os.path.join(LATER_DIR, "Avatar_Aussehen_spaeter.blend")

MACRO = ["gender", "age", "weight", "muscle", "height", "bodyproportions"]
SINGLE = [  # Regler ohne Seite (jeweils min_ und max_)
    "torso_scale-horiz-decr-incr", "torso_scale-depth-decr-incr", "torso_scale-vert-decr-incr",
    "torso_vshape-decr-incr", "torso_muscle-pectoral-decr-incr", "torso_muscle-dorsi-decr-incr",
    "hip_scale-horiz-decr-incr", "hip_scale-depth-decr-incr", "hip_scale-vert-decr-incr",
    "hip_waist-down-up", "stomach_pregnant-decr-incr", "buttocks_volume-decr-incr",
    "breast_breastsize", "breast_breastfirmness", "breast_trans-down-up",
    "armslegs_upperlegs-height-decr-incr", "armslegs_lowerlegs-height-decr-incr",
]
# Bewusst aussortiert (bleiben in Avatar_Aussehen_spaeter), Entscheidung Christian 12.10.2026:
EXCLUDE = [
    "max_bodyshapes_elvs-fem-adrenal",  # wirkt unnatürlich
    "max_bodyshapes_elvs-man-adrenal",
]
# Figurtypen bekommen verständliche, stabile Namen (Anzeige-Texte stehen in AVATAR-REGLER.md)
RENAME = {
    "fem-apple": "frau_apfel", "fem-diamond": "frau_raute",
    "fem-full-hourglass": "frau_sanduhr-kurvig", "fem-neat-hourglass": "frau_sanduhr-schlank",
    "fem-invert-triangle": "frau_v-form", "fem-lean-column": "frau_saeule",
    "fem-liver": "frau_bauchbetont", "fem-ovary": "frau_birne-kraeftig",
    "fem-rectangle": "frau_rechteck", "fem-thyroid": "frau_vollschlank", "fem-triangle": "frau_birne",
    "man-apple": "mann_apfel", "man-gonadal": "mann_hueftbetont",
    "man-invert-triangle": "mann_v-form", "man-lean-column": "mann_saeule",
    "man-liver": "mann_bauchbetont", "man-rectangle": "mann_rechteck",
    "man-thyroid": "mann_vollschlank", "man-trapezoid": "mann_trapez", "man-triangle": "mann_birne",
}
SIDED = [  # armslegs_l-... und armslegs_r-... werden zusammengelegt
    "foot-scale-decr-incr", "upperarm-fat-decr-incr", "upperleg-fat-decr-incr",
    "lowerleg-fat-decr-incr", "leg-valgus-decr-incr",
]

bpy.ops.wm.open_mainfile(filepath=SOURCE)
src = bpy.data.objects["Avatar"]
keys = src.data.shape_keys.key_blocks
names = [k.name for k in keys][1:]
n = len(src.data.vertices)


def co(key_name):
    a = np.empty(n * 3, dtype=np.float32)
    keys[key_name].data.foreach_get("co", a)
    return a


basis = co("Basis")

# --- Auswahl bestimmen --------------------------------------------------------
plain = []
for m in MACRO + SINGLE:
    plain += [d + "_" + m for d in ("min", "max") if d + "_" + m in keys]
plain += [k for k in names if re.match(r"(min|max)_measure_", k)]
plain += [k for k in names if k.startswith("max_bodyshapes_") and k not in EXCLUDE]
merged = []   # (neuer Name, linker Key, rechter Key)
for s in SIDED:
    for d in ("min", "max"):
        merged.append(("%s_armslegs_%s" % (d, s),
                       "%s_armslegs_l-%s" % (d, s), "%s_armslegs_r-%s" % (d, s)))
missing = [k for k in plain if k not in keys] + [x for _, l, r in merged for x in (l, r) if x not in keys]
if missing:
    raise RuntimeError("Fehlende Shape Keys: " + ", ".join(missing))
used = set(plain) | {x for _, l, r in merged for x in (l, r)}
later = [k for k in names if k not in used]

# Deltas vorab sichern, bevor Keys gelöscht werden
def shown_name(k):
    if k.startswith("max_bodyshapes_elvs-"):
        return "max_figur_" + RENAME[k[len("max_bodyshapes_elvs-"):]]
    return k


editor_data = [(shown_name(k), co(k)) for k in plain]
editor_data += [(name, co(l) + co(r) - basis) for name, l, r in merged]
later_data = [(k, co(k)) for k in later]


def build(name, data):
    obj = src.copy()
    obj.data = src.data.copy()
    obj.name = name
    bpy.context.scene.collection.objects.link(obj)
    obj.shape_key_clear()
    obj.shape_key_add(name="Basis", from_mix=False)
    for key_name, coords in data:
        key = obj.shape_key_add(name=key_name, from_mix=False)
        key.data.foreach_set("co", coords)
        key.value = 0.0   # Startwert: neutrale Figur (figur_default); sonst landet 1 im GLB
    return obj


editor = build("Avatar_Editorgeruest", editor_data)
aussehen = build("Avatar_Aussehen_spaeter", later_data)
bpy.data.objects.remove(src)

# --- 1. GLB für den Editor ------------------------------------------------------
for o in bpy.data.objects:
    o.select_set(o == editor)
bpy.context.view_layer.objects.active = editor
# Glatt schattieren: sonst teilt der Export jede Fläche in eigene Vertices (4x so groß)
for p in editor.data.polygons:
    p.use_smooth = True
# Drehung vom OBJ-Import in die Vertices übernehmen, damit der Knoten im GLB neutral ist
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.export_scene.gltf(
    filepath=GLB_PATH, export_format="GLB", use_selection=True,
    export_morph=True, export_morph_normal=False, export_apply=False,
)

# --- 2. Rest für später ----------------------------------------------------------
os.makedirs(LATER_DIR, exist_ok=True)
bpy.data.objects.remove(editor)
for img in bpy.data.images:   # Texturpfad relativ zum Unterordner anpassen
    if img.filepath.startswith("//textures"):
        img.filepath = "//../" + img.filepath[2:]
bpy.ops.wm.save_as_mainfile(filepath=LATER_BLEND, relative_remap=False)
with open(os.path.join(LATER_DIR, "Shape_Keys_Liste.txt"), "w", encoding="utf-8") as f:
    f.write("Shape Keys in Avatar_Aussehen_spaeter.blend (%d)\n" % len(later))
    f.write("Quelle: Sharely_programm/assets/avatar/werkstatt/avatar_shapekeys.blend, Basis = figur_default\n\n")
    f.write("\n".join(later) + "\n")

print("Editorgerüst: %d Shape Keys -> %s" % (len(editor_data), GLB_PATH))
print("Für später: %d Shape Keys -> %s" % (len(later), LATER_BLEND))
