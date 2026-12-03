
from dataclasses import dataclass, field
from typing import Optional


# =====================================================
# CONFIGURACIÓN
# =====================================================

MEMORIA_TOTAL = 40
MEMORIA_SO = 10
MEMORIA_PROCESOS = MEMORIA_TOTAL - MEMORIA_SO

TOLERANCIA = 1e-9

ALGORITMOS_ASIGNACION = [
    "First Fit",
    "Best Fit",
    "Worst Fit",
]


# =====================================================
# MODELOS
# =====================================================

@dataclass
class Proceso:
    nombre: str
    memoria: int
    estancia: float
    llegada: float = 0.0

    estado: str = "Esperando"
    particion: Optional[str] = None
    inicio: Optional[float] = None
    finalizacion: Optional[float] = None

    @property
    def retorno(self):
        if self.finalizacion is None:
            return None

        return self.finalizacion - self.llegada


@dataclass
class Particion:
    nombre: str
    tamano: int
    proceso: Optional[Proceso] = None


@dataclass
class Simulacion:
    tiempo: float
    particiones: list
    procesos: list
    eventos: list = field(default_factory=list)
    historial: list = field(default_factory=list)


# =====================================================
# DATOS DEL EJERCICIO
# =====================================================

def crear_procesos():
    return [
        Proceso("P1", 4, 0.3),
        Proceso("P2", 2, 0.1),
        Proceso("P3", 7, 0.5),
        Proceso("P4", 15, 0.4),
        Proceso("P5", 8, 0.8),
        Proceso("P6", 12, 0.2),
    ]


def crear_particiones():
    return [
        Particion("Partición 1", 4),
        Particion("Partición 2", 10),
        Particion("Partición 3", 16),
    ]


# =====================================================
# VALIDACIÓN DEL ALGORITMO
# =====================================================

def normalizar_algoritmo(algoritmo):

    equivalencias = {
        "first fit": "First Fit",
        "primer ajuste": "First Fit",
        "best fit": "Best Fit",
        "mejor ajuste": "Best Fit",
        "worst fit": "Worst Fit",
        "peor ajuste": "Worst Fit",
    }

    clave = algoritmo.strip().lower()

    if clave not in equivalencias:
        raise ValueError(
            f"Algoritmo no válido: {algoritmo}. "
            f"Opciones: {', '.join(ALGORITMOS_ASIGNACION)}"
        )

    return equivalencias[clave]


# =====================================================
# ALGORITMOS DE ASIGNACIÓN
# =====================================================

def seleccionar_particion(proceso, particiones, algoritmo="Worst Fit"):

    algoritmo = normalizar_algoritmo(algoritmo)

    # Buscar particiones libres donde quepa el proceso.
    candidatas = [
        p for p in particiones
        if p.proceso is None
        and p.tamano >= proceso.memoria
    ]

    if not candidatas:
        return None

    # FIRST FIT: primera partición disponible.
    if algoritmo == "First Fit":

        return candidatas[0]

    # BEST FIT: partición más pequeña que pueda contenerlo.
    elif algoritmo == "Best Fit":

        return min(
            candidatas,
            key=lambda p: p.tamano
        )

    # WORST FIT: partición más grande disponible.
    elif algoritmo == "Worst Fit":

        return max(
            candidatas,
            key=lambda p: p.tamano
        )


# =====================================================
# INDICADORES DE MEMORIA
# =====================================================

def calcular_indicadores(particiones):

    ocupadas = [
        p for p in particiones
        if p.proceso is not None
    ]

    libres = [
        p for p in particiones
        if p.proceso is None
    ]

    memoria_ocupada = sum(
        p.tamano for p in ocupadas
    )

    memoria_libre = sum(
        p.tamano for p in libres
    )

    memoria_utilizada = sum(
        p.proceso.memoria for p in ocupadas
    )

    fragmentacion_interna = (
        memoria_ocupada - memoria_utilizada
    )

    porcentaje_ocupado = (
        memoria_ocupada / MEMORIA_PROCESOS
    ) * 100

    porcentaje_libre = (
        memoria_libre / MEMORIA_PROCESOS
    ) * 100

    return {
        "ocupada": memoria_ocupada,
        "libre": memoria_libre,
        "utilizada": memoria_utilizada,
        "fragmentacion_interna": fragmentacion_interna,
        "fragmentacion_externa": 0,
        "porcentaje_ocupado": porcentaje_ocupado,
        "porcentaje_libre": porcentaje_libre,
    }


# =====================================================
# REGISTRO DEL HISTORIAL
# =====================================================

def registrar_estado(tiempo, particiones, procesos, historial):

    estado_particiones = []

    for p in particiones:

        estado_particiones.append({
            "nombre": p.nombre,
            "tamano": p.tamano,
            "proceso": p.proceso.nombre if p.proceso else None,
            "memoria_proceso": (
                p.proceso.memoria if p.proceso else 0
            ),
        })

    indicadores = calcular_indicadores(particiones)

    historial.append({
        "tiempo": round(tiempo, 4),

        "particiones": estado_particiones,

        "indicadores": indicadores.copy(),

        "procesos": [
            {
                "nombre": p.nombre,
                "estado": p.estado,
                "particion": p.particion,
                "inicio": p.inicio,
                "finalizacion": p.finalizacion,
                "retorno": p.retorno,
            }
            for p in procesos
        ],
    })


# =====================================================
# SIMULADOR PRINCIPAL
# =====================================================

