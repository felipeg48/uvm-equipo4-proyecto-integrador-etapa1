"""Proyecto Integrador, Etapa 1: revisión, limpieza y transformación de U3_Songs.csv.

Uso:
    python limpieza.py              # corre todo y guarda canciones_limpias.csv
    python limpieza.py <paso>       # corre todo, pero solo imprime la evidencia de <paso>
Pasos: revision, a, b, c, d, e, validacion, correccion, final
"""
import re
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
ORIGEN = AQUI.parent / "U3_Songs.csv"
DESTINO = AQUI / "canciones_limpias.csv"

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)
pd.set_option("display.max_colwidth", 28)

MESES = {"jan": 1, "feb": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7,
         "aug": 8, "august": 8, "sept": 9, "oct": 10, "nov": 11, "dec": 12}

# Comprobado con la columna DESCRIPCIÓN: "Written by Stills for ex-girlfriend Judy Collins" y
# "the National Guard killed four protesters at Kent State" (Suite: Judy Blue Eyes y Ohio).
REGISTROS = {("Stills and Nash", "Crosby"): ("Suite: Judy Blue Eyes", "Crosby, Stills and Nash"),
             ("Stills", "Crosby"): ("Ohio", "Crosby, Stills, Nash and Young")}
CONTRACCIONES = {"Cant": "Can't", "Im": "I'm", "Aint": "Ain't", "Dont": "Don't", "Weve": "We've",
                 "Its": "It's", "Tonights": "Tonight's", "Years": "Year's", "Cmon": "C'mon",
                 "Pimpin": "Pimpin'", "Rollin": "Rollin'", "Walkin": "Walkin'", "Nuthin": "Nuthin'",
                 "N": "'N"}
ALBUMES = {"Something' Else": "Something Else"}
ARTISTAS = {"Rolling Stones": "The Rolling Stones"}
PERSONAS = {"Bob Erzin": "Bob Ezrin", "Ronald lsley": "Ronald Isley", "Ian Gillian": "Ian Gillan"}


def titulo(texto):
    print(f"\n=== {texto} ===")


def revision(df, ver):
    if ver:
        titulo("Revisión inicial del archivo original")
        print(f"Filas: {len(df)}   Columnas: {df.shape[1]}")
        print(df.drop(columns="description").head(5).to_string())
        print("\nNulos por columna:")
        print(df.isna().sum().to_string())
        print(f"\nFilas duplicadas exactas: {df.duplicated().sum()}")
        print(f"Canciones distintas (title + artist): {len(df[['title', 'artist']].drop_duplicates())}")
        no_num = df[~df["streak"].fillna("").str.contains(";")]["streak"].fillna("<vacío>")
        print("\nValores de 'streak' que no siguen el patrón 'N weeks; No. M':")
        print(no_num.value_counts().to_string())
    return df


def paso_a(df, ver):
    """Traducir encabezados al español."""
    nuevos = {"title": "TÍTULO", "description": "DESCRIPCIÓN", "appears on": "ÁLBUM",
              "artist": "ARTISTA", "writers": "COMPOSITORES", "producer": "PRODUCTOR",
              "released": "LANZAMIENTO", "streak": "RACHA"}
    antes = list(df.columns)
    df = df.rename(columns=nuevos)
    if ver:
        titulo("a) Traducción de encabezados")
        for viejo, nuevo in zip(antes, df.columns):
            print(f"  {viejo:<12} -> {nuevo}")
        print()
        print(df.drop(columns="DESCRIPCIÓN").head(3).to_string())
    return df


def paso_b(df, ver):
    """Eliminar la columna DESCRIPCIÓN."""
    antes = list(df.columns)
    df = df.drop(columns="DESCRIPCIÓN")
    if ver:
        titulo("b) Eliminación de la columna DESCRIPCIÓN")
        print("Antes  :", antes)
        print("Después:", list(df.columns))
        print()
        print(df.head(5).to_string())
    return df


def paso_c(df, ver):
    """Dividir RACHA en RACHA (semanas) y POSICIÓN usando ';' como separador."""
    partes = df["RACHA"].str.split(";", n=1, expand=True)
    racha_original = df["RACHA"].copy()
    df["RACHA"] = partes[0].str.strip()
    df["POSICIÓN"] = partes[1].str.strip()
    # Solo el número: "16 weeks" -> 16, "No. 2" -> 2
    df["RACHA"] = df["RACHA"].where(~df["RACHA"].str.match(r"^\d+ weeks?$", na=False),
                                    df["RACHA"].str.extract(r"^(\d+)", expand=False))
    df["POSICIÓN"] = df["POSICIÓN"].str.extract(r"(\d+)", expand=False)
    if ver:
        titulo("c) División de RACHA en RACHA y POSICIÓN (separador ';')")
        print("Código: df['RACHA'].str.split(';', n=1, expand=True)\n")
        muestra = pd.DataFrame({"RACHA original": racha_original, "RACHA": df["RACHA"],
                                "POSICIÓN": df["POSICIÓN"]})
        print(muestra.head(8).to_string())
        print("\nFilas que no tenían ';' (se resuelven en el paso d):")
        print(muestra[df["POSICIÓN"].isna()].drop_duplicates().head(8).to_string())
    return df


