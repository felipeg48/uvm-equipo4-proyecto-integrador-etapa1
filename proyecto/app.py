"""Proyecto Integrador, Etapa 1: aplicación de gestión y exploración de listas de reproducción.

Estructuras usadas (tabla del inciso B):
    Catálogo inicial ........ arreglo (list de Python)
    Historial ............... pila (LIFO)
    Cola de reproducción .... cola (FIFO) con nodos enlazados
    Listas de reproducción .. lista enlazada
    Menús o recorridos ...... recursividad
    Búsquedas ............... árbol binario de búsqueda (por artista)
    Buscar canciones ........ búsqueda binaria (por título)
    Ordenamiento ............ quicksort

Uso:
    python app.py                 # menú interactivo (guarda cambios en musica.db)
    python app.py caso <1-8>      # demostración de un caso de uso (sobre una copia en memoria)
    python app.py avanzada        # demostración de la búsqueda avanzada
    python app.py rendimiento     # índice invertido vs. recorrido lineal con 150 000 canciones
    python app.py menu            # recorrido recursivo del árbol de menús
    python app.py prueba          # autoverificación
"""
import bisect
import math
import difflib
import random
import sqlite3
import sys
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from crear_bd import BD, conectar

AQUI = Path(__file__).parent


# ----------------------------------------------------------------- modelo en memoria
@dataclass
class Cancion:
    id: int
    titulo: str
    artista: str
    album: str
    anio: int
    racha: int
    posicion: int
    compositores: str = ""
    productor: str = ""
    ruta: str = ""

    def __str__(self):
        lugar = f"No. {self.posicion}" if self.posicion else "sin posición"
        return f"[{self.id:>3}] {self.titulo} — {self.artista} ({self.anio}, {lugar})"


def normalizar(texto):
    """Minúsculas, sin acentos, apóstrofos ni signos: "Can't, ¡Olé!" -> 'cant ole'."""
    texto = unicodedata.normalize("NFKD", texto.lower().replace("'", "").replace("’", ""))
    texto = "".join(c if c.isalnum() else " " for c in texto if not unicodedata.combining(c))
    return " ".join(texto.split())


