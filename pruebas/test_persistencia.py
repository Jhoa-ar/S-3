#!/usr/bin/env python3
"""
Pruebas reproducibles y verificación de persistencia SQLite para SIMTELE-RISK (Semana 3).
Verifica:
1. Creación de tablas SQLite desde db/esquema.sql.
2. Inserción de una simulación completa en SQLite.
3. Cierre y reapertura de conexión (simulando reinicio de servidor/app).
4. Recuperación de parámetros y coincidencia numérica dentro de tolerancia.
"""
import json
import math
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "simtele_risk.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "db", "esquema.sql")


def rk4_detencion(v0, tr, a, tf, h):
    n = max(1, round(tf / h))
    step = tf / n
    t, x, v = 0.0, 0.0, v0
    for i in range(n):
        def f(ts, xs, vs):
            vv = max(0.0, vs)
            aa = 0.0 if ts < tr else (-a if vv > 0 else 0.0)
            return vv, aa

        k1x, k1v = f(t, x, v)
        k2x, k2v = f(t + 0.5 * step, x + 0.5 * step * k1x, v + 0.5 * step * k1v)
        k3x, k3v = f(t + 0.5 * step, x + 0.5 * step * k2x, v + 0.5 * step * k2v)
        k4x, k4v = f(t + step, x + step * k3x, v + step * k3v)
        x += (step / 6.0) * (k1x + 2 * k2x + 2 * k3x + k4x)
        v += (step / 6.0) * (k1v + 2 * k2v + 2 * k3v + k4v)
        t = (i + 1) * step
    return x


def main():
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    params = {"v0": 5.0, "tr": 1.0, "a": 1.0, "h": 0.1, "tf": 6.5}
    x_ref = params["v0"] * params["tr"] + (params["v0"] ** 2) / (2 * params["a"])
    x_num = rk4_detencion(params["v0"], params["tr"], params["a"], params["tf"], params["h"])

    cur = conn.cursor()
    caso_id = cur.execute("SELECT id FROM caso_estudio WHERE nombre='Detención de emergencia'").fetchone()[0]
    cur.execute(
        "INSERT INTO escenario (caso_id, tipo, parametros_json, fuente_datos) VALUES (?, 'NORMAL', ?, 'sintetico')",
        (caso_id, json.dumps(params)),
    )
    esc_id = cur.lastrowid
    cur.execute(
        "INSERT INTO simulacion (escenario_id, usuario_equipo, estado) VALUES (?, 'test-suite-s3', 'COMPLETA')",
        (esc_id,),
    )
    sim_id = cur.lastrowid
    cur.execute(
        """INSERT INTO ejecucion_metodo (simulacion_id, metodo, tolerancia, paso, max_iter, convergio, tiempo_ms)
           VALUES (?, 'EDO · RK4', 1e-8, 0.1, 65, 1, 0.25)""",
        (sim_id,),
    )
    ej_id = cur.lastrowid
    cur.execute(
        """INSERT INTO resultado_resumen (ejecucion_id, referencia, valor_json, metrica_error_json, interpretacion)
           VALUES (?, ?, ?, ?, 'Prueba reproducible de persistencia Semana 3')""",
        (ej_id, str(x_ref), json.dumps(x_num), json.dumps({"error_abs": abs(x_num - x_ref)})),
    )
    conn.commit()
    conn.close()

    # Reapertura simulando reinicio de la aplicación
    conn2 = sqlite3.connect(DB_PATH)
    row = conn2.execute(
        """SELECT e.parametros_json, rr.valor_json, em.tolerancia
           FROM simulacion s
           JOIN escenario e ON s.escenario_id = e.id
           JOIN ejecucion_metodo em ON em.simulacion_id = s.id
           JOIN resultado_resumen rr ON rr.ejecucion_id = em.id
           WHERE s.id = ?""",
        (sim_id,),
    ).fetchone()
    conn2.close()

    p_rec = json.loads(row[0])
    val_rec = json.loads(row[1])
    tol = float(row[2])
    x_recalc = rk4_detencion(p_rec["v0"], p_rec["tr"], p_rec["a"], p_rec["tf"], p_rec["h"])
    diff = abs(x_recalc - val_rec)
    assert diff <= tol, f"Diferencia {diff} supera tolerancia {tol}"
    print(f"[OK] Persistencia SQLite verificada (ID #{sim_id}): val_rec={val_rec:.6f}, recalc={x_recalc:.6f}, |Δ|={diff:.2e} <= {tol}")


if __name__ == "__main__":
    main()
