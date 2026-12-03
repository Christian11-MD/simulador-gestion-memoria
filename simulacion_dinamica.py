
from dataclasses import dataclass, field
from typing import Optional


# =====================================================
# CONFIGURACIÓN DE MEMORIA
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
# ESTRUCTURAS DE DATOS
# =====================================================

@dataclass
class Proceso:
    nombre: str
    memoria: float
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
    tamano: float
    proceso: Optional[str] = None
    memoria_proceso: float = 0.0


@dataclass
class Simulacion:
    tiempo: float
    particiones: list
    procesos: list
    eventos: list = field(default_factory=list)
    historial: list = field(default_factory=list)


# =====================================================
# CREACIÓN DE PROCESOS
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


# =====================================================
# CREACIÓN DE MEMORIA DINÁMICA
# =====================================================

def crear_particiones():

    # Inicialmente toda la memoria de procesos
    # constituye un único bloque libre.

    return [
        Particion(
            nombre="Bloque 1",
            tamano=MEMORIA_PROCESOS
        )
    ]


# =====================================================
# NORMALIZACIÓN DE ALGORITMOS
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
            f"Algoritmo no reconocido: {algoritmo}"
        )

    return equivalencias[clave]


# =====================================================
# SELECCIÓN DE BLOQUE LIBRE
# =====================================================

def seleccionar_bloque(proceso, particiones, algoritmo="Worst Fit"):

    algoritmo = normalizar_algoritmo(algoritmo)

    candidatos = [
        (indice, bloque)
        for indice, bloque in enumerate(particiones)
        if bloque.proceso is None
        and bloque.tamano + TOLERANCIA >= proceso.memoria
    ]

    if not candidatos:
        return None

    if algoritmo == "First Fit":

        return candidatos[0]

    elif algoritmo == "Best Fit":

        return min(
            candidatos,
            key=lambda elemento: elemento[1].tamano
        )

    elif algoritmo == "Worst Fit":

        return max(
            candidatos,
            key=lambda elemento: elemento[1].tamano
        )

    return None


# =====================================================
# DIVISIÓN DE BLOQUES
# =====================================================

def asignar_bloque(
    proceso,
    particiones,
    indice,
    siguiente_id
):

    bloque = particiones[indice]

    espacio_sobrante = bloque.tamano - proceso.memoria

    nombre_bloque = bloque.nombre

    # El bloque seleccionado se asigna al proceso.

    bloque.tamano = proceso.memoria
    bloque.proceso = proceso.nombre
    bloque.memoria_proceso = proceso.memoria

    # Si sobra espacio, se crea otro bloque libre.

    if espacio_sobrante > TOLERANCIA:

        nuevo_bloque = Particion(
            nombre=f"Bloque {siguiente_id}",
            tamano=espacio_sobrante
        )

        particiones.insert(
            indice + 1,
            nuevo_bloque
        )

        siguiente_id += 1

    proceso.particion = nombre_bloque
    proceso.estado = "En ejecución"

    return siguiente_id


# =====================================================
# LIBERACIÓN Y FUSIÓN DE BLOQUES
# =====================================================

def liberar_bloque(proceso, particiones):

    for indice, bloque in enumerate(particiones):

        if bloque.proceso == proceso.nombre:

            bloque.proceso = None
            bloque.memoria_proceso = 0

            break

    else:
        raise RuntimeError(
            f"No se encontró el bloque del proceso {proceso.nombre}"
        )

    # Fusionar bloques libres contiguos.

    indice = 0

    while indice < len(particiones) - 1:

        actual = particiones[indice]
        siguiente = particiones[indice + 1]

        if actual.proceso is None and siguiente.proceso is None:

            actual.tamano += siguiente.tamano

            particiones.pop(indice + 1)

        else:

            indice += 1


# =====================================================
# INDICADORES DE MEMORIA
# =====================================================

def calcular_indicadores(particiones):

    ocupada = sum(
        bloque.tamano
        for bloque in particiones
        if bloque.proceso is not None
    )

    libre = sum(
        bloque.tamano
        for bloque in particiones
        if bloque.proceso is None
    )

    utilizada = sum(
        bloque.memoria_proceso
        for bloque in particiones
        if bloque.proceso is not None
    )

    bloques_libres = [
        bloque.tamano
        for bloque in particiones
        if bloque.proceso is None
    ]

    mayor_hueco = max(bloques_libres, default=0)

    numero_huecos = len(bloques_libres)

    # Medida de espacio libre disperso:
    # memoria libre total menos el mayor bloque libre.

    fragmentacion_externa = libre - mayor_hueco

    porcentaje_ocupado = (
        ocupada / MEMORIA_PROCESOS * 100
    )

    porcentaje_libre = (
        libre / MEMORIA_PROCESOS * 100
    )

    return {
        "ocupada": round(ocupada, 2),
        "libre": round(libre, 2),
        "utilizada": round(utilizada, 2),

        "fragmentacion_interna": 0,
        "fragmentacion_externa": round(
            fragmentacion_externa, 2
        ),

        "mayor_hueco": round(mayor_hueco, 2),
        "numero_huecos": numero_huecos,

        "porcentaje_ocupado": round(
            porcentaje_ocupado, 2
        ),

        "porcentaje_libre": round(
            porcentaje_libre, 2
        ),
    }


