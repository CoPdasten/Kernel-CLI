#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON=python3
VENV_DIR="$PROJECT_ROOT/.venv"

if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "python3 bulunamadı. Lütfen Python 3 yükleyin."
  exit 1
fi

# 1. Sanal ortam (venv) kontrolü ve oluşturulması
if [ ! -d "$VENV_DIR" ]; then
  echo "Sanal ortam (venv) oluşturuluyor..."
  "$PYTHON" -m venv "$VENV_DIR"
fi

# 2. Bağımlılıkların venv içine yüklenmesi
echo "Gereksinimler sanal ortama yükleniyor..."
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$PROJECT_ROOT/requirements.txt"

# 3. main.py için shebang (#!/...) satırını venv Python'ı yapabilirsin 
# ya da wrapper/sembolik link mantığını koruyabilirsin.
chmod +x "$PROJECT_ROOT/main.py"

if [ "$(id -u)" -eq 0 ]; then
  BIN_DIR="/usr/local/bin"
else
  BIN_DIR="$HOME/.local/bin"
fi

mkdir -p "$BIN_DIR"

# Sembolik link yerine, venv'i tetikleyen bir launcher (tetikleyici) script yazmak en temizidir:
LAUNCHER="$BIN_DIR/kernel-cli"
cat <<EOF > "$LAUNCHER"
#!/usr/bin/env bash
source "$VENV_DIR/bin/activate"
exec "$VENV_DIR/bin/python" "$PROJECT_ROOT/main.py" "\$@"
EOF

chmod +x "$LAUNCHER"

cat <<EOF
Kurulum başarıyla tamamlandı (PEP 668 Uyumlu).

Çalıştırmak için:
  kernel-cli

Not:
  Eğer $BIN_DIR PATH içinde değilse, shell profilinize (.bashrc / .zshrc) aşağıdaki satırı ekleyin:
    export PATH="$BIN_DIR:\$PATH"
EOF