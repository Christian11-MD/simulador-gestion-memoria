
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from simulacion_fija import (
    ejecutar_simulacion as ejecutar_fija,
    crear_procesos as crear_procesos_fijos,
    crear_particiones as crear_particiones_fijas,
    MEMORIA_TOTAL,
    MEMORIA_SO,
    MEMORIA_PROCESOS,
    ALGORITMOS_ASIGNACION,
)

from simulacion_dinamica import (
    ejecutar_simulacion as ejecutar_dinamica,
    crear_procesos as crear_procesos_dinamicos,
    crear_particiones as crear_particiones_dinamicas,
)


# =====================================================
# CONFIGURACIÓN
# =====================================================

st.set_page_config(
    page_title="Gestión de Memoria",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLORES = {
    "P1": "#F97316",
    "P2": "#22C55E",
    "P3": "#38BDF8",
    "P4": "#86EFAC",
    "P5": "#EF4444",
    "P6": "#FACC15",
    "SO": "#9333EA",
    "LIBRE": "#CBD5E1",
}

TIPOS_GESTION = [
    "Particiones fijas",
    "Particiones dinámicas",
]


st.markdown("""
<style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #A78BFA;
        margin-bottom: 0;
    }

    .subtitle {
        color: #94A3B8;
        font-size: 1rem;
        margin-bottom: 20px;
    }

    .event-box {
        background: rgba(124, 58, 237, 0.12);
        border-left: 4px solid #8B5CF6;
        padding: 14px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# ESTADO DE STREAMLIT
# =====================================================

valores_iniciales = {
    "resultado": None,
    "retorno_medio": None,
    "indice": 0,
    "reproduciendo": False,
    "esperar_primer_intervalo": True,
    "algoritmo_ejecutado": None,
    "tipo_gestion_ejecutada": None,
    "df_comparacion": None,
}

for clave, valor in valores_iniciales.items():
    if clave not in st.session_state:
        st.session_state[clave] = valor


# =====================================================
# FUNCIONES AUXILIARES
# =====================================================

def obtener_funciones_gestion(tipo_gestion):

    if tipo_gestion == "Particiones fijas":
        return (
            crear_procesos_fijos,
            crear_particiones_fijas,
            ejecutar_fija,
        )

    return (
        crear_procesos_dinamicos,
        crear_particiones_dinamicas,
        ejecutar_dinamica,
    )


def ejecutar_comparacion():

    resultados = []

    tipos = [
        ("Particiones fijas", ejecutar_fija),
        ("Particiones dinámicas", ejecutar_dinamica),
    ]

    for tipo, funcion in tipos:

        for algoritmo_actual in ALGORITMOS_ASIGNACION:

            resultado, retorno_medio = funcion(
                algoritmo=algoritmo_actual
            )

            historial = resultado.historial

            indicadores_historial = [
                estado["indicadores"]
                for estado in historial
            ]

            resultados.append({
                "Gestión": tipo,
                "Algoritmo": algoritmo_actual,
                "Tiempo total (s)": resultado.tiempo,
                "Retorno medio (s)": retorno_medio,

                "Ocupación máxima (KB)": max(
                    i["ocupada"]
                    for i in indicadores_historial
                ),

                "Memoria libre mínima (KB)": min(
                    i["libre"]
                    for i in indicadores_historial
                ),

                "Fragmentación interna máxima (KB)": max(
                    i["fragmentacion_interna"]
                    for i in indicadores_historial
                ),

                "Fragmentación externa máxima (KB)": max(
                    i["fragmentacion_externa"]
                    for i in indicadores_historial
                ),
            })

    return pd.DataFrame(resultados)


# =====================================================
# FUNCIONES DE VISUALIZACIÓN
# =====================================================

def crear_grafico_memoria(estado, tipo_gestion):

    fig = go.Figure()

    # Sistema operativo
    fig.add_shape(
        type="rect",
        x0=0,
        x1=1,
        y0=0,
        y1=MEMORIA_SO,
        fillcolor=COLORES["SO"],
        line=dict(color="white", width=2),
    )

    fig.add_annotation(
        x=0.5,
        y=MEMORIA_SO / 2,
        text=f"SISTEMA OPERATIVO<br>{MEMORIA_SO} KB",
        showarrow=False,
        font=dict(color="white", size=13),
    )

    # Particiones o bloques dinámicos
    posicion = MEMORIA_SO

    for particion in estado["particiones"]:

        y0 = posicion
        y1 = posicion + particion["tamano"]
        posicion = y1

        proceso = particion["proceso"]

        if proceso:

            color = COLORES.get(proceso, "#64748B")

            fragmentacion = (
                particion["tamano"]
                - particion["memoria_proceso"]
            )

            if tipo_gestion == "Particiones fijas":

                texto = (
                    f"<b>{particion['nombre']}</b><br>"
                    f"{particion['tamano']} KB<br>"
                    f"{proceso}<br>"
                    f"Utilizada: {particion['memoria_proceso']} KB<br>"
                    f"Fragmentación interna: {fragmentacion} KB"
                )

            else:

                texto = (
                    f"<b>{particion['nombre']}</b><br>"
                    f"{particion['tamano']} KB<br>"
                    f"{proceso}<br>"
                    f"Memoria utilizada: "
                    f"{particion['memoria_proceso']} KB"
                )

        else:

            color = COLORES["LIBRE"]

            texto = (
                f"<b>{particion['nombre']}</b><br>"
                f"{particion['tamano']} KB<br>"
                f"LIBRE"
            )

        fig.add_shape(
            type="rect",
            x0=0,
            x1=1,
            y0=y0,
            y1=y1,
            fillcolor=color,
            line=dict(color="white", width=2),
        )

        fig.add_annotation(
            x=0.5,
            y=(y0 + y1) / 2,
            text=texto,
            showarrow=False,
            font=dict(color="#111827", size=11),
        )

    titulo = (
        "Distribución de memoria - Particiones fijas"
        if tipo_gestion == "Particiones fijas"
        else "Distribución de memoria - Particiones dinámicas"
    )

    fig.update_layout(
        title=titulo,
        height=650,
        showlegend=False,
        xaxis=dict(
            visible=False,
            range=[0, 1],
        ),
        yaxis=dict(
            title="Memoria (KB)",
            range=[0, MEMORIA_TOTAL],
            dtick=2,
            fixedrange=True,
        ),
        margin=dict(l=50, r=30, t=60, b=30),
    )

    return fig


def mostrar_indicadores(indicadores, tipo_gestion):

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Memoria ocupada",
        f"{indicadores['ocupada']} KB"
    )

    c2.metric(
        "Memoria libre",
        f"{indicadores['libre']} KB"
    )

    c3.metric(
        "Fragmentación interna",
        f"{indicadores['fragmentacion_interna']} KB"
    )

    c4.metric(
        "Memoria utilizada",
        f"{indicadores['utilizada']} KB"
    )

    c5, c6, c7 = st.columns(3)

    c5.metric(
        "Ocupación",
        f"{indicadores['porcentaje_ocupado']:.2f}%"
    )

    c6.metric(
        "Memoria libre",
        f"{indicadores['porcentaje_libre']:.2f}%"
    )

    c7.metric(
        "Fragmentación externa",
        f"{indicadores['fragmentacion_externa']} KB"
    )

    # Indicadores adicionales de particiones dinámicas
    if tipo_gestion == "Particiones dinámicas":

        if (
            "mayor_hueco" in indicadores
            and "numero_huecos" in indicadores
        ):

            st.divider()
            st.subheader("Análisis de fragmentación externa")

            c8, c9 = st.columns(2)

            c8.metric(
                "Mayor bloque libre",
                f"{indicadores['mayor_hueco']} KB"
            )

            c9.metric(
                "Cantidad de bloques libres",
                indicadores["numero_huecos"]
            )


# =====================================================
# ENCABEZADO
# =====================================================

st.markdown(
    '<p class="main-title">Simulador de Gestión de Memoria</p>',
    unsafe_allow_html=True
)

st.markdown(
    '<p class="subtitle">'
    'Particiones fijas y dinámicas | FCFS | '
    'First Fit, Best Fit y Worst Fit'
    '</p>',
    unsafe_allow_html=True
)

st.divider()


# =====================================================
# BARRA LATERAL
# =====================================================

with st.sidebar:

    st.title("Configuración")

    st.subheader("Memoria principal")

    st.metric("Memoria total", f"{MEMORIA_TOTAL} KB")
    st.metric("Sistema operativo", f"{MEMORIA_SO} KB")
    st.metric("Memoria para procesos", f"{MEMORIA_PROCESOS} KB")

    st.divider()

    st.subheader("Tipo de gestión")

    tipo_gestion = st.selectbox(
        "Selecciona la gestión de memoria",
        options=TIPOS_GESTION,
        index=0,
        disabled=st.session_state.resultado is not None,
        help="Selecciona cómo se dividirá la memoria para los procesos."
    )

    _, funcion_particiones, _ = obtener_funciones_gestion(
        tipo_gestion
    )

    st.divider()

    st.subheader("Distribución de memoria")

    if tipo_gestion == "Particiones fijas":

        for particion in funcion_particiones():
            st.write(
                f"**{particion.nombre}:** {particion.tamano} KB"
            )

    else:

        st.write("**Bloque inicial disponible:** 30 KB")
        st.caption(
            "Los bloques se crean y dividen dinámicamente "
            "según el tamaño de cada proceso."
        )

    st.divider()

    st.subheader("Algoritmos de asignación")

    algoritmo = st.selectbox(
        "Algoritmo de asignación",
        options=ALGORITMOS_ASIGNACION,
        index=2,
        disabled=st.session_state.resultado is not None,
        help="Selecciona el algoritmo que utilizará la simulación."
    )

    st.info("Planificación: FCFS")
    st.info(f"Asignación: {algoritmo}")
    st.info(f"Tipo: {tipo_gestion}")

    if st.session_state.algoritmo_ejecutado is not None:

        st.success(
            f"Algoritmo ejecutado: "
            f"{st.session_state.algoritmo_ejecutado}"
        )

        st.success(
            f"Gestión ejecutada: "
            f"{st.session_state.tipo_gestion_ejecutada}"
        )

    st.divider()

    st.subheader("Velocidad de simulación")

    velocidad = st.select_slider(
        "Tiempo entre eventos",
        options=[0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0],
        value=2.0,
        format_func=lambda x: f"{x:.1f} segundos"
    )

    st.caption(
        "Cuanto mayor sea el intervalo, más lenta será la reproducción."
    )

    st.divider()

    iniciar = st.button(
        "▶ Iniciar simulación",
        use_container_width=True,
        type="primary",
        disabled=st.session_state.resultado is not None
    )

    pausar = st.button(
        "⏸ Pausar",
        use_container_width=True,
        disabled=(
            st.session_state.resultado is None
            or not st.session_state.reproduciendo
        )
    )

    continuar = st.button(
        "▶ Continuar",
        use_container_width=True,
        disabled=(
            st.session_state.resultado is None
            or st.session_state.reproduciendo
            or st.session_state.indice >= len(
                st.session_state.resultado.historial
            ) - 1
        )
    )

    siguiente = st.button(
        "⏭ Siguiente evento",
        use_container_width=True,
        disabled=(
            st.session_state.resultado is None
            or st.session_state.indice >= len(
                st.session_state.resultado.historial
            ) - 1
        )
    )

    reiniciar = st.button(
        "↻ Reiniciar",
        use_container_width=True
    )


# =====================================================
# ACCIONES DE LOS CONTROLES
# =====================================================

if iniciar:

    try:

        _, _, funcion_ejecutar = obtener_funciones_gestion(
            tipo_gestion
        )

        resultado, retorno_medio = funcion_ejecutar(
            algoritmo=algoritmo
        )

        st.session_state.resultado = resultado
        st.session_state.retorno_medio = retorno_medio
        st.session_state.algoritmo_ejecutado = algoritmo
        st.session_state.tipo_gestion_ejecutada = tipo_gestion

        st.session_state.indice = 0
        st.session_state.reproduciendo = True
        st.session_state.esperar_primer_intervalo = True

        st.rerun()

    except Exception as error:

        st.error(f"No se pudo ejecutar la simulación: {error}")


if pausar:

    st.session_state.reproduciendo = False
    st.rerun()


if continuar:

    st.session_state.reproduciendo = True
    st.session_state.esperar_primer_intervalo = True
    st.rerun()


if siguiente:

    st.session_state.reproduciendo = False

    st.session_state.indice = min(
        st.session_state.indice + 1,
        len(st.session_state.resultado.historial) - 1
    )

    st.rerun()


if reiniciar:

    st.session_state.resultado = None
    st.session_state.retorno_medio = None
    st.session_state.indice = 0
    st.session_state.reproduciendo = False
    st.session_state.esperar_primer_intervalo = True
    st.session_state.algoritmo_ejecutado = None
    st.session_state.tipo_gestion_ejecutada = None

    st.rerun()


# =====================================================
# VISTA INICIAL
# =====================================================

if st.session_state.resultado is None:

    st.info(
        "👈 Selecciona el tipo de gestión de memoria, "
        "el algoritmo y la velocidad. Después presiona "
        "«Iniciar simulación»."
    )

    funcion_procesos, funcion_particiones, _ = (
        obtener_funciones_gestion(tipo_gestion)
    )

    st.header("Procesos del ejercicio")

    procesos = funcion_procesos()

    df_procesos = pd.DataFrame([
        {
            "Proceso": p.nombre,
            "Memoria requerida": f"{p.memoria} KB",
            "Tiempo de estancia": f"{p.estancia} s",
            "Tiempo de llegada": f"{p.llegada} s",
        }
        for p in procesos
    ])

    st.dataframe(
        df_procesos,
        use_container_width=True,
        hide_index=True
    )

    st.header("Distribución inicial de memoria")

    inicial = {
        "particiones": [
            {
                "nombre": p.nombre,
                "tamano": p.tamano,
                "proceso": None,
                "memoria_proceso": 0,
            }
            for p in funcion_particiones()
        ]
    }

    st.plotly_chart(
        crear_grafico_memoria(inicial, tipo_gestion),
        use_container_width=True
    )


# =====================================================
# SIMULACIÓN
# =====================================================

else:

    resultado = st.session_state.resultado
    historial = resultado.historial
    tipo_ejecutado = st.session_state.tipo_gestion_ejecutada

    @st.fragment(
        run_every=(
            velocidad
            if st.session_state.reproduciendo
            else None
        )
    )
    def mostrar_simulacion():

        if st.session_state.reproduciendo:

            if st.session_state.esperar_primer_intervalo:

                st.session_state.esperar_primer_intervalo = False

            else:

                if st.session_state.indice < len(historial) - 1:
                    st.session_state.indice += 1

                if st.session_state.indice >= len(historial) - 1:
                    st.session_state.reproduciendo = False

        indice = st.session_state.indice
        estado = historial[indice]

        # RESUMEN
        st.header("📊 Resumen de la simulación")

        st.caption(
            f"Gestión: {tipo_ejecutado} | "
            f"Algoritmo: {st.session_state.algoritmo_ejecutado} | "
            f"Planificación: FCFS"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Tiempo de simulación",
            f"{estado['tiempo']:.2f} s"
        )

        c2.metric(
            "Procesos finalizados",
            sum(
                1 for p in estado["procesos"]
                if p["estado"] == "Finalizado"
            )
        )

        c3.metric(
            "Tiempo de retorno medio final",
            f"{st.session_state.retorno_medio:.3f} s"
        )

        # PROGRESO
        progreso = (
            indice / (len(historial) - 1)
            if len(historial) > 1 else 1
        )

        st.progress(progreso)

        st.caption(
            f"Estado {indice + 1} de {len(historial)}"
        )

        if st.session_state.reproduciendo:

            st.success("▶ Simulación en reproducción")

        elif indice == len(historial) - 1:

            st.success("✓ Simulación finalizada")

        else:

            st.warning("⏸ Simulación pausada")

        st.divider()

        # EVENTOS DEL INSTANTE ACTUAL
        st.header("📢 ¿Qué está sucediendo?")

        if indice == 0:

            st.info(
                "Estado inicial: la memoria está libre "
                "y todavía no se han asignado procesos."
            )

        else:

            tiempo_actual = estado["tiempo"]

            eventos_actuales = [
                e for e in resultado.eventos
                if abs(e["tiempo"] - tiempo_actual) < 0.0001
            ]

            if eventos_actuales:

                for evento in eventos_actuales:

                    st.markdown(
                        f"""
                        <div class="event-box">
                            <strong>{evento['evento']}</strong><br>
                            {evento['detalle']}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

            else:

                st.info("No se registraron eventos en este instante.")

        st.divider()

        # GRÁFICO Y MÉTRICAS
        st.header("⏱️ Estado actual de la memoria")

        col_grafico, col_metricas = st.columns([1, 1.3])

        with col_grafico:

            st.plotly_chart(
                crear_grafico_memoria(estado, tipo_ejecutado),
                use_container_width=True
            )

        with col_metricas:

            st.subheader("Indicadores de memoria")

            mostrar_indicadores(
                estado["indicadores"],
                tipo_ejecutado
            )

            st.subheader("Estado de los procesos")

            nombre_ubicacion = (
                "Partición"
                if tipo_ejecutado == "Particiones fijas"
                else "Bloque"
            )

            df_estado = pd.DataFrame([
                {
                    "Proceso": p["nombre"],
                    "Estado": p["estado"],
                    nombre_ubicacion: p["particion"] or "—",
                }
                for p in estado["procesos"]
            ])

            st.dataframe(
                df_estado,
                use_container_width=True,
                hide_index=True
            )

        # RESULTADOS
        st.divider()

        st.header("📋 Resultados de los procesos")

        nombre_ubicacion = (
            "Partición"
            if tipo_ejecutado == "Particiones fijas"
            else "Bloque"
        )

        df_resultados = pd.DataFrame([
            {
                "Proceso": p.nombre,
                "Memoria": f"{p.memoria} KB",
                nombre_ubicacion: p.particion or "—",
                "Llegada": f"{p.llegada:.2f} s",
                "Inicio": (
                    f"{p.inicio:.2f} s"
                    if p.inicio is not None else "—"
                ),
                "Finalización": (
                    f"{p.finalizacion:.2f} s"
                    if p.finalizacion is not None else "—"
                ),
                "Retorno": (
                    f"{p.retorno:.2f} s"
                    if p.retorno is not None else "—"
                ),
                "Estado": p.estado,
            }
            for p in resultado.procesos
        ])

        with st.expander("Ver resultados calculados de todos los procesos"):

            st.dataframe(
                df_resultados,
                use_container_width=True,
                hide_index=True
            )

        # HISTORIAL
        with st.expander("📜 Historial completo de eventos"):

            df_eventos = pd.DataFrame([
                {
                    "Tiempo": f"{e['tiempo']:.2f} s",
                    "Evento": e["evento"],
                    "Detalle": e["detalle"],
                }
                for e in resultado.eventos
            ])

            st.dataframe(
                df_eventos,
                use_container_width=True,
                hide_index=True
            )

        # EXPORTACIÓN
        st.divider()

        csv = df_resultados.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            "📥 Descargar resultados CSV",
            data=csv,
            file_name="resultados_memoria.csv",
            mime="text/csv"
        )

    mostrar_simulacion()


# =====================================================
# COMPARACIÓN DE ALGORITMOS
# =====================================================

st.divider()

st.header("📊 Comparación de algoritmos")

st.write(
    "Compara el comportamiento de First Fit, Best Fit y "
    "Worst Fit en las particiones fijas y dinámicas."
)

st.info(
    "Se ejecutarán seis simulaciones utilizando los mismos "
    "procesos y tiempos de estancia del ejercicio."
)

if st.button(
    "🔍 Ejecutar comparación de algoritmos",
    use_container_width=True,
    type="primary"
):

    try:

        with st.spinner("Ejecutando las seis simulaciones..."):

            st.session_state.df_comparacion = ejecutar_comparacion()

        st.success("Comparación completada correctamente.")

    except Exception as error:

        st.error(
            f"No se pudo realizar la comparación: {error}"
        )


if st.session_state.df_comparacion is not None:

    df_comparacion = st.session_state.df_comparacion

    st.subheader("Resultados generales")

    st.dataframe(
        df_comparacion,
        use_container_width=True,
        hide_index=True
    )

    # ---------------------------------------------
    # GRÁFICO DE TIEMPO TOTAL
    # ---------------------------------------------

    st.subheader("Comparación del tiempo total")

    fig_tiempo = go.Figure()

    for tipo in TIPOS_GESTION:

        datos = df_comparacion[
            df_comparacion["Gestión"] == tipo
        ]

        fig_tiempo.add_trace(
            go.Bar(
                name=tipo,
                x=datos["Algoritmo"],
                y=datos["Tiempo total (s)"],
                text=datos["Tiempo total (s)"].round(3),
                textposition="auto",
            )
        )

    fig_tiempo.update_layout(
        barmode="group",
        xaxis_title="Algoritmo de asignación",
        yaxis_title="Tiempo (segundos)",
        legend_title="Gestión de memoria",
        height=420,
    )

    st.plotly_chart(
        fig_tiempo,
        use_container_width=True
    )

    # ---------------------------------------------
    # GRÁFICO DE RETORNO MEDIO
    # ---------------------------------------------

    st.subheader("Comparación del tiempo de retorno medio")

    fig_retorno = go.Figure()

    for tipo in TIPOS_GESTION:

        datos = df_comparacion[
            df_comparacion["Gestión"] == tipo
        ]

        fig_retorno.add_trace(
            go.Bar(
                name=tipo,
                x=datos["Algoritmo"],
                y=datos["Retorno medio (s)"],
                text=datos["Retorno medio (s)"].round(3),
                textposition="auto",
            )
        )

    fig_retorno.update_layout(
        barmode="group",
        xaxis_title="Algoritmo de asignación",
        yaxis_title="Retorno medio (segundos)",
        legend_title="Gestión de memoria",
        height=420,
    )

    st.plotly_chart(
        fig_retorno,
        use_container_width=True
    )

    # ---------------------------------------------
    # GRÁFICO DE OCUPACIÓN MÁXIMA
    # ---------------------------------------------

    st.subheader("Comparación de ocupación máxima")

    fig_ocupacion = go.Figure()

    for tipo in TIPOS_GESTION:

        datos = df_comparacion[
            df_comparacion["Gestión"] == tipo
        ]

        fig_ocupacion.add_trace(
            go.Bar(
                name=tipo,
                x=datos["Algoritmo"],
                y=datos["Ocupación máxima (KB)"],
                text=datos["Ocupación máxima (KB)"],
                textposition="auto",
            )
        )

    fig_ocupacion.update_layout(
        barmode="group",
        xaxis_title="Algoritmo de asignación",
        yaxis_title="Memoria ocupada (KB)",
        legend_title="Gestión de memoria",
        height=420,
    )

    st.plotly_chart(
        fig_ocupacion,
        use_container_width=True
    )

    # ---------------------------------------------
    # GRÁFICO DE FRAGMENTACIÓN
    # ---------------------------------------------

    st.subheader("Comparación de fragmentación")

    fig_fragmentacion = go.Figure()

    for tipo in TIPOS_GESTION:

        datos = df_comparacion[
            df_comparacion["Gestión"] == tipo
        ]

        fig_fragmentacion.add_trace(
            go.Bar(
                name=f"{tipo} - Interna",
                x=datos["Algoritmo"],
                y=datos["Fragmentación interna máxima (KB)"],
            )
        )

        fig_fragmentacion.add_trace(
            go.Bar(
                name=f"{tipo} - Externa",
                x=datos["Algoritmo"],
                y=datos["Fragmentación externa máxima (KB)"],
            )
        )

    fig_fragmentacion.update_layout(
        barmode="group",
        xaxis_title="Algoritmo de asignación",
        yaxis_title="Fragmentación (KB)",
        legend_title="Tipo de fragmentación",
        height=450,
    )

    st.plotly_chart(
        fig_fragmentacion,
        use_container_width=True
    )

    # ---------------------------------------------
    # DESCARGA DE COMPARACIÓN
    # ---------------------------------------------

    csv_comparacion = df_comparacion.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "📥 Descargar comparación CSV",
        data=csv_comparacion,
        file_name="comparacion_algoritmos.csv",
        mime="text/csv"
    )


# =====================================================
# PIE DE PÁGINA
# =====================================================

st.divider()

st.caption(
    "Simulador de Gestión de Memoria | Sistemas Operativos"
)
