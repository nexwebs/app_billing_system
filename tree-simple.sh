#!/bin/bash

MAX_DEPTH="${1:-3}"

echo "ESTRUCTURA DE: $(basename $(pwd))"
echo "Ruta: $(pwd)"
echo "Profundidad: $MAX_DEPTH niveles"
echo "=========================================="

IGNORE_DIRS="__pycache__|.venv|venv|env|docker|.git|.vscode|.idea|node_modules|dist|build|.opencode|.agents|.ruff_cache"

find . -maxdepth "$MAX_DEPTH" -type d 2>/dev/null | grep -vE "$IGNORE_DIRS" | sort | while read dir; do
    depth=$(echo "$dir" | tr -cd '/' | wc -c)
    indent=$(printf ' %.0s' $(seq 1 $((depth * 2))))
    
    if [ "$dir" = "." ]; then
        echo "$(basename $(pwd))/"
    else
        echo "${indent}$(basename "$dir")/"
    fi
    
    find "$dir" -maxdepth 1 -type f 2>/dev/null | sort | while read file; do
        echo "${indent}  $(basename "$file")"
    done
done

echo ""
echo "=========================================="
echo "RESUMEN:"
total_dirs=$(find . -maxdepth "$MAX_DEPTH" -type d 2>/dev/null | grep -vE "$IGNORE_DIRS" | wc -l)
total_files=$(find . -maxdepth "$MAX_DEPTH" -type f 2>/dev/null | grep -vE "$IGNORE_DIRS" | wc -l)
py_count=$(find . -maxdepth "$MAX_DEPTH" -type f -name "*.py" 2>/dev/null | grep -vE "$IGNORE_DIRS" | wc -l)

echo "Directorios: $total_dirs"
echo "Archivos: $total_files"
echo "Python: $py_count"