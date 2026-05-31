# StepViewer

Aplicacion de escritorio en Python para explorar carpetas con archivos `.step`, `.stp`, `.STEP` y `.STP`, ver una previsualizacion 3D, renombrar, eliminar y abrir modelos con FreeCAD.

El objetivo es evitar abrir cada archivo manualmente en FreeCAD solo para saber de que pieza se trata.

## Caracteristicas

- Seleccionar una carpeta con archivos STEP/STP.
- Vista en cuadricula responsiva.
- Vista en lista.
- Previsualizacion 3D solida y coloreada generada automaticamente.
- Ordenar por nombre, fecha o tamano.
- Abrir un archivo directamente en FreeCAD.
- Copiar la ruta completa del archivo para usarla en KiCad u otra aplicacion.
- Renombrar archivos.
- Mover archivos a la papelera.
- Cache de thumbnails para no regenerarlos cada vez.
- Soporte para abrir una carpeta desde la linea de comandos.

## Como Funciona

StepViewer usa FreeCAD de forma aislada desde un AppImage.

El flujo para generar un preview es:

1. La aplicacion detecta archivos `.step`/`.stp` en la carpeta seleccionada.
2. Usa `freecadcmd` extraido desde el AppImage para leer la geometria del archivo.
3. FreeCAD convierte el STEP en una malla de triangulos.
4. Python renderiza esa malla como una imagen solida usando `numpy` y `Pillow`.
5. Si el STEP trae colores por pieza, intenta usarlos. Si no, aplica una paleta automatica para distinguir partes.
6. La imagen se guarda en cache.

No se instala FreeCAD en el sistema. Esto evita conflictos con KiCad u otras aplicaciones CAD.

## Requisitos

### Sistema Operativo

Probado principalmente en Linux.

Windows y macOS no estan soportados oficialmente todavia, aunque la interfaz con PySide6 podria adaptarse despues.

### Dependencias del Sistema

Necesitas:

- Python 3.10 o superior.
- `pip`.
- Un FreeCAD AppImage compatible con Linux.

No es necesario instalar FreeCAD con `apt`.

### Dependencias Python

Estan en `requirements.txt`:

```txt
PySide6
Pillow
numpy
```

## Estructura Esperada

El AppImage debe estar en la raiz del proyecto con este nombre:

```bash
FreeCAD_1.1.0-Linux-x86_64-py311.AppImage
```

Estructura del proyecto:

```bash
visor_step/
├── main.py
├── README.md
├── requirements.txt
├── FreeCAD_1.1.0-Linux-x86_64-py311.AppImage
├── models/
├── services/
├── ui/
└── utils/
```

## Instalacion en Otra Computadora

### 1. Copiar el Proyecto

Copia toda la carpeta `visor_step` a la otra computadora.

Asegurate de incluir el AppImage de FreeCAD:

```bash
FreeCAD_1.1.0-Linux-x86_64-py311.AppImage
```

### 2. Entrar al Proyecto

```bash
cd /ruta/a/visor_step
```

### 3. Dar Permisos al AppImage

```bash
chmod +x FreeCAD_1.1.0-Linux-x86_64-py311.AppImage
```

### 4. Crear un Entorno Virtual

Recomendado para no mezclar dependencias con el sistema:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 5. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 6. Ejecutar la Aplicacion

```bash
python3 main.py
```

Tambien puedes abrir una carpeta directamente:

```bash
python3 main.py /ruta/a/carpeta/con/modelos-step
```

Ejemplo:

```bash
python3 main.py /home/maykol/Temporal/3d-model
```

## Primer Uso

En el primer uso, StepViewer extrae internamente el AppImage de FreeCAD en:

```bash
~/.local/share/stepviewer/freecad/
```

Esto puede tardar un poco la primera vez.

Despues de eso, usa la version extraida para ejecutar `freecadcmd` mas rapido.

## Cache

Los thumbnails y la base de datos de cache se guardan en:

```bash
~/.local/share/stepviewer/
```

Contenido principal:

```bash
~/.local/share/stepviewer/
├── cache.db
├── thumbnails/
└── freecad/
```

Si quieres limpiar todo el cache:

```bash
rm -rf ~/.local/share/stepviewer/thumbnails
rm -f ~/.local/share/stepviewer/cache.db
```

Si quieres forzar la reextraccion de FreeCAD:

```bash
rm -rf ~/.local/share/stepviewer/freecad
```

## Uso de la Aplicacion

### Abrir Carpeta

Usa:

```text
File -> Open Folder
```

Tambien puedes arrastrar una carpeta sobre la ventana.

### Cambiar Vista

En la barra superior:

```text
View: Grid / List
```

### Ordenar Archivos

En la barra superior:

```text
Sort by: Name / Date / Size
```

### Acciones por Archivo

Cada archivo tiene botones con iconos:

- Abrir en FreeCAD.
- Copiar ruta completa al portapapeles.
- Renombrar.
- Mover a papelera.

Los botones tienen tooltip si pasas el mouse encima.

## Notas Sobre el Render 3D

El preview no es una captura exacta del viewport de FreeCAD.

Para evitar depender de una GUI, Xvfb o una instalacion de FreeCAD del sistema, StepViewer:

- Lee la geometria usando FreeCAD en modo consola.
- Tesseliza el STEP a triangulos.
- Renderiza una imagen solida con Python.

Esto es suficiente para identificar visualmente la mayoria de modelos.

En modelos muy complejos, con muchos pines o geometria interna, el preview puede no ser perfecto, pero deberia verse como un solido y no como una simple malla.

Los colores dependen del archivo STEP. Algunos modelos guardan colores reales por pieza, otros solo traen geometria sin material. Cuando no hay color real, StepViewer aplica colores automaticos por objeto para facilitar la identificacion visual.

## Problemas Comunes

### La App No Arranca

Verifica que las dependencias esten instaladas:

```bash
pip install -r requirements.txt
```

### No Se Generan Previews

Verifica que el AppImage exista y tenga permisos de ejecucion:

```bash
ls -lh FreeCAD_1.1.0-Linux-x86_64-py311.AppImage
chmod +x FreeCAD_1.1.0-Linux-x86_64-py311.AppImage
```

Tambien puedes borrar la extraccion de FreeCAD para que se regenere:

```bash
rm -rf ~/.local/share/stepviewer/freecad
python3 main.py
```

### FreeCAD No Abre al Presionar el Icono

Verifica que el AppImage funcione directamente:

```bash
./FreeCAD_1.1.0-Linux-x86_64-py311.AppImage
```

### Quiero Regenerar Thumbnails

Desde la app usa `Refresh`.

Tambien puedes limpiar la cache manualmente:

```bash
rm -rf ~/.local/share/stepviewer/thumbnails
rm -f ~/.local/share/stepviewer/cache.db
```

## Desarrollo

Ejecutar con una carpeta de prueba:

```bash
python3 main.py /home/maykol/Temporal/3d-model
```

Verificar sintaxis:

```bash
python3 -m compileall main.py models services ui utils
```

## Limitaciones Actuales

- Linux es la plataforma principal.
- El nombre del AppImage esta fijo en el codigo y debe coincidir con `FreeCAD_1.1.0-Linux-x86_64-py311.AppImage`.
- No hay instalador `.deb` o AppImage propio todavia.
- No hay soporte batch para borrar o renombrar multiples archivos.
- El preview es una renderizacion propia, no una captura exacta del viewport de FreeCAD.
