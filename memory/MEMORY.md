# StepViewer - Memoria del Proyecto

## Resumen

**Nombre:** StepViewer
**Tipo:** Aplicacion de escritorio Python/PySide6
**Proposito:** Explorar carpetas con archivos `.step`/`.stp` ver previews 3D, renombrar, eliminar, copiar ruta y abrir en FreeCAD.
**Repositorio:** https://github.com/picli3/step-viewer
**Release:** v0.1.0-beta

## Problema Original

El usuario necesitaba identificar archivos `.step` sin tener que abrirlos uno por uno en FreeCAD, lo cual era lento. Queria una app de escritorio que mostrara previews visuales de los modelos 3D.

## Restricciones del Entorno

- **Linux** (principal)
- **FreeCAD como AppImage** (para evitar conflictos con KiCad en el sistema)
- **No se puede usar FreeCAD como biblioteca Python normal** (el AppImage no permite `import FreeCADGui` en modo console)
- **No se puede instalar xvfb** (sin sudo, no disponible)
- **No se puede instalar python-occ** (no disponible para Python 3.12)

## Arquitectura de Thumbnail Generation

La renderizacion 3D no usa FreeCAD directamente para generar imagens. En cambio:

1. `freecadcmd` extraido del AppImage lee el STEP via `Part.Shape().read()` o `Import.insert()`
2. Se tessela a triangulos con `shape.tessellate(0.8)`
3. Los vertices, caras y colores se serializan a JSON
4. Python (numpy + Pillow) renderiza la malla con z-buffer propio
5. Se aplica shading con luz direccional

**Ruta FreeCAD AppImage:** `/home/maykol/repos-Web/visor_step/FreeCAD_1.1.0-Linux-x86_64-py311.AppImage`
**FreeCAD extraido en:** `~/.local/share/stepviewer/freecad/`

## Colores en STEPs

- FreeCAD en modo console expone `obj.Color` si es `App::Part` o similar
- Si el STEP no tiene colores reales, se aplica paleta automatica por pieza/objeto
- La paleta es: azul, naranja, verde, morado, amarillo, rojo, turquesa, gris

## Estructura del Proyecto

```
visor_step/
├── main.py                   # Entry point con soporte CLI (carpeta como argumento)
├── requirements.txt          # PySide6, Pillow, numpy
├── README.md                 # Documentacion completa
├── .gitignore
├── FreeCAD_1.1.0...AppImage  # FreeCAD para thumbnails y apertura
├── models/
│   └── step_file.py          # Dataclass StepFile
├── services/
│   ├── cache_manager.py      # SQLite cache en ~/.local/share/stepviewer/
│   ├── step_scanner.py       # Escanea carpeta por archivos .step/.stp
│   └── thumbnail_gen.py      # Genera thumbnails con FreeCAD + render propio
├── ui/
│   ├── main_window.py        # Ventana principal, toolbar, menu
│   ├── file_grid.py          # Grid responsivo (calcula columnas dinamicas)
│   ├── file_card.py          # Tarjeta con preview y botones icono
│   └── file_list_item.py     # Fila para vista lista
└── utils/
    └── freecad_runner.py     # Abre .step en FreeCAD AppImage
```

## Funcionalidades Implementadas

- [x] Seleccionar carpeta con file picker nativo
- [x] Vista grid responsiva (columnas segun ancho de ventana)
- [x] Vista lista
- [x] Preview 3D solida coloreada (render propio con numpy/Pillow)
- [x] Ordenar por nombre/fecha/tamano
- [x] Abrir en FreeCAD (icono)
- [x] Renombrar archivo (icono)
- [x] Eliminar a papelera (icono)
- [x] Copiar ruta completa al portapapeles (icono)
- [x] Drag & drop de carpetas
- [x] Barra de progreso para generacion de thumbnails
- [x] Cache con invalidacion por mtime
- [x] Soporte CLI: `python3 main.py /ruta/carpeta`

## Dependencias Python

```
PySide6    # GUI
Pillow     # Renderizado de imagenes
numpy      # Z-buffer y calculos geometricos
```

## Limitaciones Conocidas

1. **Solo Linux** - no hay soporte oficial Windows/macOS
2. **Nombre AppImage fijo en codigo** - debe ser `FreeCAD_1.1.0-Linux-x86_64-py311.AppImage`
3. **Preview no es captura del viewport de FreeCAD** - es un render propio desde malla tesselada
4. **Modelos muy densos** pueden verse cargados; se limita a 50.000 caras
5. **Sin instalador** - solo copia directa del proyecto
6. **Sin soporte batch** - solo acciones sobre un archivo a la vez

## Comandos Utiles

```bash
# Regenerar thumbnails
rm -rf ~/.local/share/stepviewer/thumbnails ~/.local/share/stepviewer/cache.db

# Forzar re-extraccion de FreeCAD
rm -rf ~/.local/share/stepviewer/freecad

# Ver cache
ls -la ~/.local/share/stepviewer/

# Push y crear release
git push origin main
git tag v0.2.0-beta
git push origin v0.2.0-beta
gh release create v0.2.0-beta --repo picli3/step-viewer
```

## Decisiones Importantes

1. **No usar FreeCAD headless para render** - porque `freecadcmd` no permite `FreeCADGui` en console mode
2. **Z-buffer propio con numpy** - para evitar dependencia de matplotlib (ya removido)
3. **Palette de colores automatica** - cuando el STEP no trae colores reales por pieza
4. **AppImage extraido a ~/.local** - para no instalar FreeCAD en el sistema y evitar conflictos con KiCad

## Issues Pendientes / Mejoras Futuras

- Selector de modo color (Original / Auto / Azul fijo)
- Selector de angulo de vista (isometrico 25/-45, frente, lateral, top)
- Mas informacion en preview (cantidad de piezas, volumen, area)
- Integracion con KiCad para buscar footprints relacionados
- Posible soporte Windows/macOS con adaptaciones de ruta AppImage
- Instalador / paquete .deb

## Contexto del Usuario

- Usa **Linux**
- Tiene **KiCad** instalado (y FreeCAD AppImage para evitar conflictos)
- Trabaja con archivos STEP/STP de componentes electronicos
- Quiere facilitar la identificacion de modelos sin abrir FreeCAD manualmente
- Le interesa la integracion con KiCad (copiar ruta para 3D models)