# ----------------------------------------------------------------- quicksort
def quicksort(a, clave, desc=False, cont=None):
    """Quicksort recursivo en el lugar (partición de Hoare, pivote al centro).
    Promedio O(n log n), peor caso O(n^2); memoria O(log n) por la recursión."""
    cont = cont if cont is not None else [0]

    def menor(x, y):
        cont[0] += 1
        return clave(x) > clave(y) if desc else clave(x) < clave(y)

    def ordenar(ini, fin):
        if ini >= fin:                      # caso base: 0 o 1 elemento
            return
        pivote = a[(ini + fin) // 2]
        i, j = ini, fin
        while i <= j:
            while menor(a[i], pivote):
                i += 1
            while menor(pivote, a[j]):
                j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i, j = i + 1, j - 1
        ordenar(ini, j)                     # llamada recursiva a la izquierda
        ordenar(i, fin)                     # llamada recursiva a la derecha

    ordenar(0, len(a) - 1)
    return cont[0]


# ----------------------------------------------------------------- búsqueda binaria
def busqueda_binaria(ordenado, titulo):
    """Busca un título en un arreglo ordenado por título normalizado. O(log n).
    Regresa (canciones encontradas, pasos)."""
    objetivo, ini, fin, pasos = normalizar(titulo), 0, len(ordenado) - 1, 0
    while ini <= fin:
        pasos += 1
        medio = (ini + fin) // 2
        actual = normalizar(ordenado[medio].titulo)
        if actual == objetivo:
            i = j = medio                   # puede haber títulos iguales de otros artistas
            while i > 0 and normalizar(ordenado[i - 1].titulo) == objetivo:
                i -= 1
            while j + 1 < len(ordenado) and normalizar(ordenado[j + 1].titulo) == objetivo:
                j += 1
            return ordenado[i:j + 1], pasos
        if actual < objetivo:
            ini = medio + 1
        else:
            fin = medio - 1
    return [], pasos


# ----------------------------------------------------------------- árbol binario de búsqueda
class NodoArbol:
    def __init__(self, clave, cancion):
        self.clave, self.canciones, self.izq, self.der = clave, [cancion], None, None


class ArbolArtistas:
    """ABB con clave = artista normalizado. Buscar e insertar: O(h), h ~ log n en promedio."""

    def __init__(self):
        self.raiz, self.nodos = None, 0

    def insertar(self, cancion):
        self.raiz = self._insertar(self.raiz, normalizar(cancion.artista), cancion)

    def _insertar(self, nodo, clave, cancion):
        if nodo is None:
            self.nodos += 1
            return NodoArbol(clave, cancion)
        if clave == nodo.clave:
            nodo.canciones.append(cancion)
        elif clave < nodo.clave:
            nodo.izq = self._insertar(nodo.izq, clave, cancion)
        else:
            nodo.der = self._insertar(nodo.der, clave, cancion)
        return nodo

    def buscar(self, artista, nodo=None, pasos=0, inicio=True):
        nodo = self.raiz if inicio else nodo
        clave = normalizar(artista)
        if nodo is None:
            return [], pasos
        if clave == nodo.clave:
            return nodo.canciones, pasos + 1
        hijo = nodo.izq if clave < nodo.clave else nodo.der
        return self.buscar(artista, hijo, pasos + 1, False)

    def por_prefijo(self, prefijo, nodo=None, inicio=True, salida=None):
        """Recorrido en orden recursivo que poda las ramas que no pueden contener el prefijo."""
        nodo = self.raiz if inicio else nodo
        salida = [] if salida is None else salida
        if nodo is None:
            return salida
        p = normalizar(prefijo)
        if nodo.clave[:len(p)] >= p:        # a la izquierda puede haber coincidencias
            self.por_prefijo(prefijo, nodo.izq, False, salida)
        if nodo.clave.startswith(p):
            salida.extend(nodo.canciones)
        if nodo.clave[:len(p)] <= p:        # a la derecha también
            self.por_prefijo(prefijo, nodo.der, False, salida)
        return salida

    def altura(self, nodo=None, inicio=True):
        nodo = self.raiz if inicio else nodo
        if nodo is None:
            return 0
        return 1 + max(self.altura(nodo.izq, False), self.altura(nodo.der, False))


# ----------------------------------------------------------------- lista enlazada, cola y pila
class Nodo:
    def __init__(self, cancion):
        self.cancion, self.sig = cancion, None


class ListaReproduccion:
    """Lista enlazada simple con referencia al último nodo: agregar al final O(1)."""

    def __init__(self, nombre):
        self.nombre, self.cabeza, self.ultimo, self.tam = nombre, None, None, 0

    def agregar(self, cancion):
        nuevo = Nodo(cancion)
        if self.cabeza is None:
            self.cabeza = self.ultimo = nuevo
        else:
            self.ultimo.sig = nuevo
            self.ultimo = nuevo
        self.tam += 1

    def insertar_en(self, pos, cancion):
        if pos >= self.tam:
            return self.agregar(cancion)
        nuevo = Nodo(cancion)
        if pos == 0:
            nuevo.sig, self.cabeza = self.cabeza, nuevo
        else:
            prev = self._nodo(pos - 1)
            nuevo.sig, prev.sig = prev.sig, nuevo
        self.tam += 1

    def eliminar(self, id_cancion):
        prev, act = None, self.cabeza
        while act and act.cancion.id != id_cancion:
            prev, act = act, act.sig
        if act is None:
            return None
        if prev is None:
            self.cabeza = act.sig
        else:
            prev.sig = act.sig
        if act is self.ultimo:
            self.ultimo = prev
        self.tam -= 1
        return act.cancion

    def mover(self, id_cancion, nueva_pos):
        cancion = self.eliminar(id_cancion)
        if cancion:
            self.insertar_en(nueva_pos, cancion)

    def _nodo(self, pos):
        act = self.cabeza
        for _ in range(pos):
            act = act.sig
        return act

    def __iter__(self):
        act = self.cabeza
        while act:
            yield act.cancion
            act = act.sig

    def __len__(self):
        return self.tam


class Cola:
    """FIFO con nodos enlazados: encolar y desencolar O(1)."""

    def __init__(self):
        self.frente = self.final = None
        self.tam = 0

    def encolar(self, cancion):
        nuevo = Nodo(cancion)
        if self.final:
            self.final.sig = nuevo
        else:
            self.frente = nuevo
        self.final = nuevo
        self.tam += 1

    def desencolar(self):
        if not self.frente:
            return None
        nodo, self.frente = self.frente, self.frente.sig
        if self.frente is None:
            self.final = None
        self.tam -= 1
        return nodo.cancion

    def __iter__(self):
        act = self.frente
        while act:
            yield act.cancion
            act = act.sig

    def __len__(self):
        return self.tam


class Pila:
    """LIFO sobre arreglo dinámico: apilar y desapilar O(1) amortizado."""

    def __init__(self):
        self._datos = []

    def apilar(self, x):
        self._datos.append(x)

    def desapilar(self):
        return self._datos.pop() if self._datos else None

    def cima(self):
        return self._datos[-1] if self._datos else None

    def __iter__(self):                      # de la cima hacia el fondo
        return reversed(self._datos)

    def __len__(self):
        return len(self._datos)


# ----------------------------------------------------------------- índice invertido (búsqueda avanzada)
class IndiceInvertido:
    """palabra -> {id: peso}. El vocabulario ordenado permite buscar por prefijo con bisect."""
    PESOS = {"titulo": 3, "artista": 2, "album": 1, "compositores": 1, "productor": 1}

    def __init__(self):
        self.mapa, self.vocab = {}, []

    def agregar(self, c):
        for campo, peso in self.PESOS.items():
            for palabra in normalizar(getattr(c, campo)).split():
                if palabra not in self.mapa:
                    self.mapa[palabra] = {}
                    bisect.insort(self.vocab, palabra)
                self.mapa[palabra][c.id] = max(self.mapa[palabra].get(c.id, 0), peso)

    def prefijo(self, p):
        """Todas las palabras que empiezan con p: O(log V + k)."""
        i = bisect.bisect_left(self.vocab, p)
        while i < len(self.vocab) and self.vocab[i].startswith(p):
            yield self.vocab[i]
            i += 1


# ----------------------------------------------------------------- aplicación
class App:
    def __init__(self, con, id_usuario=1):
        self.con, self.id_usuario = con, id_usuario
        self.catalogo = []                    # arreglo
        self.por_id = {}
        self.arbol = ArbolArtistas()
        self.indice = IndiceInvertido()
        self.cola = Cola()
        self.historial = Pila()
        self.listas = {}
        self.favoritos = set()
        sql = ("SELECT p.id_pista, p.nombre, ar.nombre, al.nombre, CAST(substr(al.fecha_lanzamiento, 1, 4) AS INT), "
               "p.racha, p.posicion, p.compositores, p.productor, p.ruta FROM pistas p "
               "JOIN albumes al USING (id_album) JOIN artistas ar USING (id_artista) ORDER BY p.id_pista")
        for fila in con.execute(sql):
            self._alta_en_memoria(Cancion(*fila))
        self.ordenado = self._ordenar_por_titulo()
        self._cargar_listas()

    def _alta_en_memoria(self, c):
        self.catalogo.append(c)
        self.por_id[c.id] = c
        self.arbol.insertar(c)
        self.indice.agregar(c)

    def _ordenar_por_titulo(self):
        copia = self.catalogo[:]
        quicksort(copia, lambda c: normalizar(c.titulo))
        return copia

    def _cargar_listas(self):
        for id_lista, nombre in self.con.execute(
                "SELECT id_lista, nombre FROM listas_reproduccion WHERE id_usuario = ?", (self.id_usuario,)):
            lista = ListaReproduccion(nombre)
            for (id_pista,) in self.con.execute(
                    "SELECT id_pista FROM lista_pista WHERE id_lista = ? ORDER BY orden", (id_lista,)):
                lista.agregar(self.por_id[id_pista])
            self.listas[nombre] = lista
        if "Favoritos" in self.listas:
            self.favoritos = {c.id for c in self.listas["Favoritos"]}

    # 1. Registrar canciones
    def registrar(self, titulo, artista, album, anio, compositores="", productor=""):
        con = self.con
        con.execute("INSERT OR IGNORE INTO artistas (nombre) VALUES (?)", (artista,))
        (id_ar,) = con.execute("SELECT id_artista FROM artistas WHERE nombre = ?", (artista,)).fetchone()
        con.execute("INSERT OR IGNORE INTO albumes (id_artista, nombre, fecha_lanzamiento) VALUES (?, ?, ?)",
                    (id_ar, album, str(anio)))
        (id_al,) = con.execute("SELECT id_album FROM albumes WHERE id_artista = ? AND nombre = ?",
                               (id_ar, album)).fetchone()
        existe = con.execute("SELECT 1 FROM pistas WHERE id_album = ? AND nombre = ? COLLATE NOCASE",
                             (id_al, titulo)).fetchone()
        if existe:
            raise ValueError(f"'{titulo}' de {artista} ya está en el catálogo")
        cur = con.execute("INSERT INTO pistas (id_album, nombre, ruta, compositores, productor) "
                          "VALUES (?, ?, '', ?, ?)", (id_al, titulo, compositores, productor))
        ruta = f"musica/{id_ar:03d}/{cur.lastrowid:04d}.mp3"
        con.execute("UPDATE pistas SET ruta = ? WHERE id_pista = ?", (ruta, cur.lastrowid))
        con.commit()
        c = Cancion(cur.lastrowid, titulo, artista, album, anio, 0, 0, compositores, productor, ruta)
        self._alta_en_memoria(c)
        claves = [normalizar(x.titulo) for x in self.ordenado]   # mantiene el arreglo ordenado: O(n)
        self.ordenado.insert(bisect.bisect_left(claves, normalizar(titulo)), c)
        return c

    # 2. Buscar canciones (búsqueda binaria por título)
    def buscar_titulo(self, titulo):
        return busqueda_binaria(self.ordenado, titulo)

    # 3. Crear listas de reproducción
    def crear_lista(self, nombre, ids):
        lista = ListaReproduccion(nombre)
        for i in ids:
            lista.agregar(self.por_id[i])
        self.listas[nombre] = lista
        self.guardar_lista(lista)
        return lista

    def guardar_lista(self, lista):
        self.con.execute("INSERT OR IGNORE INTO listas_reproduccion (id_usuario, nombre) VALUES (?, ?)",
                         (self.id_usuario, lista.nombre))
        (id_lista,) = self.con.execute("SELECT id_lista FROM listas_reproduccion WHERE id_usuario = ? "
                                       "AND nombre = ?", (self.id_usuario, lista.nombre)).fetchone()
        self.con.execute("DELETE FROM lista_pista WHERE id_lista = ?", (id_lista,))
        self.con.executemany("INSERT INTO lista_pista (id_lista, id_pista, orden) VALUES (?, ?, ?)",
                             [(id_lista, c.id, n) for n, c in enumerate(lista, 1)])
        self.con.commit()
        return id_lista

    # 4. Reproducir canciones (cola) y 5. historial (pila)
    def encolar(self, canciones):
        for c in canciones:
            self.cola.encolar(c)

    def reproducir_siguiente(self):
        c = self.cola.desencolar()
        if c:
            self.historial.apilar(c)
        return c

    def anterior(self):
        """Saca la canción actual del historial y regresa a la que estaba antes."""
        self.historial.desapilar()
        return self.historial.cima()

    # 6. Favoritos (conjunto hash + lista 'Favoritos' en la BD)
    def alternar_favorito(self, id_cancion):
        if id_cancion in self.favoritos:
            self.favoritos.remove(id_cancion)
        else:
            self.favoritos.add(id_cancion)
        lista = ListaReproduccion("Favoritos")
        for c in self.catalogo:
            if c.id in self.favoritos:
                lista.agregar(c)
        self.listas["Favoritos"] = lista
        self.guardar_lista(lista)
        return id_cancion in self.favoritos

    # 7. Ordenamiento (quicksort)
    CAMPOS = {"titulo": lambda c: normalizar(c.titulo), "artista": lambda c: normalizar(c.artista),
              "anio": lambda c: c.anio, "racha": lambda c: c.racha,
              "posicion": lambda c: c.posicion or 999}

    def ordenar(self, campo, desc=False):
        copia = self.catalogo[:]
        comparaciones = quicksort(copia, self.CAMPOS[campo], desc)
        return copia, comparaciones

    # 8. Búsqueda eficiente (árbol binario por artista)
    def buscar_artista(self, artista):
        return self.arbol.buscar(artista)

    # h) Búsqueda avanzada
    def buscar_avanzado(self, texto="", anio_desde=None, anio_hasta=None, max_posicion=None,
                        min_racha=None, limite=10):
        """1) cada palabra se expande por prefijo en el índice invertido (bisect);
        2) se intersectan los conjuntos empezando por el más chico (AND);
        3) se filtra por año, posición y racha; 4) se ordena por relevancia con quicksort.
        Costo: O(t·(log V + k) + r log r), donde r = candidatos; no recorre todo el catálogo."""
        palabras = normalizar(texto).split()
        sugerencia = None
        if palabras:
            conjuntos = []
            for p in palabras:
                puntos = {}
                for w in self.indice.prefijo(p):
                    for id_c, peso in self.indice.mapa[w].items():
                        puntos[id_c] = max(puntos.get(id_c, 0), peso + (1 if w == p else 0))
                if not puntos:                  # tolerancia a errores de dedo
                    cerca = difflib.get_close_matches(p, self.indice.vocab, n=1, cutoff=0.75)
                    if cerca:
                        sugerencia = cerca[0]
                        puntos = {i: pz for i, pz in self.indice.mapa[cerca[0]].items()}
                conjuntos.append(puntos)
            conjuntos.sort(key=len)
            candidatos = {i: conjuntos[0][i] for i in conjuntos[0]
                          if all(i in otro for otro in conjuntos[1:])}
            for otro in conjuntos[1:]:
                for i in candidatos:
                    candidatos[i] += otro[i]
        else:
            candidatos = {c.id: 0 for c in self.catalogo}
        resultado = []
        for i, puntos in candidatos.items():
            c = self.por_id[i]
            if anio_desde and c.anio < anio_desde or anio_hasta and c.anio > anio_hasta:
                continue
            if max_posicion and not (0 < c.posicion <= max_posicion):
                continue
            if min_racha and c.racha < min_racha:
                continue
            bono = (101 - c.posicion) / 100 if c.posicion else 0   # desempate por éxito en listas
            resultado.append((puntos + bono, c))
        quicksort(resultado, lambda x: x[0], desc=True)
        return [c for _, c in resultado[:limite]], len(resultado), sugerencia


# ----------------------------------------------------------------- menús recursivos
MENU = {
    "titulo": "Menú principal",
    "opciones": [
        {"titulo": "Catálogo", "opciones": [
            {"titulo": "Registrar canción", "accion": "registrar"},
            {"titulo": "Ordenar catálogo", "accion": "ordenar"}]},
        {"titulo": "Buscar", "opciones": [
            {"titulo": "Por título (búsqueda binaria)", "accion": "titulo"},
            {"titulo": "Por artista (árbol binario)", "accion": "artista"},
            {"titulo": "Búsqueda avanzada", "accion": "avanzada"}]},
        {"titulo": "Mis listas", "opciones": [
            {"titulo": "Crear lista", "accion": "crear_lista"},
            {"titulo": "Ver listas", "accion": "ver_listas"},
            {"titulo": "Marcar o quitar favorito", "accion": "favorito"}]},
        {"titulo": "Reproducción", "opciones": [
            {"titulo": "Agregar a la cola", "accion": "encolar"},
            {"titulo": "Reproducir siguiente", "accion": "siguiente"},
            {"titulo": "Ver historial", "accion": "historial"}]},
    ],
}


def recorrer_menu(nodo, nivel=0, ruta="0"):
    """Recorrido en preorden recursivo del árbol de menús."""
    marca = "" if nivel == 0 else "  " * (nivel - 1) + "└─ "
    tipo = f"  -> acción '{nodo['accion']}'" if "accion" in nodo else ""
    print(f"{marca}{ruta + ' ' if nivel else ''}{nodo['titulo']}{tipo}")
    total = 1
    for i, hijo in enumerate(nodo.get("opciones", []), 1):
        total += recorrer_menu(hijo, nivel + 1, f"{ruta}.{i}" if nivel else str(i))
    return total


def leer(mensaje):
    valor = input(mensaje)
    if not sys.stdin.isatty():              # al leer de un archivo, muestra lo que "teclea" el usuario
        print(valor)
    return valor.strip()


def navegar(app, nodo):
    """Cada submenú es una llamada recursiva; '0' regresa al nivel anterior (caso base)."""
    while True:
        print(f"\n== {nodo['titulo']} ==")
        for i, op in enumerate(nodo["opciones"], 1):
            print(f"  {i}. {op['titulo']}")
        print("  0. Regresar" if nodo is not MENU else "  0. Salir")
        try:
            eleccion = leer("> ")
        except EOFError:
            return
        if eleccion == "0":
            return
        if not eleccion.isdigit() or not 1 <= int(eleccion) <= len(nodo["opciones"]):
            print("Opción no válida")
            continue
        hijo = nodo["opciones"][int(eleccion) - 1]
        if "opciones" in hijo:
            navegar(app, hijo)               # recursión: entrar al submenú
        else:
            try:
                ACCIONES[hijo["accion"]](app)
            except (ValueError, KeyError, sqlite3.Error) as e:   # entrada inválida: avisa y sigue
                print("No se pudo:", e)


def _imprimir(canciones, limite=10):
    for c in canciones[:limite]:
        print("  ", c)
    if not canciones:
        print("   (sin resultados)")


ACCIONES = {
    "registrar": lambda a: print("Registrada:", a.registrar(leer("Título: "), leer("Artista: "),
                                                            leer("Álbum: "), int(leer("Año: ") or 0))),
    "ordenar": lambda a: _imprimir(a.ordenar(leer("Campo (titulo/artista/anio/racha/posicion): "),
                                             leer("¿Descendente? (s/n): ") == "s")[0]),
    "titulo": lambda a: _imprimir(a.buscar_titulo(leer("Título exacto: "))[0]),
    "artista": lambda a: _imprimir(a.buscar_artista(leer("Artista: "))[0]),
    "avanzada": lambda a: _imprimir(a.buscar_avanzado(leer("Palabras: "))[0]),
    "crear_lista": lambda a: print("Lista creada:", a.crear_lista(
        leer("Nombre: "), [int(x) for x in leer("IDs separados por coma: ").split(",")]).nombre),
    "ver_listas": lambda a: [(print(f"{n} ({len(l)})"), _imprimir(list(l))) for n, l in a.listas.items()],
    "favorito": lambda a: print("Favorito" if a.alternar_favorito(int(leer("ID: "))) else "Quitado"),
    "encolar": lambda a: a.encolar([a.por_id[int(x)] for x in leer("IDs separados por coma: ").split(",")]),
    "siguiente": lambda a: print("▶", a.reproducir_siguiente() or "La cola está vacía"),
    "historial": lambda a: _imprimir(list(a.historial)),
}


# ----------------------------------------------------------------- demostraciones (evidencias)
def copia_en_memoria():
    """Las demostraciones trabajan sobre una copia, así no ensucian musica.db."""
    mem = sqlite3.connect(":memory:")
    conectar().backup(mem)
    mem.execute("PRAGMA foreign_keys = ON")
    return mem


def encabezado(texto):
    print(f"\n{'=' * 78}\n {texto}\n{'=' * 78}")


def caso(n, app):
    if n == 1:
        encabezado("Caso 1. Registrar canciones (arreglo + BD + árbol + índice)")
        print(f"Canciones en el arreglo antes: {len(app.catalogo)}")
        c = app.registrar("Bohemian Rhapsody", "Queen", "A Night at the Opera", 1975,
                          "Freddie Mercury", "Roy Thomas Baker")
        print("Registrada:", c, "\n   ruta:", c.ruta)
        print(f"Canciones en el arreglo después: {len(app.catalogo)}")
        print("Fila en la BD:", app.con.execute(
            "SELECT p.id_pista, p.nombre, ar.nombre, al.nombre FROM pistas p JOIN albumes al USING (id_album) "
            "JOIN artistas ar USING (id_artista) WHERE p.id_pista = ?", (c.id,)).fetchone())
        print("Ya se encuentra con búsqueda binaria:", app.buscar_titulo("bohemian rhapsody")[0][0])
        print("...y en el árbol por artista:", app.buscar_artista("QUEEN")[0][0])
        print("\nIntento de registrar la misma canción otra vez:")
        try:
            app.registrar("Bohemian Rhapsody", "Queen", "A Night at the Opera", 1975)
        except ValueError as e:
            print("   rechazado ->", e)
    elif n == 2:
        encabezado("Caso 2. Buscar canciones por título (búsqueda binaria, O(log n))")
        print(f"Arreglo ordenado con quicksort: {len(app.ordenado)} títulos "
              f"('{app.ordenado[0].titulo}' ... '{app.ordenado[-1].titulo}')")
        for t in ["Miss You", "cant help falling in love", "SUITE: JUDY BLUE EYES", "Despacito"]:
            res, pasos = app.buscar_titulo(t)
            print(f"\nbuscar('{t}') -> {pasos} comparaciones (búsqueda lineal: hasta {len(app.ordenado)})")
            _imprimir(res)
    elif n == 3:
        encabezado("Caso 3. Crear listas de reproducción (lista enlazada)")
        ids = [c.id for c in app.buscar_avanzado("rolling stones")[0]][:2] + [9, 44, 53]
        lista = app.crear_lista("Para correr", ids)
        print(f"Lista '{lista.nombre}' con {len(lista)} nodos:")
        _imprimir(list(lista))
        print("\nmover(id 44, posición 0)  -> The Twist pasa al inicio sin recorrer arreglos")
        lista.mover(44, 0)
        print("eliminar(id 9)            -> se reconecta el nodo anterior con el siguiente")
        lista.eliminar(9)
        print("insertar_en(2, id 140)    -> se crea un nodo y se enlaza en la posición 2")
        lista.insertar_en(2, app.por_id[140])
        print("\nRecorrido cabeza -> último:")
        print("  " + " -> ".join(c.titulo for c in lista) + " -> None")
        id_lista = app.guardar_lista(lista)
        print("\nGuardada en la BD (tabla lista_pista):")
        for fila in app.con.execute("SELECT lp.id_lista, lp.orden, lp.id_pista, p.nombre FROM lista_pista lp "
                                    "JOIN pistas p USING (id_pista) WHERE id_lista = ? ORDER BY orden", (id_lista,)):
            print("  ", fila)
    elif n in (4, 5):
        encabezado("Caso 4. Reproducir canciones (cola FIFO)" if n == 4 else "Caso 5. Historial (pila LIFO)")
        app.encolar(app.buscar_artista("The Beatles")[0])
        app.encolar([app.por_id[1]])
        print("Cola de reproducción (frente -> final):")
        print("  " + " | ".join(c.titulo for c in app.cola))
        for _ in range(4):
            c = app.reproducir_siguiente()
            print(f"▶ Reproduciendo: {c.titulo} — {c.artista}   [{c.ruta}]  (quedan {len(app.cola)} en cola)")
        print("Cola restante:", " | ".join(c.titulo for c in app.cola))
        if n == 5:
            print("\nHistorial (cima -> fondo):")
            for i, c in enumerate(app.historial):
                print(f"  {'cima ->' if i == 0 else '       '} {c.titulo}")
            print("\nBotón 'anterior' (desapilar):")
            print("   ahora suena:", app.anterior().titulo)
            print("   ahora suena:", app.anterior().titulo)
            print(f"Historial con {len(app.historial)} elementos; cima = '{app.historial.cima().titulo}'")
    elif n == 6:
        encabezado("Caso 6. Favoritos (conjunto hash, pertenencia O(1))")
        for i in (3, 44, 126, 3):
            estado = app.alternar_favorito(i)
            print(f"alternar_favorito({i:>3}) -> {'agregado' if estado else 'quitado'}: {app.por_id[i].titulo}")
        print(f"\n¿Es favorito el id 44?  {44 in app.favoritos}")
        print(f"¿Es favorito el id 3?   {3 in app.favoritos}")
        print("\nGuardados como la lista 'Favoritos' del usuario:")
        for fila in app.con.execute("SELECT l.nombre, lp.orden, p.nombre FROM listas_reproduccion l "
                                    "JOIN lista_pista lp USING (id_lista) JOIN pistas p USING (id_pista) "
                                    "WHERE l.nombre = 'Favoritos' ORDER BY lp.orden"):
            print("  ", fila)
    elif n == 7:
        encabezado("Caso 7. Ordenamiento de canciones (quicksort)")
        for campo, desc in [("racha", True), ("anio", False), ("artista", False)]:
            res, comp = app.ordenar(campo, desc)
            assert [app.CAMPOS[campo](c) for c in res] == sorted(map(app.CAMPOS[campo], app.catalogo), reverse=desc)
            print(f"\nordenar('{campo}', desc={desc}) -> {comp} comparaciones "
                  f"(n log2 n ≈ {int(len(res) * math.log2(len(res)))}; n² = {len(res) ** 2})")
            for c in res[:4]:
                print(f"   {c}  racha={c.racha}")
        print("\nVerificado contra sorted() de Python: mismo orden en los 3 casos.")
    elif n == 8:
        encabezado("Caso 8. Búsqueda eficiente por artista (árbol binario de búsqueda)")
        print(f"Nodos (artistas): {app.arbol.nodos}   altura: {app.arbol.altura()}   "
              f"mínimo teórico ⌈log2(n+1)⌉ = {app.arbol.nodos.bit_length()}")
        for nombre in ["The Beatles", "nirvana", "Bad Bunny"]:
            res, pasos = app.buscar_artista(nombre)
            print(f"\nbuscar('{nombre}') -> {pasos} nodos visitados")
            _imprimir(res)
        print("\nPor prefijo 'the r' (recorrido en orden con poda):")
        _imprimir(app.arbol.por_prefijo("the r"))


def demo_avanzada(app):
    encabezado("h) Búsqueda avanzada: índice invertido + prefijos + filtros + relevancia")
    pruebas = [
        ("love", {}),
        ("love", {"anio_desde": 1970, "anio_hasta": 1989, "max_posicion": 10}),
        ("jagger rich", {}),
        ("", {"min_racha": 25, "max_posicion": 1}),
        ("nirvanna", {}),
    ]
    for texto, filtros in pruebas:
        t0 = time.perf_counter()
        res, total, sug = app.buscar_avanzado(texto, **filtros, limite=4)
        ms = (time.perf_counter() - t0) * 1000
        print(f"\nbuscar_avanzado('{texto}', {filtros}) -> {total} resultados en {ms:.3f} ms")
        if sug:
            print(f"   ¿Quisiste decir '{sug}'? (difflib)")
        _imprimir(res, 4)


def rendimiento():
    encabezado("Inmediatez: catálogo masivo de 150 000 canciones (150 reales × 1 000)")
    app = App(copia_en_memoria())
    base = app.catalogo[:]
    grande = App.__new__(App)
    grande.catalogo, grande.por_id, grande.indice = [], {}, IndiceInvertido()
    t0 = time.perf_counter()
    for k in range(1000):
        for c in base:
            nueva = Cancion(k * 1000 + c.id, c.titulo, c.artista, c.album, c.anio, c.racha, c.posicion,
                            c.compositores, c.productor)
            grande.catalogo.append(nueva)
            grande.por_id[nueva.id] = nueva
    for c in base:                            # el texto se repite: el índice se arma por canción base
        grande.indice.agregar(c)
    for palabra, ids in grande.indice.mapa.items():
        grande.indice.mapa[palabra] = {k * 1000 + i: p for i, p in ids.items() for k in range(1000)}
    print(f"Catálogo e índice construidos en {time.perf_counter() - t0:.2f} s "
          f"({len(grande.catalogo):,} canciones, {len(grande.indice.vocab):,} palabras)")
    print(f"\n{'consulta':<22}{'lineal (ms)':>14}{'índice (ms)':>14}{'resultados':>12}{'veces más rápido':>18}")
    for texto in ["love", "jagger richards", "suite judy", "zeppelin", "despacito"]:
        palabras = normalizar(texto).split()
        t0 = time.perf_counter()
        lineal = []                          # recorre las 150 000 canciones, una por una: O(n)
        for c in grande.catalogo:
            texto_c = normalizar(f"{c.titulo} {c.artista} {c.album} {c.compositores} {c.productor}").split()
            if all(any(w.startswith(p) for w in texto_c) for p in palabras):
                lineal.append(c)
        t_lin = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter()
        _, total, _ = App.buscar_avanzado(grande, texto, limite=10)
        t_idx = (time.perf_counter() - t0) * 1000
        print(f"{texto:<22}{t_lin:>14.1f}{t_idx:>14.1f}{total:>12,}{t_lin / max(t_idx, 1e-3):>17.0f}x")
        assert total == len(lineal)          # mismos resultados, distinto costo


def prueba():
    app = App(copia_en_memoria())
    datos = [random.randint(0, 50) for _ in range(500)]
    quicksort(datos, lambda x: x)
    assert datos == sorted(datos)
    assert app.buscar_titulo("MISS you")[0][0].artista == "The Rolling Stones"
    assert app.buscar_titulo("no existe")[0] == []
    assert len(app.buscar_artista("the beatles")[0]) == 4
    lista = ListaReproduccion("x")
    for i in (1, 2, 3):
        lista.agregar(app.por_id[i])
    lista.mover(3, 0)
    lista.eliminar(2)
    assert [c.id for c in lista] == [3, 1] and lista.ultimo.cancion.id == 1
    app.encolar([app.por_id[1], app.por_id[2]])
    assert app.reproducir_siguiente().id == 1 and app.historial.cima().id == 1
    assert app.buscar_avanzado("nirvanna")[2] == "nirvana"
    print("prueba: todo correcto")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not BD.exists():
        sys.exit("Falta musica.db: corre primero  python limpieza.py && python crear_bd.py")
    if args[:1] == ["caso"]:
        for n in (args[1:] or "12345678"):
            caso(int(n), App(copia_en_memoria()))     # cada caso parte del catálogo inicial
    elif args[:1] == ["avanzada"]:
        demo_avanzada(App(copia_en_memoria()))
    elif args[:1] == ["rendimiento"]:
        rendimiento()
    elif args[:1] == ["menu"]:
        print(f"\nTotal de nodos recorridos: {recorrer_menu(MENU)}")
    elif args[:1] == ["prueba"]:
        prueba()
    else:
        navegar(App(conectar()), MENU)