def paso_d(df, ver):
    """Administrar nulos: RACHA y POSICIÓN quedan numéricas; el motivo va en ESTADO_LISTA."""
    texto = df["RACHA"].fillna("").str.lower()
    estado = pd.Series("En la lista", index=df.index)
    estado[texto.eq("did not chart")] = "No entró a la lista"
    estado[texto.eq("non-single")] = "No fue sencillo"
    estado[texto.eq("predates chart")] = "Anterior a la lista"
    estado[df["RACHA"].isna()] = "Sin dato"
    antes = df[["RACHA", "POSICIÓN"]].apply(pd.to_numeric, errors="coerce").isna().sum()
    df["ESTADO_LISTA"] = estado
    df["RACHA"] = pd.to_numeric(df["RACHA"], errors="coerce").fillna(0).astype(int)
    df["POSICIÓN"] = pd.to_numeric(df["POSICIÓN"], errors="coerce").fillna(0).astype(int)
    if ver:
        titulo("d) Administración de valores nulos")
        print("Valores no numéricos o vacíos antes del tratamiento:")
        print(antes.to_string())
        print("\nMotivo registrado en la nueva columna ESTADO_LISTA:")
        print(df["ESTADO_LISTA"].value_counts().to_string())
        print("\nRegla: RACHA = 0 y POSICIÓN = 0 cuando la canción no tiene dato de lista.")
        print("\nNulos después del tratamiento:")
        print(df.isna().sum().to_string())
    return df


def paso_e(df, ver):
    """Eliminar duplicados (misma canción del mismo artista, sin importar mayúsculas)."""
    clave = df["TÍTULO"].str.strip().str.lower() + "|" + df["ARTISTA"].str.strip().str.lower()
    dup = clave.duplicated()
    antes = len(df)
    ejemplo = df[clave == clave[dup].iloc[0]] if dup.any() else df.head(0)
    df = df[~dup].reset_index(drop=True)
    if ver:
        titulo("e) Administración de valores duplicados")
        print(f"Registros antes: {antes}")
        print(f"Duplicados encontrados (TÍTULO + ARTISTA): {dup.sum()}")
        print(f"Registros después: {len(df)}\n")
        print("Ejemplo de una canción repetida en el archivo original:")
        print(ejemplo[["TÍTULO", "ARTISTA", "LANZAMIENTO", "RACHA", "POSICIÓN"]].to_string())
        print(f"\nDuplicados restantes: {df.duplicated(['TÍTULO', 'ARTISTA']).sum()}")
    return df


def _fecha(texto):
    """"Dec. '60, Tamla" -> (1960, 12, "Tamla"); "1948, Chess" -> (1948, 0, "Chess")."""
    fecha, _, sello = texto.partition(",")
    fecha = fecha.replace("’", "'").replace("' ", " '").strip()
    m = re.fullmatch(r"(\d{4})", fecha)
    if m:
        return int(m[1]), 0, sello.strip()
    m = re.fullmatch(r"([A-Za-z]+)\.?\s*'(\d{2})", fecha)
    anio = int(m[2])
    anio += 1900 if anio >= 30 else 2000
    return anio, MESES[m[1].lower()], sello.strip()


def validacion(df, ver):
    """Homogeneizar texto, fechas y separar el sello discográfico del álbum."""
    original = df[["ÁLBUM", "LANZAMIENTO"]].copy()
    for col in df.select_dtypes(["object", "str"]).columns:
        df[col] = df[col].str.replace("’", "'").str.replace(r"\s+", " ", regex=True).str.strip()
    album = df["ÁLBUM"].str.extract(r"^(.*?)\s*\(([^()]*)\)$")
    df["ÁLBUM"], df["DISQUERA"] = album[0], album[1]
    partes = df["LANZAMIENTO"].map(_fecha)
    df["AÑO"] = partes.str[0]
    df["MES"] = partes.str[1]
    df["SELLO"] = partes.str[2]
    df["LANZAMIENTO"] = [f"{a}-{m:02d}" if m else str(a) for a, m in zip(df["AÑO"], df["MES"])]
    df = df[["TÍTULO", "ARTISTA", "ÁLBUM", "DISQUERA", "COMPOSITORES", "PRODUCTOR",
             "LANZAMIENTO", "AÑO", "MES", "SELLO", "RACHA", "POSICIÓN", "ESTADO_LISTA"]].copy()
    if ver:
        titulo("Validación y homogeneización de formatos")
        raros = original["LANZAMIENTO"].str.contains(r"’|' \d|^\d{4}|^(?:Jan|Aug|August) ")
        print("Fechas con formato inconsistente y cómo quedaron:")
        print(pd.DataFrame({"LANZAMIENTO original": original["LANZAMIENTO"][raros],
                            "LANZAMIENTO": df["LANZAMIENTO"][raros], "AÑO": df["AÑO"][raros],
                            "SELLO": df["SELLO"][raros]}).to_string())
        print("\nSeparación de ÁLBUM y DISQUERA:")
        print(pd.DataFrame({"original": original["ÁLBUM"], "ÁLBUM": df["ÁLBUM"],
                            "DISQUERA": df["DISQUERA"]}).head(4).to_string())
        print(f"\nRango de años: {df['AÑO'].min()} a {df['AÑO'].max()}")
        print(f"Posiciones fuera de rango (1-100 o 0): {((df['POSICIÓN'] < 0) | (df['POSICIÓN'] > 100)).sum()}")
        print(f"Rachas negativas: {(df['RACHA'] < 0).sum()}")
    return df


