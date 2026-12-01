#!/usr/bin/env python3
"""
Servidor integrado SIMTELE-RISK (Semana 3 - Proyecto Final Métodos Numéricos)
Sirve la aplicación web (web/index.html) y expone API REST conectada a SQLite (db/simtele_risk.db)
usando únicamente la biblioteca estándar de Python 3.
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "db", "simtele_risk.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "db", "esquema.sql")
WEB_PATH = os.path.join(BASE_DIR, "web", "index.html")


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    return conn


class SimteleHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            with open(WEB_PATH, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if parsed.path == "/api/simulaciones":
            qs = parse_qs(parsed.query)
            q = (qs.get("q", [""])[0]).strip().lower()
            conn = get_conn()
            rows = conn.execute(
                """SELECT s.id, c.nombre AS caso, e.tipo AS escenario, e.parametros_json,
                          s.fecha, s.usuario_equipo, s.estado
                   FROM simulacion s
                   JOIN escenario e ON s.escenario_id = e.id
                   JOIN caso_estudio c ON e.caso_id = c.id
                   ORDER BY s.id DESC"""
            ).fetchall()
            out = []
            for r in rows:
                params = json.loads(r["parametros_json"])
                metodos_rows = conn.execute(
                    """SELECT em.id, em.metodo, em.tolerancia, em.paso, em.max_iter,
                              em.convergio, em.tiempo_ms, rr.referencia, rr.valor_json,
                              rr.metrica_error_json, rr.interpretacion
                       FROM ejecucion_metodo em
                       LEFT JOIN resultado_resumen rr ON rr.ejecucion_id = em.id
                       WHERE em.simulacion_id = ?
                       ORDER BY em.id ASC""",
                    (r["id"],),
                ).fetchall()
                metodos = []
                for m in metodos_rows:
                    iters = conn.execute(
                        """SELECT numero, aproximacion_json, residual, error_abs, error_rel
                           FROM iteracion_resultado
                           WHERE ejecucion_id = ?
                           ORDER BY numero ASC""",
                        (m["id"],),
                    ).fetchall()
                    metodos.append({
                        "metodo": m["metodo"],
                        "tolerancia": m["tolerancia"],
                        "paso": m["paso"],
                        "max_iter": m["max_iter"],
                        "convergio": bool(m["convergio"]),
                        "tiempo_ms": m["tiempo_ms"],
                        "referencia": m["referencia"],
                        "valor": json.loads(m["valor_json"]) if m["valor_json"] else None,
                        "metricas": json.loads(m["metrica_error_json"]) if m["metrica_error_json"] else {},
                        "interpretacion": m["interpretacion"],
                        "iteraciones": [
                            {
                                "numero": it["numero"],
                                "aproximacion": json.loads(it["aproximacion_json"]),
                                "residual": it["residual"],
                                "error_abs": it["error_abs"],
                                "error_rel": it["error_rel"],
                            }
                            for it in iters
                        ],
                    })
                item = {
                    "id": r["id"],
                    "caso": r["caso"],
                    "escenario": r["escenario"],
                    "parametros": params,
                    "fecha": r["fecha"],
                    "usuario_equipo": r["usuario_equipo"],
                    "estado": r["estado"],
                    "metodos": metodos,
                }
                if not q or q in json.dumps(item, ensure_ascii=False).lower():
                    out.append(item)
            conn.close()
            self._send_json({"ok": True, "simulaciones": out})
            return

        self._send_json({"ok": False, "error": "Ruta no encontrada"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/simulaciones":
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            conn = get_conn()
            cur = conn.cursor()
            caso_row = cur.execute(
                "SELECT id FROM caso_estudio WHERE nombre = ?", (payload["caso"],)
            ).fetchone()
            if not caso_row:
                cur.execute(
                    "INSERT INTO caso_estudio (nombre, modelo_version) VALUES (?, 'v3-s3-final')",
                    (payload["caso"],),
                )
                caso_id = cur.lastrowid
            else:
                caso_id = caso_row["id"]

            cur.execute(
                """INSERT INTO escenario (caso_id, tipo, parametros_json, fuente_datos)
                   VALUES (?, ?, ?, 'sintetico')""",
                (caso_id, payload["escenario"], json.dumps(payload["parametros"], ensure_ascii=False)),
            )
            esc_id = cur.lastrowid
            cur.execute(
                """INSERT INTO simulacion (escenario_id, usuario_equipo, estado)
                   VALUES (?, ?, 'COMPLETA')""",
                (esc_id, payload.get("usuario_equipo", "Calderón-Flores-Huanacuni-Ramos")),
            )
            sim_id = cur.lastrowid

            for ej in payload.get("metodos", []):
                cur.execute(
                    """INSERT INTO ejecucion_metodo
                       (simulacion_id, metodo, tolerancia, paso, max_iter, convergio, tiempo_ms)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        sim_id,
                        ej["metodo"],
                        ej.get("tolerancia"),
                        ej.get("paso"),
                        ej.get("max_iter"),
                        1 if ej.get("convergio", True) else 0,
                        ej.get("tiempo_ms", 0.0),
                    ),
                )
                ej_id = cur.lastrowid
                for it in ej.get("iteraciones", []):
                    cur.execute(
                        """INSERT OR REPLACE INTO iteracion_resultado
                           (ejecucion_id, numero, aproximacion_json, residual, error_abs, error_rel)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (
                            ej_id,
                            it["numero"],
                            json.dumps(it["aproximacion"], ensure_ascii=False),
                            it.get("residual"),
                            it.get("error_abs"),
                            it.get("error_rel"),
                        ),
                    )
                cur.execute(
                    """INSERT INTO resultado_resumen
                       (ejecucion_id, referencia, valor_json, metrica_error_json, interpretacion)
                       VALUES (?, ?, ?, ?, ?)""",
                    (
                        ej_id,
                        str(ej.get("referencia", "")),
                        json.dumps(ej.get("valor"), ensure_ascii=False),
                        json.dumps(ej.get("metricas", {}), ensure_ascii=False),
                        ej.get("interpretacion", ""),
                    ),
                )
            conn.commit()
            conn.close()
            self._send_json({"ok": True, "id": sim_id}, 201)
            return

        self._send_json({"ok": False, "error": "Ruta no encontrada"}, 404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/simulaciones":
            conn = get_conn()
            conn.executescript(
                "DELETE FROM iteracion_resultado; DELETE FROM resultado_resumen; DELETE FROM ejecucion_metodo; DELETE FROM simulacion; DELETE FROM escenario;"
            )
            conn.commit()
            conn.close()
            self._send_json({"ok": True})
            return
        self._send_json({"ok": False, "error": "Ruta no encontrada"}, 404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    get_conn().close()
    print(f"SIMTELE-RISK (Semana 3) activo en http://localhost:{port}")
    HTTPServer(("0.0.0.0", port), SimteleHandler).serve_forever()
