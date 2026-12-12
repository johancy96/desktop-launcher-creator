<p align="center">
  <img src="desktop_creator_icon.png" alt="Generador .desktop" width="128">
</p>

<h1 align="center">Generador .desktop</h1>

<p align="center">
  Crea, edita y elimina accesos <code>.desktop</code> en Linux con extracción automática de íconos desde archivos <code>.AppImage</code>.
</p>

---

## Características

- Interfaz de escritorio oscura y moderna con navegación lateral, hecha con Python y Tkinter.
- Creación de accesos `.desktop` para ejecutables y archivos `.AppImage`.
- Extracción automática del ícono y de los metadatos internos del AppImage:
  - Nombre de la aplicación.
  - Categorías.
  - Ícono.
- Listado de los accesos `.desktop` instalados en el usuario, con buscador.
- Edición de accesos existentes sin perder claves adicionales del archivo.
- Eliminación de accesos con confirmación.
- Eliminación segura de los íconos extraídos de AppImages:
  - Solo se borran íconos creados por la aplicación.
  - Solo si están dentro de `~/.local/share/icons`.
  - Solo si ningún otro acceso `.desktop` los está usando.
  - Los íconos elegidos manualmente nunca se eliminan.
- Instaladores para Bash y Fish, locales o remotos con curl, que dejan la aplicación disponible como binario y en el menú de aplicaciones.

## Requisitos

- Linux con entorno gráfico.
- Python 3.8 o superior.
- Tkinter.

Instalación de Tkinter según la distribución:

```bash
# Debian / Ubuntu
sudo apt install python3-tk

# Fedora
sudo dnf install python3-tkinter

# Arch Linux
sudo pacman -S tk
```

Herramientas opcionales para refrescar el menú y la caché de íconos:

- `update-desktop-database`
- `gtk-update-icon-cache`

## Instalación

Los instaladores no requieren `sudo`: instalan todo dentro del usuario actual.

### Instalación local

Descargá o cloná el repositorio y ejecutá el instalador desde su carpeta.

#### Bash

```bash
cd /ruta/al/proyecto
chmod +x install.sh
./install.sh
```

#### Fish

```fish
cd /ruta/al/proyecto
chmod +x install.fish
fish install.fish
```

### Instalación remota con curl

También podés instalar directamente desde GitHub. El instalador detecta que se está ejecutando de forma remota y descarga `desktop_creator.py` y el ícono desde el repositorio.

Repositorio: <https://github.com/johancy96/desktop-launcher-creator>

Los siguientes comandos usan `HEAD`, que apunta a la rama por defecto del repositorio.

#### Bash

```bash
curl -fsSL https://raw.githubusercontent.com/johancy96/desktop-launcher-creator/HEAD/install.sh | bash
```

#### Fish

```fish
curl -fsSL https://raw.githubusercontent.com/johancy96/desktop-launcher-creator/HEAD/install.fish | fish
```

### Archivos que instala

| Archivo | Ruta |
|---|---|
| Binario ejecutable | `~/.local/bin/desktop-creator` |
| Ícono | `~/.local/share/icons/hicolor/512x512/apps/desktop-creator.png` |
| Lanzador de menú | `~/.local/share/applications/desktop-creator.desktop` |

Después de instalar, la aplicación aparece en el menú como **“Generador .desktop”**.

Si `~/.local/bin` no está en tu `PATH`, los instaladores lo avisan. Podés ejecutar la app con la ruta completa o agregar el directorio:

```bash
# Bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

```fish
fish_add_path ~/.local/bin
```

## Uso

Desde el menú de aplicaciones:

> **Generador .desktop**

Desde la terminal:

```bash
desktop-creator
```

O directamente:

```bash
~/.local/bin/desktop-creator
```

También se puede ejecutar desde el código fuente, sin instalar:

```bash
python3 desktop_creator.py
```

### Crear un acceso

1. En la barra lateral, elegí **Crear acceso**.
2. Pulsá **Examinar** y elegí un ejecutable o un archivo `.AppImage`.
3. Si es un AppImage, la aplicación intentará extraer automáticamente el ícono, el nombre interno y las categorías.
4. Ajustá el nombre, el ícono, las categorías y la opción **Ejecutar en una terminal**.
5. Pulsá **Generar .desktop**.

El archivo se crea en:

```text
~/.local/share/applications/
```

### Administrar accesos

En la barra lateral, elegí **Administrar**:

- **Buscar**: filtra la lista por nombre, ejecutable o archivo.
- **Actualizar**: vuelve a leer la lista de accesos.
- **Editar**: carga el acceso seleccionado en el formulario.
- **Eliminar**: borra el acceso seleccionado.
- Doble clic o `Enter`: editar.
- `Supr`: eliminar.

Al editar, el botón cambia a **Guardar cambios**. Usá **Nuevo / Limpiar** para salir del modo edición.

### Íconos extraídos de AppImages

Cuando un ícono se extrae de un AppImage, el `.desktop` creado guarda una marca interna:

```ini
X-DesktopCreator-ExtractedIcon=/ruta/al/icono.png
```

Esa marca permite saber que el ícono fue generado por esta aplicación y que es seguro eliminarlo junto con el acceso.

Al eliminar un `.desktop`, el ícono solo se borra si:

1. Tiene la marca de ícono extraído.
2. Está dentro de `~/.local/share/icons`.
3. No lo usa ningún otro `.desktop`.

Los íconos seleccionados manualmente, los íconos del sistema y los de otros temas nunca se tocan.

## Desinstalación

### Desinstalación local

#### Bash

```bash
cd /ruta/al/proyecto
./install.sh --uninstall
```

#### Fish

```fish
cd /ruta/al/proyecto
fish install.fish --uninstall
```

### Desinstalación remota con curl

#### Bash

```bash
curl -fsSL https://raw.githubusercontent.com/johancy96/desktop-launcher-creator/HEAD/install.sh | bash -s -- --uninstall
```

#### Fish

```fish
curl -fsSL https://raw.githubusercontent.com/johancy96/desktop-launcher-creator/HEAD/install.fish | fish -c 'source - --uninstall'
```

La desinstalación elimina únicamente:

- El binario.
- El lanzador.
- El ícono instalado por el instalador.

No elimina los accesos `.desktop` que hayas creado con la aplicación ni sus íconos extraídos.

## Solución de problemas

### El menú no muestra la aplicación

Actualizá la base de datos de accesos:

```bash
update-desktop-database ~/.local/share/applications
```

Luego cerrá y volvé a abrir la sesión, o reiniciá el panel del escritorio.

### El ícono no aparece en el menú

Verificá que el ícono instalado exista:

```bash
ls -l ~/.local/share/icons/hicolor/512x512/apps/desktop-creator.png
```

El lanzador usa la ruta absoluta del ícono, por lo que no depende de la caché del tema.

### Python no encuentra tkinter

Instalá el paquete `python3-tk` (Debian/Ubuntu), `python3-tkinter` (Fedora) o `tk` (Arch Linux).

### Un AppImage no muestra ícono automático

Algunos AppImage no incluyen un ícono reconocible. En ese caso, elegí uno manualmente con el botón **Elegir**.

## Licencia

Este proyecto está bajo la licencia **MIT**.

Copyright (c) 2026 Johancy Serrano.

Consultá el archivo [LICENSE](LICENSE) para más detalles.