def correccion(df, ver):
    """Rectificar registros dañados y títulos que perdieron el apóstrofo."""
    # Registros cuyo artista tenía comas y desplazó las columnas (se confirmó con DESCRIPCIÓN)
    antes_reg = df[df["TÍTULO"].isin([t for t, _ in REGISTROS])][["TÍTULO", "ARTISTA"]].copy()
    for (t, a), (t_ok, a_ok) in REGISTROS.items():
        fila = (df["TÍTULO"] == t) & (df["ARTISTA"] == a)
        df.loc[fila, ["TÍTULO", "ARTISTA"]] = [t_ok, a_ok]
    # Títulos que perdieron el apóstrofo: "Cant" -> "Can't"
    titulos_antes = df["TÍTULO"].copy()
    df["TÍTULO"] = df["TÍTULO"].str.replace(r"\b\w+\b", lambda m: CONTRACCIONES.get(m[0], m[0]), regex=True)
    df["ÁLBUM"] = df["ÁLBUM"].replace(ALBUMES)
    artistas_mal = df["ARTISTA"].isin(ARTISTAS).sum()
    df["ARTISTA"] = df["ARTISTA"].replace(ARTISTAS)
    personas_mal = {}
    for col in ["COMPOSITORES", "PRODUCTOR"]:
        for mal, bien in PERSONAS.items():
            n = df[col].str.contains(mal, regex=False).sum()
            if n:
                personas_mal[f"{col}: {mal} -> {bien}"] = n
                df[col] = df[col].str.replace(mal, bien, regex=False)
    if ver:
        titulo("Corrección de registros")
        print("Registros con columnas desplazadas por comas en el nombre del artista:")
        print(pd.DataFrame({"TÍTULO original": antes_reg["TÍTULO"], "ARTISTA original": antes_reg["ARTISTA"],
                            "TÍTULO": df["TÍTULO"][antes_reg.index],
                            "ARTISTA": df["ARTISTA"][antes_reg.index]}).to_string())
        cambio = titulos_antes != df["TÍTULO"]
        print(f"\nTítulos con apóstrofo restaurado: {cambio.sum()}")
        print(pd.DataFrame({"antes": titulos_antes[cambio], "después": df["TÍTULO"][cambio]}).to_string())
        print(f"\nÁlbum corregido: {ALBUMES}")
        print(f"Artista unificado: {ARTISTAS} ({artistas_mal} registro)")
        print("Nombres mal escritos en créditos:")
        for k, n in personas_mal.items():
            print(f"   {k}  ({n})")
        print(f"\nArtistas distintos después de unificar: {df['ARTISTA'].nunique()}")
    return df


def final(df, ver):
    df.to_csv(DESTINO, index=False, encoding="utf-8")
    if ver:
        titulo("Catálogo inicial limpio")
        print(df.info(buf=None) or "")
        print(df.head(6).to_string())
        print(f"\nGuardado en {DESTINO.name}: {len(df)} canciones, {df.shape[1]} columnas, "
              f"{df.isna().sum().sum()} nulos.")
    return df


PASOS = {"revision": revision, "a": paso_a, "b": paso_b, "c": paso_c, "d": paso_d,
         "e": paso_e, "validacion": validacion, "correccion": correccion, "final": final}


def limpiar(mostrar=None):
    df = pd.read_csv(ORIGEN, dtype=str)
    for nombre, paso in PASOS.items():
        df = paso(df, mostrar in (nombre, "todo"))
    return df


if __name__ == "__main__":
    df = limpiar(sys.argv[1] if len(sys.argv) > 1 else "todo")
    assert len(df) == 150 and df.isna().sum().sum() == 0
    assert not df.duplicated(["TÍTULO", "ARTISTA"]).any()
