#!/data/data/com.termux/files/usr/bin/sh

printf '\033[96m[*] Installing requirements...\033[0m\n'
pip install -U discord.py-self

TARGET_DIR="$PREFIX/bin/rpc"
REPO_DIR="$(pwd)"

cat << EOF > "$TARGET_DIR"
#!/data/data/com.termux/files/usr/bin/sh
REPO_DIR="$REPO_DIR"
EOF

cat << 'EOF' >> "$TARGET_DIR"
pkill -f "python tokirdevrpc.py" 2>/dev/null || true
cd "$REPO_DIR" || exit 1

printf '\033[96m[↻] Checking GitHub for updates...\033[0m\n'
if git fetch origin --quiet 2>/dev/null; then
    LOCAL=$(git rev-parse HEAD 2>/dev/null)
    REMOTE=$(git rev-parse @{u} 2>/dev/null)
    if [ -n "$REMOTE" ] && [ "$LOCAL" != "$REMOTE" ]; then
        printf '\033[93m[⬇] New update found! Updating code...\033[0m\n'
        git reset --hard @{u} --quiet
        printf '\033[92m[✔] Code updated to latest version!\033[0m\n'
    else
        printf '\033[92m[✔] Already on latest version!\033[0m\n'
    fi
else
    printf '\033[93m[!] Update check skipped (Offline or GitHub error).\033[0m\n'
fi

exec python tokirdevrpc.py
EOF

chmod +x "$TARGET_DIR"
printf '\033[92m[✔] Setup Complete! Ab kabhi bhi "rpc" type karo — auto-update hoke start hoga!\033[0m\n'
