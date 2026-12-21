#!/usr/bin/env python3
"""Sube una primicia del dueño al buzón; GitHub la publica sola en el portal.

  git clone -q --depth 1 --single-branch -b buzon https://github.com/walterdaniel1969/noticias-alcorta-y-zona buzon
  cd buzon && python3 subir.py nota.json foto.png

nota.json: {"id","categoria","titular","bajada","parrafos":[...],"alt","pie","foto_de","fuente","redes":true|false}
  id: minúsculas, números y guiones. redes=false si el dueño ya la subió a sus redes.
"""
import glob, json, os, re, subprocess, sys
from PIL import Image, ImageOps

os.chdir(os.path.dirname(os.path.abspath(__file__)))
nota = json.load(open(sys.argv[1], encoding="utf-8"))
ID = nota["id"]
if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", ID): sys.exit("id inválido")
for k in ("titular", "bajada", "parrafos"):
    if not nota.get(k): sys.exit("falta " + k)
if not isinstance(nota.get("redes"), bool): sys.exit("redes debe ser true o false")
nota["foto"] = f"img/notas/{ID}.jpg"

def git(*a, ok=True):
    return subprocess.run(["git", *a], check=ok, text=True, capture_output=True)

rama = git("branch", "--show-current").stdout.strip()
for i in range(3):
    # Quedan solo las últimas 5: el buzón tiene que seguir liviano
    hechas = sorted(glob.glob("notas/*.json"), key=lambda r: json.load(open(r, encoding="utf-8")).get("orden", 0))
    for r in hechas[:-4]:
        os.remove(r); os.path.exists(r[:-5] + ".jpg") and os.remove(r[:-5] + ".jpg")
    nota["orden"] = 1 + max([json.load(open(r, encoding="utf-8")).get("orden", 0) for r in hechas] or [0])
    ImageOps.exif_transpose(Image.open(sys.argv[2])).convert("RGB").save(f"notas/{ID}.jpg", "JPEG", quality=90)
    json.dump(nota, open(f"notas/{ID}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    git("add", "-A", "notas"); git("commit", "-q", "-m", "[CF-Pages-Skip] Primicia: " + nota["titular"][:70])
    r = git("push", "-q", "origin", "HEAD:" + rama, ok=False)
    if r.returncode == 0: break
    git("fetch", "-q", "--depth", "1", "origin", rama); git("reset", "-q", "--hard", "FETCH_HEAD")
else:
    sys.exit("No se pudo subir: " + r.stderr)
print("EN CAMINO https://noticiasalcortayzona.com/notas/" + ID)
