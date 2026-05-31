import subprocess
import tempfile
import json
from pathlib import Path

from models.step_file import StepFile
from services.cache_manager import CacheManager


APPIMAGE_PATH = Path.home() / "repos-Web" / "visor_step" / "FreeCAD_1.1.0-Linux-x86_64-py311.AppImage"
EXTRACTED_DIR = Path.home() / ".local" / "share" / "stepviewer" / "freecad"


class FreeCADManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._extract_if_needed()

    def _extract_if_needed(self):
        self.freecad_cmd = EXTRACTED_DIR / "squashfs-root" / "usr" / "bin" / "freecadcmd"
        self.freecad_app = EXTRACTED_DIR / "squashfs-root" / "AppRun"

        if self.freecad_cmd.exists():
            return

        EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)

        result = subprocess.run(
            [str(APPIMAGE_PATH), "--appimage-extract"],
            cwd=str(EXTRACTED_DIR),
            capture_output=True,
            text=True,
            timeout=120
        )

    @property
    def is_ready(self) -> bool:
        return self.freecad_cmd.exists()

    def open_file(self, file_path: Path) -> bool:
        if not self.freecad_app.exists():
            return False

        try:
            subprocess.Popen(
                [str(self.freecad_app), str(file_path)],
                start_new_session=True
            )
            return True
        except Exception:
            return False