def ejecutar_simulacion(procesos=None, algoritmo="Worst Fit"):

    # Validar algoritmo seleccionado.
    algoritmo = normalizar_algoritmo(algoritmo)

    if procesos is None:
        procesos = crear_procesos()

    particiones = crear_particiones()

    procesos = sorted(
        procesos,
        key=lambda p: p.llegada
    )

    # Validar memoria disponible.
    if sum(p.tamano for p in particiones) != MEMORIA_PROCESOS:

        raise ValueError(
            "La suma de las particiones debe ser igual "
            "a la memoria disponible."
        )

    # Validar procesos.
    for proceso in procesos:

        if proceso.memoria <= 0 or proceso.estancia <= 0:
            raise ValueError(
                "La memoria y la estancia deben ser positivas."
            )

        if proceso.llegada < 0:
            raise ValueError(
                "El tiempo de llegada no puede ser negativo."
            )

        if proceso.memoria > max(p.tamano for p in particiones):
            raise ValueError(
                f"{proceso.nombre} no cabe en ninguna partición fija."
            )

    tiempo = 0.0

    cola = []
    eventos = []
    historial = []

    pendientes = list(procesos)
    finalizados = 0

    # Estado inicial.
    registrar_estado(
        tiempo,
        particiones,
        procesos,
        historial
    )

    while finalizados < len(procesos):

        # -------------------------------------------------
        # 1. LIBERAR PARTICIONES
        # -------------------------------------------------

        for particion in particiones:

            proceso = particion.proceso

            if (
                proceso is not None
                and proceso.finalizacion <= tiempo + TOLERANCIA
            ):

                proceso.estado = "Finalizado"

                eventos.append({
                    "tiempo": round(tiempo, 4),
                    "evento": f"{proceso.nombre} finalizó",
                    "detalle": f"Se liberó {particion.nombre}",
                })

                particion.proceso = None

                finalizados += 1

        # -------------------------------------------------
        # 2. INCORPORAR PROCESOS LLEGADOS
        # -------------------------------------------------

        llegados = [
            p for p in pendientes
            if p.llegada <= tiempo + TOLERANCIA
        ]

        for proceso in llegados:

            pendientes.remove(proceso)

            cola.append(proceso)

            eventos.append({
                "tiempo": round(tiempo, 4),
                "evento": f"Llegada de {proceso.nombre}",
                "detalle": (
                    f"Solicita {proceso.memoria} KB"
                ),
            })

        # -------------------------------------------------
        # 3. ASIGNAR MEMORIA CON FCFS
        # -------------------------------------------------

        while cola:

            proceso = cola[0]

            particion = seleccionar_particion(
                proceso,
                particiones,
                algoritmo
            )

            # FCFS: no adelantar procesos posteriores.
            if particion is None:
                break

            cola.pop(0)

            proceso.estado = "Ejecutando"
            proceso.particion = particion.nombre
            proceso.inicio = tiempo

            proceso.finalizacion = (
                tiempo + proceso.estancia
            )

            particion.proceso = proceso

            fragmentacion = (
                particion.tamano - proceso.memoria
            )

            eventos.append({
                "tiempo": round(tiempo, 4),
                "evento": f"{proceso.nombre} ingresó a memoria",
                "detalle": (
                    f"{particion.nombre} "
                    f"({particion.tamano} KB). "
                    f"Algoritmo: {algoritmo}. "
                    f"Fragmentación interna: "
                    f"{fragmentacion} KB"
                ),
            })

        # Registrar estado después de las asignaciones.
        registrar_estado(
            tiempo,
            particiones,
            procesos,
            historial
        )

        if finalizados == len(procesos):
            break

        # -------------------------------------------------
        # 4. AVANZAR AL SIGUIENTE EVENTO
        # -------------------------------------------------

        proximos_tiempos = [
            p.llegada for p in pendientes
        ]

        proximos_tiempos += [
            particion.proceso.finalizacion
            for particion in particiones
            if particion.proceso is not None
        ]

        if not proximos_tiempos:

            raise RuntimeError(
                "La simulación no puede avanzar: "
                "revisa la cola de procesos."
            )

        nuevo_tiempo = min(proximos_tiempos)

        if nuevo_tiempo <= tiempo + TOLERANCIA:

            raise RuntimeError(
                "Se detectó un evento sin avance de tiempo."
            )

        tiempo = nuevo_tiempo

    # -------------------------------------------------
    # 5. CALCULAR TIEMPO DE RETORNO MEDIO
    # -------------------------------------------------

    retornos = [
        p.retorno for p in procesos
        if p.retorno is not None
    ]

    retorno_medio = (
        sum(retornos) / len(retornos)
        if retornos else 0
    )

    return Simulacion(
        tiempo=tiempo,
        particiones=particiones,
        procesos=procesos,
        eventos=eventos,
        historial=historial,
    ), retorno_medio


# =====================================================
# EJECUCIÓN DIRECTA Y COMPARACIÓN
# =====================================================

if __name__ == "__main__":

    for algoritmo in ALGORITMOS_ASIGNACION:

        resultado, retorno_medio = ejecutar_simulacion(
            algoritmo=algoritmo
        )

        print("\n======================================")
        print(f"       {algoritmo.upper()}")
        print("======================================")

        print(
            f"Tiempo total: {resultado.tiempo:.2f} segundos"
        )

        print(
            f"Tiempo de retorno medio: {retorno_medio:.3f} segundos"
        )

        print("\nPROCESOS:")

        for p in resultado.procesos:

            print(
                f"{p.nombre} | "
                f"Estado: {p.estado} | "
                f"Partición: {p.particion} | "
                f"Inicio: {p.inicio:.2f} | "
                f"Fin: {p.finalizacion:.2f} | "
                f"Retorno: {p.retorno:.2f}"
            )

        print("\nEVENTOS:")

        for evento in resultado.eventos:

            print(
                f"[{evento['tiempo']:.2f}s] "
                f"{evento['evento']} - "
                f"{evento['detalle']}"
            )
