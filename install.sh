#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
    echo 'Запустите установку от обычного пользователя без sudo.'
    exit 1
fi
src=$(cd "$(dirname "$0")" && pwd -P)
dst="$HOME/tech-uchet"
if [[ -d "$src/.git" ]]; then
    dst="$src"
fi
if [[ ! -e "$dst" ]]; then
    cp -R "$src" "$dst"
elif [[ ! "$src" -ef "$dst" ]]; then
    echo "Папка $dst уже занята. Существующие файлы сохранены."
    exit 1
else
    echo "Использую существующую копию $dst, правки сохраняются."
fi
cd "$dst"
packages=()
[[ -x /usr/lib/postgresql/16/bin/initdb ]] || packages+=(postgresql-16)
[[ -x /usr/bin/python3.12 && -d /usr/lib/python3.12/ensurepip ]] || packages+=(python3.12-venv)
if (( ${#packages[@]} )); then
    echo "Устанавливаю пакеты Ubuntu: ${packages[*]}"
    sudo apt-get update
    sudo apt-get install -y "${packages[@]}"
fi
/usr/bin/python3.12 -m venv .venv
if [[ -d wheels ]]; then
    .venv/bin/python -m pip install --no-index --find-links wheels -r requirements.txt
else
    .venv/bin/python -m pip install -r requirements.txt
fi
.venv/bin/python -m pip check
.venv/bin/python run_ubuntu.py --test
exec .venv/bin/python run_ubuntu.py
