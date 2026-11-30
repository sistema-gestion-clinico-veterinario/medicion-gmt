#!/bin/bash
set -euo pipefail

dk() { MSYS_NO_PATHCONV=1 docker "$@"; }

AQUI="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(cd "$AQUI/.." && pwd)"
AQUI_W="$(cygpath -m "$AQUI" 2>/dev/null || echo "$AQUI")"
: "${ARNES:?indica la carpeta de la rama medicion/energia (la que contiene medicion/correr.sh)}"
: "${ANTES_DIR:?indica la carpeta del codigo ANTES}"
: "${DESPUES_DIR:?indica la carpeta del codigo DESPUES}"
REGISTRO="${REGISTRO:-ghcr.io/sistema-gestion-clinico-veterinario}"

printf '%s' "medicion-gmt" > /tmp/sv-medicion-clave

ANTES_DIR="$ANTES_DIR" DESPUES_DIR="$DESPUES_DIR" bash "$ARNES/medicion/correr.sh" datos

id_antes="$(docker exec sv-pg psql -U postgres -d antes -tAc "SELECT id FROM company WHERE slug='clinica-medicion'")"
id_despues="$(docker exec sv-pg psql -U postgres -d despues -tAc "SELECT id FROM company WHERE slug='clinica-medicion'")"
if [ "$id_antes" != "$id_despues" ]; then
  echo "El identificador de la clinica difiere entre versiones ($id_antes y $id_despues): el escenario necesita una variable por version." >&2
  exit 1
fi

for v in antes despues; do
  dk exec sv-pg pg_dump -U postgres -Fc -f "/tmp/$v.dump" "$v"
  dk cp "sv-pg:/tmp/$v.dump" "$AQUI_W/$v.dump"
done

for v in antes despues; do
  cp "$AQUI/$v.dump" "$AQUI/base.dump"
  docker build -f "$AQUI_W/Dockerfile.db" -t "$REGISTRO/medicion-db:$v" "$AQUI_W"
  docker tag "sv-backend:$v" "$REGISTRO/medicion-backend:$v"
done
rm -f "$AQUI"/*.dump

sed -e "s#__REGISTRO__#$REGISTRO#g" -e "s#__COMPANY_ID__#$id_antes#g" "$RAIZ/usage_scenario.plantilla.yml" > "$RAIZ/usage_scenario.yml"

docker rm -f sv-pg > /dev/null 2>&1 || true
docker network rm sv-net > /dev/null 2>&1 || true

echo "Imagenes listas:"
docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep "$REGISTRO/medicion-"
echo "Escenario generado: $RAIZ/usage_scenario.yml (clinica $id_antes)"
