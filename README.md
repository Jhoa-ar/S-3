# SIMTELE-RISK · Proyecto Final de Métodos Numéricos (Semana 3)

Aplicación web integrada y motor numérico educativo inspirado en un sistema de transporte por cable en La Paz.
Todos los datos son **sintéticos** y los escenarios son **hipotéticos** con fines estrictamente académicos.

## Equipo (orden alfabético por apellido paterno)
1. Calderón Quispe Jhoana Nicol
2. Flores Huanca Yamil Joaquín
3. Huanacuni Chacolla Jhoel Robert
4. Ramos Choque Diego Hernán

Universidad Mayor de San Andrés (UMSA) · Facultad de Ciencias Puras y Naturales · Informática.

## Estructura del repositorio
```text
simtele-risk/
├── server.py                  # Servidor HTTP + API REST conectada a SQLite (Python 3 estándar)
├── web/
│   └── index.html             # Aplicación web completa: 4 módulos × 3 escenarios, gráficos SVG, panel 3×4, conclusión global e historial
├── db/
│   ├── esquema.sql            # DDL relacional (caso_estudio, escenario, simulacion, ejecucion_metodo, iteracion_resultado, resultado_resumen)
│   └── simtele_risk.db        # Base de datos SQLite inicializada
├── pruebas/
│   └── test_persistencia.py   # Prueba automatizada de guardar -> cerrar -> recuperar -> relanzar
└── README.md
```

## Cómo ejecutar la aplicación
1. Asegúrate de tener **Python 3.8+** instalado (no requiere `pip install` ni librerías externas).
2. Ejecuta desde esta carpeta:
   ```bash
   python3 server.py
   ```
3. Abre en tu navegador:
   ```text
   http://localhost:8000
   ```
4. Para verificar la persistencia en consola:
   ```bash
   python3 pruebas/test_persistencia.py
   ```

## Cobertura matemática verificada
- **Teoría de errores transversal:** error absoluto, relativo, porcentual, residual y análisis de sensibilidad ante perturbaciones.
- **Módulo 1 · Detención de emergencia:** EDO (`RK2 Heun`, `RK4`), Integración (`Trapecio compuesto`, `Simpson 1/3 compuesto`, `Romberg`) y Raíces (`Bisección`, `Newton-Raphson`, `Secante`).
- **Módulo 2 · Deterioro mecánico y mantenimiento:** Raíces (`Bisección`, `Newton-Raphson`, `Secante`) y Sistemas Lineales (`Jacobi`, `Gauss-Seidel`, `LU con pivoteo`, `Gradiente Conjugado` y referencia directa).
- **Módulo 3 · Oscilaciones por viento:** EDO (`RK2 Heun`, `RK4`) e Integración de energía (`Trapecio compuesto`, `Simpson 1/3 compuesto`, `Romberg`).
- **Módulo 4 · Reconstrucción de sensores:** Interpolación (`Lagrange`, `Newton por diferencias divididas`, `Splines cúbicos naturales`) con ocultamiento de nodo y comparación frente a ruido y fenómeno de Runge.
