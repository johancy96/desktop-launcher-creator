#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Johancy Serrano
#
# Instalador de "Generador .desktop" para el usuario actual.
# Instala:
#   - El binario en ~/.local/bin/desktop-creator
#   - El ícono en ~/.local/share/icons/hicolor/512x512/apps/
#   - El lanzador en ~/.local/share/applications/desktop-creator.desktop
#
# Uso local:
#   ./install.sh              Instalar o actualizar
#   ./install.sh --uninstall  Desinstalar
#   ./install.sh --help       Mostrar ayuda
#
# Uso remoto con curl:
#   curl -fsSL <raw>/install.sh | bash
#   curl -fsSL <raw>/install.sh | bash -s -- --uninstall
#
set -euo pipefail

APP_NAME="desktop-creator"
APP_DISPLAY_NAME="Generador .desktop"
APP_COMMENT="Crea, edita y elimina accesos .desktop con íconos de AppImage"

REPO_URL="https://github.com/johancy96/desktop-launcher-creator"
RAW_BASE="${DESKTOP_CREATOR_RAW_BASE:-https://raw.githubusercontent.com/johancy96/desktop-launcher-creator/HEAD}"

# Cuando el script se ejecuta desde el repositorio, BASH_SOURCE apunta al archivo.
# Cuando llega por curl | bash, no hay ruta local y hay que descargar las fuentes.
SCRIPT_PATH="${BASH_SOURCE[0]:-}"
SCRIPT_DIR=""
if [[ -n "$SCRIPT_PATH" && -f "$SCRIPT_PATH" ]]; then
    SCRIPT_DIR="$(cd -- "$(dirname -- "$SCRIPT_PATH")" >/dev/null 2>&1 && pwd)"
fi

SOURCE_SCRIPT=""
SOURCE_ICON=""
if [[ -n "$SCRIPT_DIR" ]]; then
    SOURCE_SCRIPT="$SCRIPT_DIR/desktop_creator.py"
    SOURCE_ICON="$SCRIPT_DIR/desktop_creator_icon.png"
fi

BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_THEME_DIR="$HOME/.local/share/icons/hicolor"
ICON_DIR="$ICON_THEME_DIR/512x512/apps"
DESKTOP_FILE="$APPS_DIR/$APP_NAME.desktop"
ICON_DEST="$ICON_DIR/$APP_NAME.png"
BIN_DEST="$BIN_DIR/$APP_NAME"

TMP_DIR=""
cleanup() {
    if [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]]; then
        rm -rf "$TMP_DIR"
    fi
}
trap cleanup EXIT

download_file() {
    local url="$1"
    local dest="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL --retry 3 --connect-timeout 15 "$url" -o "$dest"
    elif command -v wget >/dev/null 2>&1; then
        wget -q --timeout=15 --tries=3 -O "$dest" "$url"
    else
        echo "Error: necesitas curl o wget para instalar desde internet." >&2
        return 1
    fi
}

fetch_sources() {
    TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/desktop-creator.XXXXXX")"
    SOURCE_SCRIPT="$TMP_DIR/desktop_creator.py"
    SOURCE_ICON="$TMP_DIR/desktop_creator_icon.png"

    echo "Descargando archivos desde $REPO_URL ..."
    if ! download_file "$RAW_BASE/desktop_creator.py" "$SOURCE_SCRIPT"; then
        echo "Error: no se pudo descargar desktop_creator.py." >&2
        echo "Verifica tu conexión y que el repositorio exista: $REPO_URL" >&2
        exit 1
    fi
    if ! download_file "$RAW_BASE/desktop_creator_icon.png" "$SOURCE_ICON"; then
        echo "Error: no se pudo descargar desktop_creator_icon.png." >&2
        echo "Verifica tu conexión y que el repositorio exista: $REPO_URL" >&2
        exit 1
    fi
}

usage() {
    cat <<EOF
Instalador de $APP_DISPLAY_NAME

Uso local:
  ./install.sh              Instala la aplicación para el usuario actual
  ./install.sh --uninstall  Desinstala la aplicación
  ./install.sh --help       Muestra esta ayuda

Uso remoto con curl:
  curl -fsSL $RAW_BASE/install.sh | bash
  curl -fsSL $RAW_BASE/install.sh | bash -s -- --uninstall
  curl -fsSL $RAW_BASE/install.sh | bash -s -- --help

Archivos que instala:
  $BIN_DEST
  $ICON_DEST
  $DESKTOP_FILE

No requiere sudo: todo se instala dentro de \$HOME.
EOF
}

update_caches() {
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$ICON_THEME_DIR" >/dev/null 2>&1 || true
    fi
}

UNINSTALL=0
for arg in "$@"; do
    case "$arg" in
        -u|--uninstall)
            UNINSTALL=1
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Opción no reconocida: $arg" >&2
            echo >&2
            usage >&2
            exit 1
            ;;
    esac
done

if [[ $EUID -eq 0 ]]; then
    echo "Error: no ejecutes este instalador con sudo." >&2
    echo "Está pensado para instalarse en el usuario actual dentro de \$HOME." >&2
    exit 1
fi

if [[ $UNINSTALL -eq 1 ]]; then
    removed=0
    for file in "$BIN_DEST" "$DESKTOP_FILE" "$ICON_DEST"; do
        if [[ -e "$file" ]]; then
            rm -f "$file"
            echo "  Eliminado: $file"
            removed=1
        fi
    done

    update_caches

    if [[ $removed -eq 1 ]]; then
        echo
        echo "Aplicación desinstalada."
    else
        echo "No se encontraron archivos instalados."
    fi
    exit 0
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 no está instalado o no está en PATH." >&2
    exit 1
fi

if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
    echo "Error: Python no puede importar tkinter." >&2
    echo >&2
    echo "Instala el paquete de Tkinter según tu distribución, por ejemplo:" >&2
    echo "  Debian/Ubuntu:  sudo apt install python3-tk" >&2
    echo "  Fedora:         sudo dnf install python3-tkinter" >&2
    echo "  Arch:           sudo pacman -S tk" >&2
    exit 1
fi

# Si se ejecutó desde el repositorio se usan los archivos locales.
# Si llegó por curl | bash, se descargan a un directorio temporal.
if [[ ! -f "$SOURCE_SCRIPT" || ! -f "$SOURCE_ICON" ]]; then
    fetch_sources
fi

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_DIR"

install -m 755 "$SOURCE_SCRIPT" "$BIN_DEST"
install -m 644 "$SOURCE_ICON" "$ICON_DEST"

printf '%s\n' \
    '[Desktop Entry]' \
    'Type=Application' \
    "Name=$APP_DISPLAY_NAME" \
    "Comment=$APP_COMMENT" \
    "Exec=\"$BIN_DEST\"" \
    "Icon=$ICON_DEST" \
    'Terminal=false' \
    'Categories=Utility;' \
    'Keywords=desktop;appimage;launcher;icono;menu;' \
    'StartupNotify=true' \
    > "$DESKTOP_FILE"
chmod 644 "$DESKTOP_FILE"

update_caches

echo "Instalación completada:"
echo "  Binario:  $BIN_DEST"
echo "  Ícono:    $ICON_DEST"
echo "  Lanzador: $DESKTOP_FILE"
echo
echo "La aplicación ya debería aparecer en el menú de aplicaciones."

if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
    echo
    echo "Aviso: $BIN_DIR no está en PATH."
    echo "Puedes ejecutarla directamente con:"
    echo "  $BIN_DEST"
    echo "O añadir esto a tu ~/.bashrc:"
    echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
fi