# =====================================================
# REGISTRO DEL ESTADO DE MEMORIA
# =====================================================

def registrar_estado(
    tiempo,
    particiones,
    procesos,
    historial
):

    copia_particiones = [
        {
            "nombre": bloque.nombre,
            "tamano": bloque.tamano,
            "proceso": bloque.proceso,
            "memoria_proceso": bloque.memoria_proceso,
        }
        for bloque in particiones
    ]

    copia_procesos = [
        {
            "nombre": proceso.nombre,
            "estado": proceso.estado,
            "particion": proceso.particion,
            "memoria": proceso.memoria,
        }
        for proceso in procesos
    ]

    historial.append({
        "tiempo": round(tiempo, 4),

        "particiones": copia_particiones,

        "procesos": copia_procesos,

        "indicadores": calcular_indicadores(particiones),
    })


# =====================================================
# MOTOR PRINCIPAL DE SIMULACIÓN
# =====================================================

def ejecutar_simulacion(
    procesos=None,
    algoritmo="Worst Fit"
):

    algoritmo = normalizar_algoritmo(algoritmo)

    if procesos is None:
        procesos = crear_procesos()

    else:
        procesos = [
            Proceso(
                nombre=p.nombre,
                memoria=p.memoria,
                estancia=p.estancia,
                llegada=p.llegada
            )
            for p in procesos
        ]

    particiones = crear_particiones()

    eventos = []
    historial = []

    tiempo = 0.0
    siguiente_id = 2

    procesos = sorted(
        procesos,
        key=lambda p: p.llegada
    )

    # -------------------------------------------------
    # VALIDACIONES
    # -------------------------------------------------

    nombres = [p.nombre for p in procesos]

    if len(nombres) != len(set(nombres)):
        raise ValueError(
            "Existen procesos con nombres repetidos."
        )

    for proceso in procesos:

        if proceso.memoria <= 0:
            raise ValueError(
                f"{proceso.nombre}: la memoria debe ser positiva."
            )

        if proceso.estancia <= 0:
            raise ValueError(
                f"{proceso.nombre}: el tiempo de estancia debe ser positivo."
            )

        if proceso.llegada < 0:
            raise ValueError(
                f"{proceso.nombre}: el tiempo de llegada no puede ser negativo."
            )

        if proceso.memoria > MEMORIA_PROCESOS:
            raise ValueError(
                f"{proceso.nombre} necesita {proceso.memoria} KB, "
                f"pero solamente hay {MEMORIA_PROCESOS} KB disponibles."
            )

    # -------------------------------------------------
    # ESTADO INICIAL
    # -------------------------------------------------

    registrar_estado(
        tiempo,
        particiones,
        procesos,
        historial
    )

    cola_espera = []
    indice_llegada = 0

    # -------------------------------------------------
    # CICLO DE SIMULACIÓN
    # -------------------------------------------------

    while True:

        hubo_cambios = False

        # ---------------------------------------------
        # 1. FINALIZACIÓN DE PROCESOS
        # ---------------------------------------------

        for proceso in procesos:

            if (
                proceso.estado == "En ejecución"
                and proceso.finalizacion is not None
                and proceso.finalizacion <= tiempo + TOLERANCIA
            ):

                liberar_bloque(
                    proceso,
                    particiones
                )

                proceso.estado = "Finalizado"

                eventos.append({
                    "tiempo": round(tiempo, 4),
                    "evento": "Finalización",
                    "detalle": (
                        f"{proceso.nombre} finalizó y liberó "
                        f"su espacio de memoria."
                    ),
                })

                hubo_cambios = True

        # ---------------------------------------------
        # 2. LLEGADA DE PROCESOS
        # ---------------------------------------------

        while (
            indice_llegada < len(procesos)
            and procesos[indice_llegada].llegada
            <= tiempo + TOLERANCIA
        ):

            proceso = procesos[indice_llegada]

            cola_espera.append(proceso)

            eventos.append({
                "tiempo": round(tiempo, 4),
                "evento": "Llegada",
                "detalle": (
                    f"{proceso.nombre} llegó al sistema y solicita "
                    f"{proceso.memoria} KB."
                ),
            })

            indice_llegada += 1
            hubo_cambios = True

        # ---------------------------------------------
        # 3. ASIGNACIÓN DE MEMORIA
        # ---------------------------------------------

        while cola_espera:

            proceso = cola_espera[0]

            seleccion = seleccionar_bloque(
                proceso,
                particiones,
                algoritmo
            )

            # FCFS: si el primer proceso no cabe,
            # los siguientes deben esperar.

            if seleccion is None:
                break

            indice, bloque = seleccion

            nombre_bloque = bloque.nombre

            siguiente_id = asignar_bloque(
                proceso,
                particiones,
                indice,
                siguiente_id
            )

            proceso.inicio = tiempo
            proceso.finalizacion = tiempo + proceso.estancia

            cola_espera.pop(0)

            eventos.append({
                "tiempo": round(tiempo, 4),
                "evento": "Asignación",
                "detalle": (
                    f"{proceso.nombre} recibió {proceso.memoria} KB "
                    f"en {nombre_bloque} mediante {algoritmo}."
                ),
            })

            hubo_cambios = True

        # ---------------------------------------------
        # 4. REGISTRAR CAMBIOS
        # ---------------------------------------------

        if hubo_cambios:

            registrar_estado(
                tiempo,
                particiones,
                procesos,
                historial
            )

        # ---------------------------------------------
        # 5. COMPROBAR FINALIZACIÓN
        # ---------------------------------------------

        todos_finalizados = all(
            p.estado == "Finalizado"
            for p in procesos
        )

        if todos_finalizados:
            break

        # ---------------------------------------------
        # 6. CALCULAR SIGUIENTE EVENTO
        # ---------------------------------------------

        tiempos_futuros = []

        # Próximas llegadas.

        if indice_llegada < len(procesos):

            tiempos_futuros.append(
                procesos[indice_llegada].llegada
            )

        # Próximas finalizaciones.

        for proceso in procesos:

            if (
                proceso.estado == "En ejecución"
                and proceso.finalizacion is not None
                and proceso.finalizacion > tiempo + TOLERANCIA
            ):

                tiempos_futuros.append(
                    proceso.finalizacion
                )

        if not tiempos_futuros:

            if cola_espera:

                raise RuntimeError(
                    "La simulación quedó bloqueada: "
                    "no hay procesos activos que puedan liberar memoria."
                )

            break

        nuevo_tiempo = min(tiempos_futuros)

        if nuevo_tiempo <= tiempo + TOLERANCIA:

            raise RuntimeError(
                "No se pudo avanzar el tiempo de simulación."
            )

        tiempo = nuevo_tiempo

    # =================================================
    # RESULTADOS FINALES
    # =================================================

    retorno_medio = (
        sum(p.retorno for p in procesos)
        / len(procesos)
        if procesos else 0
    )

    simulacion = Simulacion(
        tiempo=tiempo,
        particiones=particiones,
        procesos=procesos,
        eventos=eventos,
        historial=historial
    )

    return simulacion, retorno_medio


