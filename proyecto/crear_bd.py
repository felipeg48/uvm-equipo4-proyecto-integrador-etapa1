"""Proyecto Integrador, Etapa 1: base de datos SQLite de la aplicación musical.

Uso:
    python crear_bd.py                 # crea musica.db y carga canciones_limpias.csv
    python crear_bd.py tabla <nombre>  # muestra el código de creación de la tabla y sus relaciones
    python crear_bd.py resumen         # cuenta registros y prueba una consulta con JOIN
"""
import csv
import hashlib
import os
import sqlite3
import sys
from pathlib import Path

AQUI = Path(__file__).parent
BD = AQUI / "musica.db"
CSV = AQUI / "canciones_limpias.csv"

# El orden importa: cada tabla solo apunta a tablas creadas antes que ella.
TABLAS = {
    "usuarios": """
CREATE TABLE usuarios (
    id_usuario       INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre           TEXT NOT NULL,
    correo           TEXT NOT NULL UNIQUE,
    contrasena_hash  TEXT NOT NULL,          -- nunca se guarda la contraseña en claro
    fecha_nacimiento TEXT NOT NULL            -- formato AAAA-MM-DD
)""",
    "artistas": """
CREATE TABLE artistas (
    id_artista INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre     TEXT NOT NULL UNIQUE,
    genero     TEXT NOT NULL DEFAULT 'Sin clasificar'
)""",
    "albumes": """
CREATE TABLE albumes (
    id_album          INTEGER PRIMARY KEY AUTOINCREMENT,
    id_artista        INTEGER NOT NULL,
    nombre            TEXT NOT NULL,
    fecha_lanzamiento TEXT,                   -- AAAA-MM o AAAA
    disquera          TEXT,
    UNIQUE (id_artista, nombre),
    FOREIGN KEY (id_artista) REFERENCES artistas (id_artista)
        ON UPDATE CASCADE ON DELETE CASCADE
)""",
    "pistas": """
CREATE TABLE pistas (
    id_pista     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_album     INTEGER NOT NULL,
    nombre       TEXT NOT NULL,
    duracion_seg INTEGER,                     -- se llena al cargar el archivo de audio
    ruta         TEXT NOT NULL,
    compositores TEXT,
    productor    TEXT,
    sello        TEXT,
    racha        INTEGER NOT NULL DEFAULT 0 CHECK (racha >= 0),
    posicion     INTEGER NOT NULL DEFAULT 0 CHECK (posicion BETWEEN 0 AND 100),
    estado_lista TEXT,
    FOREIGN KEY (id_album) REFERENCES albumes (id_album)
        ON UPDATE CASCADE ON DELETE CASCADE
)""",
    "listas_reproduccion": """
CREATE TABLE listas_reproduccion (
    id_lista       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario     INTEGER NOT NULL,
    nombre         TEXT NOT NULL,
    fecha_creacion TEXT NOT NULL DEFAULT (date('now')),
    UNIQUE (id_usuario, nombre),
    FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario)
        ON DELETE CASCADE
)""",
    "lista_pista": """
CREATE TABLE lista_pista (
    id_lista INTEGER NOT NULL,
    id_pista INTEGER NOT NULL,
    orden    INTEGER NOT NULL,
    PRIMARY KEY (id_lista, id_pista),
    FOREIGN KEY (id_lista) REFERENCES listas_reproduccion (id_lista) ON DELETE CASCADE,
    FOREIGN KEY (id_pista) REFERENCES pistas (id_pista) ON DELETE CASCADE
)""",
    "seguidores": """
CREATE TABLE seguidores (
    id_usuario  INTEGER NOT NULL,
    id_artista  INTEGER NOT NULL,
    fecha_desde TEXT NOT NULL DEFAULT (date('now')),
    PRIMARY KEY (id_usuario, id_artista),
    FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario) ON DELETE CASCADE,
    FOREIGN KEY (id_artista) REFERENCES artistas (id_artista) ON DELETE CASCADE
)""",
}

INDICES = [
    "CREATE INDEX idx_pistas_nombre ON pistas (nombre COLLATE NOCASE)",
    "CREATE INDEX idx_pistas_album ON pistas (id_album)",
    "CREATE INDEX idx_albumes_artista ON albumes (id_artista)",
]

USUARIOS_DEMO = [
    ("Ana López", "ana@correo.mx", "clave-ana", "2001-04-12"),
    ("Luis Pérez", "luis@correo.mx", "clave-luis", "1998-11-30"),
    ("Sofía Ramírez", "sofia@correo.mx", "clave-sofia", "2003-07-05"),
]
SEGUIDORES_DEMO = [("ana@correo.mx", "The Beatles"), ("ana@correo.mx", "Nirvana"),
                   ("luis@correo.mx", "Elvis Presley"), ("sofia@correo.mx", "The Beatles")]


def hash_contrasena(clave, sal=None):
    sal = sal or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, 200_000)
    return sal.hex() + "$" + h.hex()


