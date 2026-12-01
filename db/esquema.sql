PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS caso_estudio (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    modelo_version TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS escenario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    caso_id INTEGER NOT NULL REFERENCES caso_estudio(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL CHECK (tipo IN ('NORMAL', 'ESTRES', 'MAL_CONDICIONADO')),
    parametros_json TEXT NOT NULL,
    fuente_datos TEXT NOT NULL DEFAULT 'sintetico'
);

CREATE TABLE IF NOT EXISTS simulacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    escenario_id INTEGER NOT NULL REFERENCES escenario(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    usuario_equipo TEXT,
    estado TEXT NOT NULL DEFAULT 'COMPLETA' CHECK (estado IN ('PENDIENTE', 'COMPLETA', 'ERROR'))
);

CREATE TABLE IF NOT EXISTS ejecucion_metodo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    simulacion_id INTEGER NOT NULL REFERENCES simulacion(id) ON DELETE CASCADE,
    metodo TEXT NOT NULL,
    tolerancia REAL,
    paso REAL,
    max_iter INTEGER,
    convergio INTEGER CHECK (convergio IN (0, 1)),
    tiempo_ms REAL
);

CREATE TABLE IF NOT EXISTS iteracion_resultado (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ejecucion_id INTEGER NOT NULL REFERENCES ejecucion_metodo(id) ON DELETE CASCADE,
    numero INTEGER NOT NULL,
    aproximacion_json TEXT NOT NULL,
    residual REAL,
    error_abs REAL,
    error_rel REAL,
    UNIQUE (ejecucion_id, numero)
);

CREATE TABLE IF NOT EXISTS resultado_resumen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ejecucion_id INTEGER NOT NULL UNIQUE REFERENCES ejecucion_metodo(id) ON DELETE CASCADE,
    referencia TEXT,
    valor_json TEXT,
    metrica_error_json TEXT,
    interpretacion TEXT
);

INSERT OR IGNORE INTO caso_estudio (nombre, modelo_version) VALUES
('Detención de emergencia', 'v3-s3-final'),
('Deterioro mecánico y mantenimiento', 'v3-s3-final'),
('Oscilaciones por viento', 'v3-s3-final'),
('Reconstrucción de sensores', 'v3-s3-final');
