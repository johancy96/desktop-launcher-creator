#!/usr/bin/env fish
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Johancy Serrano
#
# Instalador de "Generador .desktop" para fish.
# Instala:
#   - El binario en ~/.local/bin/desktop-creator
#   - El ícono en ~/.local/share/icons/hicolor/512x512/apps/
#   - El lanzador en ~/.local/share/applications/desktop-creator.desktop
#
# Uso local:
#   ./install.fish              Instalar o actualizar
#   ./install.fish --uninstall  Desinstalar
#   ./install.fish --help       Mostrar ayuda
#
# Uso remoto con curl:
#   curl -fsSL <raw>/install.fish | fish
#   curl -fsSL <raw>/install.fish | fish -c 'source - --uninstall'
#

set app_name desktop-creator
set app_display_name "Generador .desktop"
set app_comment "Crea, edita y elimina accesos .desktop con íconos de AppImage"

set repo_url "https://github.com/johancy96/desktop-launcher-creator"
if set -q DESKTOP_CREATOR_RAW_BASE
    set raw_base $DESKTOP_CREATOR_RAW_BASE
else
    set raw_base "https://raw.githubusercontent.com/johancy96/desktop-launcher-creator/HEAD"
end

# Cuando el script se ejecuta desde el repositorio, status --current-filename
# apunta al archivo. Cuando llega por curl | fish, hay que descargar las fuentes.
set script_path (status --current-filename)
set script_dir ""
if test -n "$script_path"; and test -f "$script_path"
    set script_dir (cd (dirname "$script_path"); and pwd)
end
set source_script ""
set source_icon ""
if test -n "$script_dir"
    set source_script "$script_dir/desktop_creator.py"
    set source_icon "$script_dir/desktop_creator_icon.png"
end
set tmp_dir ""

set bin_dir "$HOME/.local/bin"
set apps_dir "$HOME/.local/share/applications"
set icon_theme_dir "$HOME/.local/share/icons/hicolor"
set icon_dir "$icon_theme_dir/512x512/apps"
set desktop_file "$apps_dir/$app_name.desktop"
set icon_dest "$icon_dir/$app_name.png"
set bin_dest "$bin_dir/$app_name"

function _cleanup
    if test -n "$tmp_dir"; and test -d "$tmp_dir"
        rm -rf "$tmp_dir"
    end
end

function _fail
    _cleanup
    for line in $argv
        echo $line >&2
    end
    exit 1
end

function _download
    set -l url $argv[1]
    set -l dest $argv[2]
    if type -q curl
        curl -fsSL --retry 3 --connect-timeout 15 "$url" -o "$dest"
    else if type -q wget
        wget -q --timeout=15 --tries=3 -O "$dest" "$url"
    else
        return 1
    end
end

function _fetch_sources
    if not type -q curl; and not type -q wget
        _fail "Error: necesitas curl o wget para instalar desde internet."
    end

    set -g tmp_dir (mktemp -d)
    set -g source_script "$tmp_dir/desktop_creator.py"
    set -g source_icon "$tmp_dir/desktop_creator_icon.png"

    echo "Descargando archivos desde $repo_url ..."
    if not _download "$raw_base/desktop_creator.py" "$source_script"
        _fail "Error: no se pudo descargar desktop_creator.py." "Verifica tu conexión y que el repositorio exista: $repo_url"
    end
    if not _download "$raw_base/desktop_creator_icon.png" "$source_icon"
        _fail "Error: no se pudo descargar desktop_creator_icon.png." "Verifica tu conexión y que el repositorio exista: $repo_url"
    end
end

