#!/bin/bash
set -euo pipefail

REGISTRO="${REGISTRO:-ghcr.io/sistema-gestion-clinico-veterinario}"

for v in antes despues; do
  docker push "$REGISTRO/medicion-db:$v"
  docker push "$REGISTRO/medicion-backend:$v"
done

echo "Publicadas. Recuerda poner los 2 paquetes medicion-db y medicion-backend en visibilidad publica en GitHub (Packages > Package settings)."