# =====================================================
# PRUEBAS DEL MOTOR
# =====================================================

if __name__ == "__main__":

    print("\n==========================================")
    print(" SIMULACIÓN DE PARTICIONES DINÁMICAS")
    print("==========================================")

    for algoritmo in ALGORITMOS_ASIGNACION:

        resultado, retorno_medio = ejecutar_simulacion(
            algoritmo=algoritmo
        )

        print(f"\nALGORITMO: {algoritmo}")
        print("------------------------------------------")

        print(
            f"Tiempo total: {resultado.tiempo:.2f} segundos"
        )

        print(
            f"Retorno medio: {retorno_medio:.3f} segundos"
        )

        print("\nResultados por proceso:")

        for proceso in resultado.procesos:

            print(
                f"{proceso.nombre} | "
                f"Memoria: {proceso.memoria} KB | "
                f"Bloque: {proceso.particion} | "
                f"Inicio: {proceso.inicio:.2f} | "
                f"Finalización: {proceso.finalizacion:.2f} | "
                f"Retorno: {proceso.retorno:.2f}"
            )

        indicadores = calcular_indicadores(
            resultado.particiones
        )

        print("\nIndicadores finales:")

        for clave, valor in indicadores.items():
            print(f"{clave}: {valor}")

        print("\nEventos registrados:", len(resultado.eventos))
        print("Estados registrados:", len(resultado.historial))
