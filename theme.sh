#!/bin/bash
# hashqy Theme Environment Manager
# Usage:
#   ./theme.sh edit       — Switch to dev branch for safe editing
#   ./theme.sh test       — Show diff of changes on dev
#   ./theme.sh backup     — Backup current prod theme
#   ./theme.sh deploy     — Deploy dev → prod (with backup)
#   ./theme.sh rollback   — Undo last deploy (restore backup)
#   ./theme.sh status     — Show current state

set -e

THEME_DIR="/data/hashqy.com/versions/6.22.1/content/themes/casper"
BACKUP_DIR="/data/hashqy-backups"
GHOST_DIR="/data/hashqy.com"

cd "$THEME_DIR"

case ${1:-status} in
  edit)
    git checkout dev
    echo "✅ Switched to 'dev' branch"
    echo "   Edit files freely. Changes won't affect production."
    echo "   When ready, run: $0 test"
    ;;

  test)
    git checkout dev
    echo "=== Changes on dev branch ==="
    git diff main --stat
    echo ""
    echo "=== Detailed diff ==="
    git diff main -- '*.hbs' '*.css' '*.js'
    ;;

  backup)
    mkdir -p "$BACKUP_DIR"
    TS=$(date +%Y%m%d_%H%M%S)
    FILE="$BACKUP_DIR/casper_${TS}.tar.gz"
    tar -czf "$FILE" -C "$(dirname $THEME_DIR)" casper/
    echo "✅ Backup: $FILE"
    ls -t "$BACKUP_DIR"/casper_*.tar.gz 2>/dev/null | tail -n +11 | xargs rm -f 2>/dev/null
    echo "   (kept last 10 backups)"
    ;;

  deploy)
    mkdir -p "$BACKUP_DIR"
    TS=$(date +%Y%m%d_%H%M%S)
    FILE="$BACKUP_DIR/casper_${TS}.tar.gz"
    tar -czf "$FILE" -C "$(dirname $THEME_DIR)" casper/
    echo "📦 Backup saved: $FILE"

    echo ""
    echo "📋 Changes to deploy:"
    git diff main --stat
    echo ""

    git checkout main
    git merge dev --no-edit
    git checkout dev

    echo "🔄 Restarting Ghost..."
    cd "$GHOST_DIR"
    ghost restart 2>&1 | tail -1

    echo ""
    echo "✅ Deployed! Site: https://hashqy.com"
    echo "   Rollback: $0 rollback"
    ;;

  rollback)
    BACKUP=$(ls -t "$BACKUP_DIR"/casper_*.tar.gz 2>/dev/null | head -1)
    if [ -z "$BACKUP" ]; then
      echo "❌ No backups found"
      exit 1
    fi
    echo "🔄 Rolling back from: $BACKUP"
    tar -xzf "$BACKUP" -C "$(dirname $THEME_DIR)"
    cd "$GHOST_DIR"
    ghost restart 2>&1 | tail -1
    echo "✅ Rolled back!"
    ;;

  status)
    echo "=== Theme Environment Status ==="
    echo "Branch: $(git branch --show-current)"
    echo "Last commit: $(git log --oneline -1)"
    echo ""
    echo "Uncommitted changes:"
    git status --short || echo "  (clean)"
    echo ""
    echo "Changes vs production (main):"
    git diff main --stat 2>/dev/null || echo "  (none)"
    echo ""
    echo "Backups available:"
    ls -t "$BACKUP_DIR"/casper_*.tar.gz 2>/dev/null | head -3 || echo "  (none)"
    ;;

  *)
    echo "Usage: $0 [edit|test|backup|deploy|rollback|status]"
    ;;
esac
