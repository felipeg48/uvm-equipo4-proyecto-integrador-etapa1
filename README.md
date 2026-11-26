# Catálogo musical: limpieza de datos, base de datos y estructuras de datos

**Proyecto Integrador, Etapa 1: Complejidad computacional**
Universidad del Valle de México · Algoritmos y Complejidad Computacional · Equipo 4

Integrantes:

- Ariadna Jaeline García Juarez
- Rommel David García Montoya
- Enrique Gome López
- Felipe Gutiérrez Cruz

Profesor: Ph.D Ernesto Bautista Thompson

La segunda etapa (el reproductor de música) está en
[uvm-equipo4-proyecto-integrador-etapa2](https://github.com/felipeg48/uvm-equipo4-proyecto-integrador-etapa2).

---

## ¿Qué es?

Este proyecto es una aplicación de consola en Python para gestionar y explorar listas de reproducción. Se construye en tres pasos:

1. **Limpieza de datos** (`limpieza.py`, con pandas). El archivo `U3_Songs.csv` se revisa, se limpia y se transforma. Venía con 500 registros, de los cuales 350 eran duplicados, y tenía valores nulos, rachas escritas como texto, dos registros con las columnas desplazadas, títulos sin apóstrofo y nombres escritos de dos formas. El resultado son 150 canciones limpias en 13 columnas, sin nulos.
2. **Base de datos** (`crear_bd.py`, con SQLite). Se crean 7 tablas relacionadas por llaves foráneas y se carga el catálogo limpio.
3. **Aplicación** (`app.py`). Tiene 8 casos de uso, cada uno resuelto con la estructura de datos que pide el proyecto, y una búsqueda avanzada con índice invertido.

| Caso de uso | Estructura / algoritmo | Complejidad |
|---|---|---|
| 1. Registrar canciones | arreglo (`list`) + BD + árbol + índice | O(1) amortizado en el arreglo |
| 2. Buscar por título | búsqueda binaria sobre títulos ordenados | O(log n) |
| 3. Crear listas de reproducción | lista enlazada con apuntador al último nodo | O(1) al agregar |
| 4. Reproducir | cola FIFO con nodos enlazados | O(1) |
| 5. Historial | pila LIFO | O(1) |
| 6. Favoritos | conjunto (tabla hash) | O(1) promedio |
| 7. Ordenar el catálogo | quicksort (partición de Hoare) | O(n log n) promedio |
| 8. Buscar por artista | árbol binario de búsqueda (con búsqueda por prefijo) | O(log n) promedio |
| Menús | recursividad (recorrido en preorden del árbol de menús) | O(nodos) |
| Búsqueda avanzada | índice invertido + prefijos con `bisect` + filtros + ranking + sugerencias | milisegundos con 150 000 canciones |

---

## Requisitos

- **Python 3.11 o más reciente.** `sqlite3` ya viene con Python.
- **pandas 2.2 o más reciente**, que se instala en el paso 3.

Revisa tu versión:

```bash
python3 --version
```

---

## Instalación

### 1. Descarga el código

```bash
git clone https://github.com/felipeg48/uvm-equipo4-proyecto-integrador-etapa1.git
cd uvm-equipo4-proyecto-integrador-etapa1/proyecto
```

También puedes usar **Code → Download ZIP** en GitHub, descomprimir el archivo y entrar a la carpeta `proyecto`.

> Todos los comandos se corren **dentro de `proyecto/`**. El CSV original (`U3_Songs.csv`) se queda en la carpeta de arriba.

### 2. Crea un entorno virtual

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Si PowerShell no deja activar el entorno, ejecuta primero
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a intentarlo.

### 3. Instala las dependencias

```bash
pip install -r requirements.txt
```

---

## Cómo correrlo (en este orden)

### Paso 1: limpiar los datos

```bash
python limpieza.py
```

Lee `../U3_Songs.csv` y genera `canciones_limpias.csv`. Al final debe decir:

```text
Guardado en canciones_limpias.csv: 150 canciones, 13 columnas, 0 nulos.
```

Para ver solo un paso de la limpieza con su evidencia, usa `python limpieza.py <paso>`. Los pasos son:

| Paso | Qué hace |
|---|---|
| `revision` | Revisión inicial: tamaño, tipos, nulos y duplicados. |
| `a` | Traduce los encabezados al español. |
| `b` | Elimina la columna `DESCRIPTION`. |
| `c` | Divide la columna de racha (separada por `;`) en `RACHA` y `POSICIÓN`. |
| `d` | Maneja los valores nulos. |
| `e` | Elimina los duplicados. |
| `validacion` | Revisa los resultados de los pasos anteriores. |
| `correccion` | Corrige las filas con columnas desplazadas, los apóstrofos, los nombres y los errores de dedo. |
| `final` | Muestra el resultado final. |

### Paso 2: crear la base de datos

```bash
python crear_bd.py
```

Crea `musica.db` (SQLite) con 7 tablas y carga el catálogo:

```text
Base creada: musica.db
  usuarios                3 registros
  artistas              125 registros
  albumes               141 registros
  pistas                150 registros
  listas_reproduccion     0 registros
  lista_pista             0 registros
  seguidores              4 registros
```

Para revisar la base:

```bash
python crear_bd.py tabla pistas   # código CREATE TABLE, columnas y llaves foráneas de una tabla
python crear_bd.py resumen        # registros por tabla, revisión de integridad y consultas con JOIN
```

### Paso 3: la aplicación

```bash
python app.py prueba       # autoverificación; debe imprimir "prueba: todo correcto"
python app.py              # menú interactivo
```

El menú interactivo guarda los cambios en `musica.db`. Así está organizado:

```text
Menú principal
├─ 1 Catálogo         1.1 Registrar canción · 1.2 Ordenar catálogo
├─ 2 Buscar           2.1 Por título (búsqueda binaria) · 2.2 Por artista (árbol binario) · 2.3 Búsqueda avanzada
├─ 3 Mis listas       3.1 Crear lista · 3.2 Ver listas · 3.3 Marcar o quitar favorito
└─ 4 Reproducción     4.1 Agregar a la cola · 4.2 Reproducir siguiente · 4.3 Ver historial
```

En cada menú se escribe el número de la opción, y `0` regresa al menú anterior. `sesion_demo.txt` trae una sesión de ejemplo para correrla de un jalón:

```bash
python app.py < sesion_demo.txt
```

### Demostraciones

Ninguna de estas demostraciones modifica `musica.db`, porque trabajan sobre una copia en memoria:

| Comando | Qué muestra |
|---|---|
| `python app.py caso <1-8>` | Un caso de uso paso a paso (sin número: los 8). |
| `python app.py avanzada` | La búsqueda avanzada: varias palabras, prefijos, filtros por año y sugerencias cuando hay errores de dedo ("nirvanna" → "nirvana"). |
| `python app.py rendimiento` | El índice invertido contra un recorrido lineal con 150 000 canciones. |
| `python app.py menu` | El recorrido recursivo del árbol de menús. |

Ejemplo de `python app.py rendimiento`:

```text
consulta                 lineal (ms)   índice (ms)  resultados  veces más rápido
love                           777.9          33.9      16,000               23x
jagger richards                793.4          11.7       5,000               68x
suite judy                     782.3           2.0       1,000              389x
zeppelin                       786.4           2.1       1,000              367x
despacito                      781.2           0.6           0             1279x
```

Los tiempos cambian según la computadora, pero la diferencia entre el índice y el recorrido lineal se mantiene.

---

## Modelo de datos

```mermaid
erDiagram
    USUARIOS ||--o{ LISTAS_REPRODUCCION : "crea"
    USUARIOS ||--o{ SEGUIDORES : "sigue"
    ARTISTAS ||--o{ SEGUIDORES : "es seguido"
    ARTISTAS ||--o{ ALBUMES : "publica"
    ALBUMES ||--o{ PISTAS : "contiene"
    LISTAS_REPRODUCCION ||--o{ LISTA_PISTA : "incluye"
    PISTAS ||--o{ LISTA_PISTA : "aparece en"
```

El diagrama completo, con todas las columnas, está en `proyecto/modelo_datos.mmd`. Detalles del diseño:

- Las contraseñas se guardan con un hash PBKDF2 y una sal aleatoria; nunca en texto plano.
- `PRAGMA foreign_keys = ON` hace que SQLite rechace, por ejemplo, una pista que apunte a un álbum que no existe.
- Hay restricciones `CHECK` (la posición en la lista va de 0 a 100 y la racha nunca es negativa), restricciones `UNIQUE` y borrado en cascada.

---

## Estructura del proyecto

```text
.
├── U3_Songs.csv              # datos originales (500 registros)
└── proyecto/
    ├── limpieza.py           # revisión, limpieza y transformación (pandas)
    ├── crear_bd.py           # modelo de datos en SQLite: 7 tablas
    ├── app.py                # estructuras de datos, algoritmos y los 8 casos de uso
    ├── modelo_datos.mmd      # diagrama entidad-relación (Mermaid)
    ├── sesion_demo.txt       # entradas de ejemplo para el menú interactivo
    └── requirements.txt      # pandas
```

`canciones_limpias.csv` y `musica.db` no están en el repositorio porque se generan con los pasos 1 y 2.

---

## Problemas comunes

| Síntoma | Solución |
|---|---|
| `Falta musica.db: corre primero  python limpieza.py && python crear_bd.py` | Corre los pasos 1 y 2 antes que `app.py`. |
| `FileNotFoundError: ... U3_Songs.csv` | Corre los comandos dentro de `proyecto/`; el CSV debe quedar en la carpeta de arriba. |
| `No module named 'pandas'` | Activa el entorno virtual (paso 2 de la instalación) y vuelve a correr `pip install -r requirements.txt`. |
| Quieres empezar de cero | Borra `musica.db` y vuelve a correr `python crear_bd.py`. |
