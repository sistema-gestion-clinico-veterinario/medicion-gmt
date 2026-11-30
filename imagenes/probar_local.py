import os
import subprocess
import sys
import time
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
VERSION = sys.argv[1]
ITER_MEDICION = sys.argv[2] if len(sys.argv) > 2 else None
RED = "gmt-prueba-red"
ENV = dict(os.environ, MSYS_NO_PATHCONV="1")


def docker(*args, check=True, capture=True):
    r = subprocess.run(["docker", *args], capture_output=capture, text=True, env=ENV, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:3])} falló: {(r.stdout or '')[-400:]} {(r.stderr or '')[-400:]}")
    return r


def limpiar():
    for n in ("gmt-prueba-db", "gmt-prueba-backend", "gmt-prueba-k6"):
        docker("rm", "-f", n, check=False)
    docker("network", "rm", RED, check=False)


def env_args(servicio):
    args = []
    for k, v in (servicio.get("environment") or {}).items():
        args += ["-e", f"{k}={str(v).lower() if isinstance(v, bool) else v}"]
    return args


texto = (RAIZ / "usage_scenario.yml").read_text(encoding="utf-8").replace("__GMT_VAR_VERSION__", VERSION)
esc = yaml.safe_load(texto)
sv = esc["services"]
limpiar()
try:
    docker("network", "create", RED)
    docker("run", "-d", "--name", "gmt-prueba-db", "--network", RED, "--network-alias", "db", "--cpus", str(sv["db"]["cpus"]), "--memory", "2g", sv["db"]["image"])
    for _ in range(60):
        if docker("exec", "gmt-prueba-db", "pg_isready", "-U", "postgres", "-d", "app", check=False).returncode == 0:
            break
        time.sleep(2)
    docker("run", "-d", "--name", "gmt-prueba-backend", "--network", RED, "--network-alias", "backend", "--cpus", str(sv["backend"]["cpus"]), "--memory", "1g", *env_args(sv["backend"]), sv["backend"]["image"])
    ruta_k6 = str(RAIZ / "k6" / "escenario.js").replace("\\", "/")
    docker("run", "-d", "--name", "gmt-prueba-k6", "--network", RED, "--network-alias", "k6", "--cpus", "1", "--entrypoint", "sleep", "-v", f"{ruta_k6}:/escenario.js:ro", sv["k6"]["image"], "100000")
    t0 = time.time()
    for paso in esc["flow"]:
        for c in paso["commands"]:
            cmd = c["command"]
            if paso["name"] == "Medicion" and ITER_MEDICION:
                cmd = cmd.replace("-e ITER=8", f"-e ITER={ITER_MEDICION}")
            ini = time.time()
            r = docker("exec", "gmt-prueba-k6", "sh", "-c", cmd, check=False)
            print(f"[{paso['name']}] código {r.returncode} en {time.time() - ini:.0f} s")
            if r.returncode != 0:
                print((r.stdout or "")[-1200:], (r.stderr or "")[-1200:])
            if paso["name"] == "Medicion":
                salida = (r.stdout or "") + (r.stderr or "")
                i = salida.find("{")
                print(salida[i:i + 2500] if i >= 0 else salida[-600:])
    print(f"total {time.time() - t0:.0f} s")
finally:
    limpiar()
