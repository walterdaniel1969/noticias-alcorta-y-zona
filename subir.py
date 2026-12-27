#!/usr/bin/env python3
"""Sube una primicia del dueño al buzón; GitHub la publica sola en el portal.

  git clone -q --depth 1 --single-branch -b buzon https://github.com/walterdaniel1969/noticias-alcorta-y-zona buzon
  cd buzon && python3 subir.py nota.json foto.png   (o video.mp4: saca la foto y pone el video solo)

nota.json: {"id","categoria","titular","bajada","parrafos":[...],"alt","pie","foto_de","fuente","redes":true|false,"segundo":0.5}
  Obligatorios: titular, parrafos, redes. id, bajada y pie se completan solos.
  Con foto arma además la placa común e imprime PLACA <link>: eso va a redes, al instante (pedido del dueño 27/12/2026).
  Solo si el dueño pide Reel: "reel": true, "titular_corto" y "carteles" (hasta 3) -> REEL <link>. Ver GUIA.md, sección 7.
  id: minúsculas, números y guiones. redes=false si el dueño ya la subió a sus redes.
"""
import glob, json, os, re, subprocess, sys, tempfile, unicodedata
from PIL import Image, ImageOps

sys.argv[1:] = [os.path.abspath(a) for a in sys.argv[1:]]
os.chdir(os.path.dirname(os.path.abspath(__file__)))
nota = json.load(open(sys.argv[1], encoding="utf-8"))
if not nota.get("titular") or not nota.get("parrafos"): sys.exit("falta titular o parrafos")
if not nota.get("id"):
    t = unicodedata.normalize("NFKD", nota["titular"].lower()).encode("ascii", "ignore").decode()
    nota["id"] = re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:90].strip("-")
nota.setdefault("bajada", re.split(r"(?<=[.!?])\s", nota["parrafos"][-1])[0])
nota.setdefault("categoria", "Región")
ID = nota["id"]
if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", ID): sys.exit("id inválido")
for k in ("titular", "bajada", "parrafos"):
    if not nota.get(k): sys.exit("falta " + k)
if not isinstance(nota.get("redes"), bool): sys.exit("redes debe ser true o false")
nota["foto"] = f"img/notas/{ID}.jpg"

FOTO, VIDEO = sys.argv[2], None
if FOTO.lower().endswith((".mp4", ".mov", ".m4v", ".webm")):
    tmp = tempfile.mkdtemp(); VIDEO = tmp + "/v.mp4"; foto = tmp + "/f.png"
    base = ["ffmpeg", "-v", "error", "-y"]
    subprocess.run([*base, "-ss", str(nota.get("segundo", 0.5)), "-i", FOTO, "-frames:v", "1", foto], check=True)
    subprocess.run([*base, "-i", FOTO, "-vf", "scale='min(1080,iw)':-2,fps=30", "-c:v", "libx264", "-preset", "ultrafast",
                    "-crf", "27", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", VIDEO], check=True)
    FOTO = foto; nota.setdefault("foto_de", "captura de video")

def git(*a, ok=True):
    return subprocess.run(["git", *a], check=ok, text=True, capture_output=True)

rama = git("branch", "--show-current").stdout.strip()
for i in range(3):
    # Quedan solo las últimas 5: el buzón tiene que seguir liviano
    hechas = sorted(glob.glob("notas/*.json"), key=lambda r: json.load(open(r, encoding="utf-8")).get("orden", 0))
    for r in hechas[:-4]:
        for x in (".json", ".jpg", ".mp4"): os.path.exists(r[:-5] + x) and os.remove(r[:-5] + x)
    hechas = hechas[-4:]
    nota["orden"] = 1 + max([json.load(open(r, encoding="utf-8")).get("orden", 0) for r in hechas] or [0])
    ImageOps.exif_transpose(Image.open(FOTO)).convert("RGB").save(f"notas/{ID}.jpg", "JPEG", quality=90)
    if VIDEO: open(f"notas/{ID}.mp4", "wb").write(open(VIDEO, "rb").read())
    json.dump(nota, open(f"notas/{ID}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    git("add", "-A", "notas"); git("commit", "-q", "-m", "[CF-Pages-Skip] Primicia: " + nota["titular"][:70])
    r = git("push", "-q", "origin", "HEAD:" + rama, ok=False)
    if r.returncode == 0: break
    git("fetch", "-q", "--depth", "1", "origin", rama); git("reset", "-q", "--hard", "FETCH_HEAD")
else:
    sys.exit("No se pudo subir: " + r.stderr)
print("EN CAMINO https://noticiasalcortayzona.com/notas/" + ID, flush=True)
sha = git("rev-parse", "HEAD").stdout.strip()
print(f"MEDIA https://raw.githubusercontent.com/walterdaniel1969/noticias-alcorta-y-zona/{sha}/notas/{ID}.{'mp4' if VIDEO else 'jpg'}", flush=True)

if not VIDEO:
    try:  # el portal ya salió: si la placa falla, en redes va MEDIA
        t = tempfile.mkdtemp(); url = git("remote", "get-url", "origin").stdout.strip()
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--single-branch", "-b", "main", "--filter=blob:none", "--no-checkout", url, t], check=True)
        subprocess.run(["git", "-C", t, "sparse-checkout", "set", "--no-cone", "/herramientas/redes/*.py", "/herramientas/redes/logo.png", "/herramientas/redes/fuentes/"], check=True)
        subprocess.run(["git", "-C", t, "checkout", "-q", "main"], check=True)
        sys.path.insert(0, t + "/herramientas/redes")
        import datetime, generar
        h = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
        dias = "Lunes Martes Miércoles Jueves Viernes Sábado Domingo".split()
        meses = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
        n = dict(nota, foto=os.path.abspath(f"notas/{ID}.jpg"), fecha=f"{dias[h.weekday()]} {h.day} de {meses[h.month - 1]} de {h.year}")
        if nota.get("reel"):
            generar.reel_de_nota(n, t + "/reel.mp4")
            print("REEL " + generar.subir_reel(t + "/reel.mp4", ID))
        else:
            generar.placa(n, t + "/placa.jpg")
            print("PLACA " + generar.subir_reel(t + "/placa.jpg", ID))
    except Exception as e:
        print("SIN PLACA, usar MEDIA en redes:", e)