def conectar(ruta=BD):
    con = sqlite3.connect(ruta)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def crear():
    BD.unlink(missing_ok=True)
    con = conectar()
    for sql in TABLAS.values():
        con.execute(sql)
    for sql in INDICES:
        con.execute(sql)

    with open(CSV, encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            con.execute("INSERT OR IGNORE INTO artistas (nombre) VALUES (?)", (fila["ARTISTA"],))
            (id_artista,) = con.execute("SELECT id_artista FROM artistas WHERE nombre = ?",
                                        (fila["ARTISTA"],)).fetchone()
            con.execute("INSERT OR IGNORE INTO albumes (id_artista, nombre, fecha_lanzamiento, disquera) "
                        "VALUES (?, ?, ?, ?)",
                        (id_artista, fila["ÁLBUM"], fila["LANZAMIENTO"], fila["DISQUERA"]))
            (id_album,) = con.execute("SELECT id_album FROM albumes WHERE id_artista = ? AND nombre = ?",
                                      (id_artista, fila["ÁLBUM"])).fetchone()
            cur = con.execute(
                "INSERT INTO pistas (id_album, nombre, ruta, compositores, productor, sello, racha, "
                "posicion, estado_lista) VALUES (?, ?, '', ?, ?, ?, ?, ?, ?)",
                (id_album, fila["TÍTULO"], fila["COMPOSITORES"], fila["PRODUCTOR"], fila["SELLO"],
                 int(fila["RACHA"]), int(fila["POSICIÓN"]), fila["ESTADO_LISTA"]))
            con.execute("UPDATE pistas SET ruta = ? WHERE id_pista = ?",
                        (f"musica/{id_artista:03d}/{cur.lastrowid:04d}.mp3", cur.lastrowid))

    for nombre, correo, clave, nacimiento in USUARIOS_DEMO:
        con.execute("INSERT INTO usuarios (nombre, correo, contrasena_hash, fecha_nacimiento) "
                    "VALUES (?, ?, ?, ?)", (nombre, correo, hash_contrasena(clave), nacimiento))
    for correo, artista in SEGUIDORES_DEMO:
        con.execute("INSERT INTO seguidores (id_usuario, id_artista) "
                    "SELECT u.id_usuario, a.id_artista FROM usuarios u, artistas a "
                    "WHERE u.correo = ? AND a.nombre = ?", (correo, artista))
    con.commit()
    return con


def mostrar_tabla(nombre):
    con = conectar()
    print(f"-- Código de creación (crear_bd.py, TABLAS['{nombre}'])", TABLAS[nombre].rstrip() + ";", sep="")
    print(f"\n>>> PRAGMA table_info({nombre})")
    print(f"{'#':<3}{'columna':<18}{'tipo':<9}{'not null':<10}{'default':<18}pk")
    for cid, col, tipo, nn, default, pk in con.execute(f"PRAGMA table_info({nombre})"):
        print(f"{cid:<3}{col:<18}{tipo:<9}{nn:<10}{str(default):<18}{pk}")
    fks = con.execute(f"PRAGMA foreign_key_list({nombre})").fetchall()
    print(f"\n>>> PRAGMA foreign_key_list({nombre})")
    if not fks:
        print("(sin claves foráneas: es tabla padre)")
    for fk in fks:
        print(f"{nombre}.{fk[3]}  ->  {fk[2]}.{fk[4]}   on update {fk[5]}, on delete {fk[6]}")
    hijas = [t for t in TABLAS if any(fk[2] == nombre for fk in con.execute(f"PRAGMA foreign_key_list({t})"))]
    print(f"Tablas que dependen de '{nombre}': {', '.join(hijas) or 'ninguna'}")
    print(f"Registros actuales: {con.execute(f'SELECT COUNT(*) FROM {nombre}').fetchone()[0]}")


def resumen():
    con = conectar()
    print(">>> Registros por tabla")
    for t in TABLAS:
        print(f"  {t:<20}{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>5}")
    print("\n>>> Integridad: PRAGMA foreign_key_check ->", con.execute("PRAGMA foreign_key_check").fetchall() or "sin errores")
    print("\n>>> JOIN pistas-albumes-artistas (5 canciones que llegaron al No. 1)")
    sql = ("SELECT p.id_pista, p.nombre, ar.nombre, al.nombre, al.fecha_lanzamiento, p.racha "
           "FROM pistas p JOIN albumes al USING (id_album) JOIN artistas ar USING (id_artista) "
           "WHERE p.posicion = 1 ORDER BY p.racha DESC LIMIT 5")
    for fila in con.execute(sql):
        print("  ", fila)
    print("\n>>> Usuarios y artistas que siguen (seguidores)")
    sql = ("SELECT u.nombre, a.nombre FROM seguidores s JOIN usuarios u USING (id_usuario) "
           "JOIN artistas a USING (id_artista)")
    for fila in con.execute(sql):
        print("  ", fila)
    print("\n>>> Prueba de integridad: insertar pista con id_album inexistente")
    try:
        con.execute("INSERT INTO pistas (id_album, nombre, ruta) VALUES (9999, 'X', 'x.mp3')")
    except sqlite3.IntegrityError as e:
        print("   rechazado por SQLite:", e)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "tabla":
        mostrar_tabla(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "resumen":
        resumen()
    else:
        con = crear()
        print(f"Base creada: {BD.name}")
        for t in TABLAS:
            print(f"  {t:<20}{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>5} registros")