class ThumbnailGenerator:
    def __init__(self, cache_manager: CacheManager):
        self.cache = cache_manager
        self.freecad = FreeCADManager()

    def generate_thumbnail(self, step_file: StepFile, size: int = 256) -> Path | None:
        cached = self.cache.get_cached_thumbnail(step_file.path, step_file.mtime)
        if cached:
            return cached

        if not self.freecad.is_ready:
            return None

        with tempfile.TemporaryDirectory() as tmpdir:
            mesh_path = Path(tmpdir) / "mesh.json"
            tmp_path = Path(tmpdir) / "output.png"

            script = f'''
import json
import FreeCAD
import Import
import Part

palette = [
    [78, 140, 235], [230, 126, 34], [46, 204, 113], [155, 89, 182],
    [241, 196, 15], [231, 76, 60], [26, 188, 156], [149, 165, 166],
]

doc = FreeCAD.newDocument()
try:
    Import.insert(r"{step_file.path.as_posix()}", doc.Name)
    candidates = [
        obj for obj in doc.Objects
        if getattr(obj, "TypeId", "").startswith("Part::")
        and hasattr(obj, "Shape")
        and not obj.Shape.isNull()
        and len(obj.Shape.Faces) > 0
    ]
except Exception:
    candidates = []

if not candidates:
    shape = Part.Shape()
    shape.read(r"{step_file.path.as_posix()}")
    candidates = [type("ShapeHolder", (), {{"Shape": shape, "Color": None}})()]

max_faces = 50000

all_vertices = []
all_faces = []
face_colors = []
bounds = []

for object_index, obj in enumerate(candidates):
    shape = obj.Shape
    verts, faces = shape.tessellate(0.8)
    if not verts or not faces:
        continue

    face_budget = max(1000, max_faces // max(1, len(candidates)))
    if len(faces) > face_budget:
        step = max(1, len(faces) // face_budget)
        faces = faces[::step][:face_budget]

    color = getattr(obj, "Color", None)
    if color and len(color) >= 3:
        rgb = [int(max(0, min(255, c * 255))) for c in color[:3]]
    elif len(candidates) > 1:
        rgb = palette[object_index % len(palette)]
    else:
        rgb = palette[0]

    if len(candidates) > 1 and max(rgb) - min(rgb) < 8 and sum(rgb) > 720:
        rgb = palette[object_index % len(palette)]

    used = sorted(set(i for face in faces for i in face[:3]))
    index = {{old: new + len(all_vertices) for new, old in enumerate(used)}}
    all_vertices.extend([[verts[i].x, verts[i].y, verts[i].z] for i in used])

    for face in faces:
        if len(face) >= 3:
            all_faces.append([index[i] for i in face[:3]])
            face_colors.append(rgb)

    box = shape.BoundBox
    bounds.append([box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax])

if not all_vertices or not all_faces:
    raise RuntimeError("No mesh data extracted")

bbox = [
    min(b[0] for b in bounds), min(b[1] for b in bounds), min(b[2] for b in bounds),
    max(b[3] for b in bounds), max(b[4] for b in bounds), max(b[5] for b in bounds),
]

data = {{
    "vertices": all_vertices,
    "faces": all_faces,
    "face_colors": face_colors,
    "bbox": bbox,
}}

with open(r"{mesh_path.as_posix()}", "w") as f:
    json.dump(data, f)

print("MESH_OK")
'''

            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(script)
                script_path = f.name

            try:
                result = subprocess.run(
                    [str(self.freecad.freecad_cmd), script_path],
                    capture_output=True,
                    text=True,
                    timeout=90
                )

                if "MESH_OK" in result.stdout and mesh_path.exists():
                    self._render_mesh(mesh_path, tmp_path, size)

                if tmp_path.exists():
                    with open(tmp_path, 'rb') as f:
                        thumbnail_data = f.read()

                    self.cache.save_thumbnail(step_file.path, thumbnail_data)
                    return self.cache.get_cached_thumbnail(step_file.path, step_file.mtime)

            except subprocess.TimeoutExpired:
                pass
            except Exception:
                pass
            finally:
                Path(script_path).unlink(missing_ok=True)

        return None

    def _render_mesh(self, mesh_path: Path, output_path: Path, size: int):
        import math
        import numpy as np
        from PIL import Image

        with open(mesh_path, "r") as f:
            data = json.load(f)

        vertices = data.get("vertices", [])
        faces = data.get("faces", [])
        face_colors = data.get("face_colors", [])
        bbox = data.get("bbox")

        if not vertices or not faces:
            return

        if bbox:
            xmin, ymin, zmin, xmax, ymax, zmax = bbox
        else:
            xs = [v[0] for v in vertices]
            ys = [v[1] for v in vertices]
            zs = [v[2] for v in vertices]
            xmin, xmax = min(xs), max(xs)
            ymin, ymax = min(ys), max(ys)
            zmin, zmax = min(zs), max(zs)

        cx = (xmin + xmax) / 2
        cy = (ymin + ymax) / 2
        cz = (zmin + zmax) / 2

        azim = math.radians(-45)
        elev = math.radians(25)
        cos_a, sin_a = math.cos(azim), math.sin(azim)
        cos_e, sin_e = math.cos(elev), math.sin(elev)

        projected = []
        for x, y, z in vertices:
            x -= cx
            y -= cy
            z -= cz
            xr = x * cos_a - y * sin_a
            yr = x * sin_a + y * cos_a
            zr = z
            ye = yr * cos_e - zr * sin_e
            ze = yr * sin_e + zr * cos_e
            projected.append((xr, ye, ze))

        xs = [p[0] for p in projected]
        ys = [p[1] for p in projected]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)
        margin = size * 0.08
        scale = (size - margin * 2) / span
        px_center = size / 2
        py_center = size / 2

        screen = [
            (px_center + x * scale, py_center - y * scale, z)
            for x, y, z in projected
        ]

        light = self._normalize((0.35, -0.55, 0.75))
        default_base = (78, 140, 235)

        color_buffer = np.full((size, size, 3), 238, dtype=np.uint8)
        z_buffer = np.full((size, size), -np.inf, dtype=np.float32)

        for face_index, face in enumerate(faces):
            if len(face) < 3:
                continue

            i1, i2, i3 = face[:3]
            p1 = screen[i1]
            p2 = screen[i2]
            p3 = screen[i3]

            min_x = max(0, int(math.floor(min(p1[0], p2[0], p3[0]))))
            max_x = min(size - 1, int(math.ceil(max(p1[0], p2[0], p3[0]))))
            min_y = max(0, int(math.floor(min(p1[1], p2[1], p3[1]))))
            max_y = min(size - 1, int(math.ceil(max(p1[1], p2[1], p3[1]))))

            if min_x > max_x or min_y > max_y:
                continue

            denom = ((p2[1] - p3[1]) * (p1[0] - p3[0]) +
                     (p3[0] - p2[0]) * (p1[1] - p3[1]))
            if abs(denom) < 1e-8:
                continue

            yy, xx = np.mgrid[min_y:max_y + 1, min_x:max_x + 1]
            w1 = ((p2[1] - p3[1]) * (xx - p3[0]) +
                  (p3[0] - p2[0]) * (yy - p3[1])) / denom
            w2 = ((p3[1] - p1[1]) * (xx - p3[0]) +
                  (p1[0] - p3[0]) * (yy - p3[1])) / denom
            w3 = 1 - w1 - w2
            inside = (w1 >= -0.001) & (w2 >= -0.001) & (w3 >= -0.001)

            if not inside.any():
                continue

            z = w1 * p1[2] + w2 * p2[2] + w3 * p3[2]
            region_z = z_buffer[min_y:max_y + 1, min_x:max_x + 1]
            visible = inside & (z > region_z)

            if not visible.any():
                continue

            v1 = vertices[i1]
            v2 = vertices[i2]
            v3 = vertices[i3]
            normal = self._normalize(self._cross(self._sub(v2, v1), self._sub(v3, v1)))
            shade = max(0.35, min(1.0, 0.45 + 0.55 * abs(self._dot(normal, light))))
            base = face_colors[face_index] if face_index < len(face_colors) else default_base
            color = np.array([max(0, min(255, int(c * shade))) for c in base[:3]], dtype=np.uint8)

            region_color = color_buffer[min_y:max_y + 1, min_x:max_x + 1]
            region_color[visible] = color
            region_z[visible] = z[visible]

        Image.fromarray(color_buffer, "RGB").save(output_path)

    def _sub(self, a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def _cross(self, a, b):
        return (
            a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0],
        )

    def _dot(self, a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    def _normalize(self, v):
        import math

        length = math.sqrt(self._dot(v, v))
        if length <= 1e-12:
            return (0, 0, 1)
        return (v[0] / length, v[1] / length, v[2] / length)
