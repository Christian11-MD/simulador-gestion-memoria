
from simulacion_fija import (
    Proceso as ProcesoFijo,
    Particion as ParticionFija,
    seleccionar_particion,
    calcular_indicadores as indicadores_fijos,
)

from simulacion_dinamica import (
    Proceso as ProcesoDinamico,
    Particion as ParticionDinamica,
    seleccionar_bloque,
    calcular_indicadores as indicadores_dinamicos,
)


# =====================================================
# UTILIDADES
# =====================================================

pruebas_superadas = 0
pruebas_totales = 0


def verificar(nombre, condicion, esperado=None, obtenido=None):
    global pruebas_superadas, pruebas_totales

    pruebas_totales += 1

    if condicion:
        pruebas_superadas += 1
        print(f"[CORRECTO] {nombre}")
    else:
        print(f"[ERROR] {nombre}")
        print(f"  Esperado: {esperado}")
        print(f"  Obtenido: {obtenido}")


# =====================================================
# 1. ESCENARIO DE PARTICIONES FIJAS
# =====================================================

def probar_algoritmos_fijos():

    print("\n======================================")
    print(" PRUEBAS: PARTICIONES FIJAS")
    print("======================================")

    proceso = ProcesoFijo("P1", 3, 1.0)

    # Orden deliberado para diferenciar los algoritmos.
    particiones = [
        ParticionFija("Partición A", 10),
        ParticionFija("Partición B", 4),
        ParticionFija("Partición C", 16),
    ]

    resultados = {}

    for algoritmo in ["First Fit", "Best Fit", "Worst Fit"]:

        seleccion = seleccionar_particion(
            proceso,
            particiones,
            algoritmo
        )

        resultados[algoritmo] = seleccion.nombre

        print(
            f"{algoritmo}: {seleccion.nombre} "
            f"({seleccion.tamano} KB)"
        )

    verificar(
        "First Fit selecciona la primera partición",
        resultados["First Fit"] == "Partición A"
    )

    verificar(
        "Best Fit selecciona la partición más pequeña",
        resultados["Best Fit"] == "Partición B"
    )

    verificar(
        "Worst Fit selecciona la partición más grande",
        resultados["Worst Fit"] == "Partición C"
    )

    verificar(
        "Los tres algoritmos producen asignaciones diferentes",
        len(set(resultados.values())) == 3
    )


# =====================================================
# 2. FRAGMENTACIÓN INTERNA
# =====================================================

def probar_fragmentacion_interna():

    print("\n======================================")
    print(" PRUEBA: FRAGMENTACIÓN INTERNA")
    print("======================================")

    particiones = [
        ParticionFija(
            "Partición 1",
            4,
            ProcesoFijo("P1", 3, 1.0)
        ),
        ParticionFija(
            "Partición 2",
            10,
            ProcesoFijo("P2", 7, 1.0)
        ),
        ParticionFija(
            "Partición 3",
            16,
            ProcesoFijo("P3", 12, 1.0)
        ),
    ]

    indicadores = indicadores_fijos(particiones)

    esperado = 8
    obtenido = indicadores["fragmentacion_interna"]

    print(f"Fragmentación interna esperada: {esperado} KB")
    print(f"Fragmentación interna obtenida: {obtenido} KB")

    verificar(
        "Cálculo de fragmentación interna en memoria fija",
        obtenido == esperado,
        esperado,
        obtenido
    )


# =====================================================
# 3. ESCENARIO DE PARTICIONES DINÁMICAS
# =====================================================