function _usage
    echo "Instalador de $app_display_name"
    echo
    echo "Uso local:"
    echo "  ./install.fish              Instala la aplicación para el usuario actual"
    echo "  ./install.fish --uninstall  Desinstala la aplicación"
    echo "  ./install.fish --help       Muestra esta ayuda"
    echo
    echo "Uso remoto con curl:"
    echo "  curl -fsSL $raw_base/install.fish | fish"
    echo "  curl -fsSL $raw_base/install.fish | fish -c 'source - --uninstall'"
    echo "  curl -fsSL $raw_base/install.fish | fish -c 'source - --help'"
    echo
    echo "Archivos que instala:"
    echo "  $bin_dest"
    echo "  $icon_dest"
    echo "  $desktop_file"
    echo
    echo "No requiere sudo: todo se instala dentro de \$HOME."
end

function _update_caches
    if type -q update-desktop-database
        update-desktop-database "$apps_dir" >/dev/null 2>&1
    end
    if type -q gtk-update-icon-cache
        gtk-update-icon-cache -f -t "$icon_theme_dir" >/dev/null 2>&1
    end
end

set uninstall 0
for arg in $argv
    switch $arg
        case -u --uninstall
            set uninstall 1
        case -h --help
            _usage
            exit 0
        case '*'
            echo "Opción no reconocida: $arg" >&2
            echo >&2
            _usage >&2
            exit 1
    end
end

if test (id -u) -eq 0
    echo "Error: no ejecutes este instalador con sudo." >&2
    echo "Está pensado para instalarse en el usuario actual dentro de \$HOME." >&2
    exit 1
end

if test $uninstall -eq 1
    set removed 0
    for file in "$bin_dest" "$desktop_file" "$icon_dest"
        if test -e "$file"
            rm -f "$file"
            echo "  Eliminado: $file"
            set removed 1
        end
    end

    _update_caches

    echo
    if test $removed -eq 1
        echo "Aplicación desinstalada."
    else
        echo "No se encontraron archivos instalados."
    end
    exit 0
end

if not type -q python3
    echo "Error: python3 no está instalado o no está en PATH." >&2
    exit 1
end

if not python3 -c 'import tkinter' >/dev/null 2>&1
    echo "Error: Python no puede importar tkinter." >&2
    echo >&2
    echo "Instala el paquete de Tkinter según tu distribución, por ejemplo:" >&2
    echo "  Debian/Ubuntu:  sudo apt install python3-tk" >&2
    echo "  Fedora:         sudo dnf install python3-tkinter" >&2
    echo "  Arch:           sudo pacman -S tk" >&2
    exit 1
end

# Si se ejecutó desde el repositorio se usan los archivos locales.
# Si llegó por curl | fish, se descargan a un directorio temporal.
if not test -f "$source_script"; or not test -f "$source_icon"
    _fetch_sources
end

mkdir -p "$bin_dir" "$apps_dir" "$icon_dir"

if not install -m 755 "$source_script" "$bin_dest"
    _fail "Error: no se pudo instalar el binario en $bin_dest"
end
if not install -m 644 "$source_icon" "$icon_dest"
    _fail "Error: no se pudo instalar el ícono en $icon_dest"
end

printf '%s\n' \
    '[Desktop Entry]' \
    'Type=Application' \
    "Name=$app_display_name" \
    "Comment=$app_comment" \
    "Exec=\"$bin_dest\"" \
    "Icon=$icon_dest" \
    'Terminal=false' \
    'Categories=Utility;' \
    'Keywords=desktop;appimage;launcher;icono;menu;' \
    'StartupNotify=true' \
    > "$desktop_file"
chmod 644 "$desktop_file"

_update_caches
_cleanup

echo "Instalación completada:"
echo "  Binario:  $bin_dest"
echo "  Ícono:    $icon_dest"
echo "  Lanzador: $desktop_file"
echo
echo "La aplicación ya debería aparecer en el menú de aplicaciones."

if not contains -- "$bin_dir" $PATH
    echo
    echo "Aviso: $bin_dir no está en PATH."
    echo "Puedes ejecutarla directamente con:"
    echo "  $bin_dest"
    echo "O añadirla a fish con:"
    echo "  fish_add_path $bin_dir"
end
