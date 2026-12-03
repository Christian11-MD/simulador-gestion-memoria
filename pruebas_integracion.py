
from simulacion_fija import (
    ejecutar_simulacion as ejecutar_fija,
    ALGORITMOS_ASIGNACION,
    MEMORIA_PROCESOS as MEMORIA_FIJA,
)

from simulacion_dinamica import (
    ejecutar_simulacion as ejecutar_dinamica,
    MEMORIA_PROCESOS as MEMORIA_DINAMICA,
)


# =====================================================
# CONTROL DE PRUEBAS
# =====================================================

pruebas_totales = 0
pruebas_superadas = 0


def verificar(nombre, condicion):
    global pruebas_totales, pruebas_superadas

    pruebas_totales += 1

    if condicion:
        pruebas_superadas += 1
        print(f"[CORRECTO] {nombre}")
    else:
        print(f"[ERROR] {nombre}")


# =====================================================
# PRUEBA DE UNA SIMULACIÓN COMPLETA
# =====================================================

def probar_simulacion(nombre, ejecutar, algoritmo, memoria_total):

    print("\n--------------------------------------")
    print(f"{nombre} | {algoritmo}")
    print("--------------------------------------")

    simulacion, retorno_medio = ejecutar(
        algoritmo=algoritmo
    )

    procesos = simulacion.procesos

    # 1. Comprobar que todos los procesos finalizaron.
    todos_finalizados = (
        len(procesos) == 6
        and all(
            p.estado == "Finalizado"
            for p in procesos
        )
    )

    verificar(
        "Los seis procesos finalizaron",
        todos_finalizados
    )

    # 2. Comprobar tiempos de ejecución.
    tiempos_validos = all(
        p.inicio is not None
        and p.finalizacion is not None
        and p.finalizacion >= p.inicio
        for p in procesos
    )

    verificar(
        "Todos los procesos tienen tiempos válidos",
        tiempos_validos
    )

    # 3. Comprobar conservación de memoria.
    memoria_correcta = bool(simulacion.historial)

    for estado in simulacion.historial:

        indicadores = estado["indicadores"]

        total = (
            indicadores["ocupada"]
            + indicadores["libre"]
        )

        if abs(total - memoria_total) > 0.01:
            memoria_correcta = False
            break

    verificar(
        "La memoria ocupada y libre suma 30 KB",
        memoria_correcta
    )

    # 4. Comprobar historial y eventos.
    registro_correcto = (
        len(simulacion.eventos) >= 6
        and len(simulacion.historial) > 0
    )

    verificar(
        "Se registraron eventos e historial",
        registro_correcto
    )

    # 5. Comprobar retorno medio.
    retorno_valido = (
        retorno_medio >= 0
        and simulacion.tiempo >= 0
    )

    verificar(
        "El tiempo de retorno medio es válido",
        retorno_valido
    )

    # Mostrar resumen.
    print(f"\nTiempo total: {simulacion.tiempo:.2f} segundos")

    print(
        f"Retorno medio: {retorno_medio:.3f} segundos"
    )

    print("\nDETALLE DE PROCESOS:")

    for p in procesos:

        print(
            f"{p.nombre} | "
            f"Estado: {p.estado} | "
            f"Partición: {p.particion} | "
            f"Inicio: {p.inicio:.2f} | "
            f"Finalización: {p.finalizacion:.2f} | "
            f"Retorno: {p.retorno:.2f}"
        )


# =====================================================
# EJECUCIÓN DE LAS SEIS SIMULACIONES
# =====================================================

if __name__ == "__main__":

    print("======================================")
    print(" PRUEBAS DE INTEGRACIÓN")
    print("======================================")

    for algoritmo in ALGORITMOS_ASIGNACION:

        probar_simulacion(
            "PARTICIONES FIJAS",
            ejecutar_fija,
            algoritmo,
            MEMORIA_FIJA
        )

        probar_simulacion(
            "PARTICIONES DINÁMICAS",
            ejecutar_dinamica,
            algoritmo,
            MEMORIA_DINAMICA
        )

    # Resumen final.
    print("\n======================================")
    print(" RESUMEN DE INTEGRACIÓN")
    print("======================================")

    print(f"Pruebas realizadas: {pruebas_totales}")
    print(f"Pruebas superadas: {pruebas_superadas}")
    print(
        f"Pruebas fallidas: "
        f"{pruebas_totales - pruebas_superadas}"
    )

    if pruebas_totales == pruebas_superadas:
        print("\nTODAS LAS PRUEBAS DE INTEGRACIÓN FUERON SUPERADAS.")
    else:
        print("\nHAY ERRORES QUE DEBEN REVISARSE.")
 