def probar_algoritmos_dinamicos():

    print("\n======================================")
    print(" PRUEBAS: PARTICIONES DINÁMICAS")
    print("======================================")

    proceso = ProcesoDinamico("P1", 5, 1.0)

    bloques = [
        ParticionDinamica("Bloque A", 8),
        ParticionDinamica("Bloque B", 12),
        ParticionDinamica("Bloque C", 6),
    ]

    resultados = {}

    for algoritmo in ["First Fit", "Best Fit", "Worst Fit"]:

        seleccion = seleccionar_bloque(
            proceso,
            bloques,
            algoritmo
        )

        # La función devuelve (índice, bloque).
        bloque = seleccion[1]

        resultados[algoritmo] = bloque.nombre

        print(
            f"{algoritmo}: {bloque.nombre} "
            f"({bloque.tamano} KB)"
        )

    verificar(
        "First Fit selecciona el primer bloque disponible",
        resultados["First Fit"] == "Bloque A"
    )

    verificar(
        "Best Fit selecciona el bloque más pequeño suficiente",
        resultados["Best Fit"] == "Bloque C"
    )

    verificar(
        "Worst Fit selecciona el bloque más grande",
        resultados["Worst Fit"] == "Bloque B"
    )

    verificar(
        "Los tres algoritmos producen asignaciones diferentes",
        len(set(resultados.values())) == 3
    )
 

# =====================================================
# 4. FRAGMENTACIÓN EXTERNA
# =====================================================

def probar_fragmentacion_externa():

    print("\n======================================")
    print(" PRUEBA: FRAGMENTACIÓN EXTERNA")
    print("======================================")

    particiones = [
        ParticionDinamica(
            "Bloque 1",
            5,
            ProcesoDinamico("P1", 5, 1.0),
            5
        ),
        ParticionDinamica(
            "Bloque 2",
            4
        ),
        ParticionDinamica(
            "Bloque 3",
            6,
            ProcesoDinamico("P2", 6, 1.0),
            6
        ),
        ParticionDinamica(
            "Bloque 4",
            5
        ),
        ParticionDinamica(
            "Bloque 5",
            10,
            ProcesoDinamico("P3", 10, 1.0),
            10
        ),
    ]

    indicadores = indicadores_dinamicos(particiones)

    libre_esperada = 9
    fragmentacion_esperada = 4
    mayor_bloque_esperado = 5

    print(f"Memoria libre esperada: {libre_esperada} KB")
    print(f"Memoria libre obtenida: {indicadores['libre']} KB")

    print(
        f"Fragmentación externa esperada: "
        f"{fragmentacion_esperada} KB"
    )
    print(
        f"Fragmentación externa obtenida: "
        f"{indicadores['fragmentacion_externa']} KB"
    )

    print(
        f"Mayor bloque libre esperado: "
        f"{mayor_bloque_esperado} KB"
    )
    print(
        f"Mayor bloque libre obtenido: "
        f"{indicadores['mayor_hueco']} KB"
    )

    verificar(
        "Cálculo de memoria libre dinámica",
        indicadores["libre"] == libre_esperada
    )

    verificar(
        "Cálculo de fragmentación externa",
        indicadores["fragmentacion_externa"] == fragmentacion_esperada
    )

    verificar(
        "Cálculo del mayor bloque libre",
        indicadores["mayor_hueco"] == mayor_bloque_esperado
    )

    verificar(
        "La fragmentación interna dinámica es cero",
        indicadores["fragmentacion_interna"] == 0
    )


# =====================================================
# EJECUCIÓN DE TODAS LAS PRUEBAS
# =====================================================

if __name__ == "__main__":

    probar_algoritmos_fijos()
    probar_fragmentacion_interna()

    probar_algoritmos_dinamicos()
    probar_fragmentacion_externa()

    print("\n======================================")
    print(" RESUMEN DE LAS PRUEBAS")
    print("======================================")

    print(f"Pruebas realizadas: {pruebas_totales}")
    print(f"Pruebas superadas: {pruebas_superadas}")
    print(f"Pruebas fallidas: {pruebas_totales - pruebas_superadas}")

    if pruebas_superadas == pruebas_totales:
        print("\nTODAS LAS PRUEBAS FUERON SUPERADAS.")
    else:
        print("\nHAY PRUEBAS QUE NECESITAN REVISIÓN.")
