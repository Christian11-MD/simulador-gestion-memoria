
const $ = id => document.getElementById(id);
const col = i => `hsl(${(i * 47 + 10) % 360},65%,68%)`;

let S = null, timer = null;

const def = [
    [0, .3, 4],
    [0, .1, 2],
    [0, .5, 7],
    [0, .4, 15],
    [0, .8, 8],
    [0, .2, 12]
];

function addRow(a, b, s) {
    const n = $('pt').rows.length + 1;
    const r = $('pt').insertRow();

    r.innerHTML = `
        <td>${n}</td>
        <td><input type="number" step="any" min="0" value="${a}"></td>
        <td><input type="number" step="any" min="0.01" value="${b}"></td>
        <td><input type="number" min="1" value="${s}"></td>
        <td><button class="s">Quitar</button></td>
    `;

    r.querySelector('button').onclick = () => {
        r.remove();

        [...$('pt').rows].forEach((x, i) => {
            x.cells[0].textContent = i + 1;
        });
    };
}

def.forEach(d => addRow(...d));

$('add').onclick = () => addRow(0, 0.3, 4);

$('tipo').onchange = () => {
    const f = $('tipo').value == 'f';
    $('pw').style.display = f ? 'block' : 'none';
    $('rw').style.display = f ? 'none' : 'block';
};

$('pol').onchange = () => {
    $('qw').style.display =
        $('pol').value == 'Round Robin' ? 'block' : 'none';
};

$('tipo').onchange();

function init() {
    stop();

    const dt = +$('dt').value || 0.1;
    const dec = (String(dt).split('.')[1] || '').length;
    const U = x => Math.round(x / dt);

    const fixed = $('tipo').value == 'f';
    const so = +$('so').value || 0;

    const blocks = [];

    if (so) {
        blocks.push({
            size: so,
            pid: 'SO',
            used: so,
            sys: true
        });
    }

    if (fixed) {
        $('parts').value.split(',')
            .map(Number)
            .filter(x => x > 0)
            .forEach(s => {
                blocks.push({
                    size: s,
                    pid: null,
                    used: 0,
                    part: true
                });
            });
    } else {
        blocks.push({
            size: +$('ram').value || 1,
            pid: null,
            used: 0
        });
    }

    const procs = [...$('pt').rows].map((r, i) => {
        const b = Math.max(
            1,
            U(+r.cells[2].children[0].value)
        );

        return {
            id: i + 1,
            name: 'P' + (i + 1),
            arr: U(+r.cells[1].children[0].value),
            burst: b,
            rem: b,
            size: +r.cells[3].children[0].value,
            part: -1,
            loaded: false,
            done: false,
            end: null,
            firstStart: null
        };
    });

    const total = blocks.reduce((a, b) => a + b.size, 0);

    const invalid =
        procs.some(p =>
            !Number.isFinite(p.arr) ||
            p.arr < 0 ||
            !Number.isFinite(p.size) ||
            p.size <= 0 ||
            !Number.isFinite(p.burst) ||
            p.burst <= 0
        ) ||
        !Number.isFinite(dt) ||
        dt <= 0 ||
        !Number.isFinite(so) ||
        so < 0 ||
        (fixed && blocks.filter(b => b.part).length === 0) ||
        (!fixed && blocks.length - (so ? 1 : 0) !== 1) ||
        blocks.some(b =>
            !Number.isFinite(b.size) || b.size <= 0
        ) ||
        total <= so;

    if (invalid) {
        alert('Revisa la configuración: memoria, paso de tiempo y datos de los procesos deben ser válidos.');
        return;
    }

    if (procs.some(p =>
        p.size > (
            fixed
                ? Math.max(0, ...blocks.filter(b => b.part).map(b => b.size))
                : blocks.find(b => !b.sys).size
        )
    )) {
        alert('Hay procesos que no caben en ninguna partición o en la memoria disponible.');
        return;
    }

    S = {
        fixed,
        blocks,
        procs,
        dt,
        dec,
        t: 0,
        cur: null,
        qleft: 0,
        rrq: [],
        gantt: [],
        total,
        end: false,
        msg: ''
    };

    $('hist').innerHTML = '';
    $('hi').tBodies[0].innerHTML = '';

    admit();
    snap();
    draw();
}

const fmt = v => (v * S.dt).toFixed(S.dec);

function pick(c) {
    if (!c.length) return -1;

    const f = $('fit').value;

    if (f == 'p') return c[0];

    return c.reduce((a, b) =>
        (
            f == 'm'
                ? S.blocks[b].size < S.blocks[a].size
                : S.blocks[b].size > S.blocks[a].size
        ) ? b : a
    );
}

function load(p, i) {
    const b = S.blocks[i];

    if (S.fixed) {
        b.pid = p.id;
        b.used = p.size;
    } else {
        const rest = b.size - p.size;

        S.blocks.splice(
            i,
            1,
            {
                size: p.size,
                pid: p.id,
                used: p.size
            },
            ...(rest ? [{
                size: rest,
                pid: null,
                used: 0
            }] : [])
        );
    }

    p.loaded = true;

    // Evitar duplicados en la cola Round Robin.
    if (!S.rrq.includes(p)) {
        S.rrq.push(p);
    }
}

function release(p) {
    const i = S.blocks.findIndex(b => b.pid == p.id);

    if (i < 0) return;

    S.blocks[i].pid = null;
    S.blocks[i].used = 0;

    if (!S.fixed) {
        for (let k = 0; k < S.blocks.length - 1;) {
            if (!S.blocks[k].pid && !S.blocks[k + 1].pid) {
                S.blocks[k].size += S.blocks[k + 1].size;
                S.blocks.splice(k + 1, 1);
            } else {
                k++;
            }
        }
    }

    p.loaded = false;
    p.done = true;
    p.end = S.t;
}

function ind() {
    const sum = f =>
        S.blocks.reduce((a, b) => a + f(b), 0);

    const occ = sum(b => b.pid ? b.used : 0);
    const fi = sum(b => b.pid ? b.size - b.used : 0);
    const fr = sum(b => b.pid ? 0 : b.size);

    const mx = Math.max(
        0,
        ...S.blocks.filter(b => !b.pid).map(b => b.size)
    );

    const fe = !S.fixed && fr > 0
        ? Math.max(0, fr - mx)
        : 0;

    return { occ, fi, fr, fe };
}

function snap() {
    const i = ind();
    const T = S.total;
    const pc = v => (v / T * 100).toFixed(1);

    const r = $('hi').tBodies[0].insertRow();

    r.innerHTML = `
        <td>${fmt(S.t)}</td>
        <td>${i.occ}</td>
        <td>${pc(i.occ)}</td>
        <td>${i.fr}</td>
        <td>${pc(i.fr)}</td>
        <td>${i.fi}</td>
        <td>${pc(i.fi)}</td>
        <td>${i.fe}</td>
        <td>${pc(i.fe)}</td>
        <td>${S.gantt.length
            ? (
                S.gantt.filter(g => g).length /
                S.gantt.length * 100
            ).toFixed(1)
            : '-'
        }</td>
    `;

    const d = document.createElement('div');

    d.innerHTML =
        bar(S.blocks, 2, i.fe > 0) +
        `<span>${fmt(S.t)}</span>`;

    $('hist').appendChild(d);
    $('hist').scrollLeft = 1e6;
}

function admit() {
    const pol = $('pol').value;

    const k = p =>
        pol == 'SJF' ? p.burst :
        pol == 'SRTF' ? p.rem :
        p.arr;

    const perQ = S.fixed && $('cola').value == 'p';

    const idx = f =>
        S.blocks.reduce((a, b, i) => {
            if (f(b)) a.push(i);
            return a;
        }, []);

    const w = S.procs
        .filter(p =>
            p.arr <= S.t && !p.loaded && !p.done
        )
        .sort((a, b) =>
            k(a) - k(b) ||
            a.arr - b.arr ||
            a.id - b.id
        );

    if (perQ) {
        w.forEach(p => {
            if (p.part < 0) {
                p.part = pick(
                    idx(b => b.part && b.size >= p.size)
                );
            }
        });
    }

    w.forEach(p => {
        const i = perQ
            ? p.part
            : pick(idx(b => !b.pid && b.size >= p.size));

        if (i >= 0 && !S.blocks[i].pid) {
            load(p, i);
        }
    });
}

/* =====================================
   PLANIFICACIÓN DE PROCESOS
===================================== */

function step() {
    if (!S || S.end) return;

    const pol = $('pol').value;

    if (
        !S.procs.some(p => p.loaded) &&
        !S.procs.some(p => p.arr > S.t) &&
        S.procs.some(p => !p.done)
    ) {
        S.end = true;
        S.msg = 'Hay procesos que no caben en ninguna partición.';
        stop();
        draw();
        return;
    }

    if (pol === 'Round Robin') {

        // Seleccionar un proceso cuando no hay uno ejecutándose.
        if (!S.cur) {
            S.cur = S.rrq.shift() || null;

            const quantum = Number($('q').value);

            const quantumUnits = Math.max(
                1,
                Math.ceil(
                    (quantum > 0 ? quantum : S.dt) /
                    S.dt - 1e-9
                )
            );

            S.qleft = S.cur ? quantumUnits : 0;
        }

    } else if (pol === 'SRTF') {

        const ld = S.procs.filter(p => p.loaded);

        S.cur = ld.sort((a, b) =>
            a.rem - b.rem ||
            a.arr - b.arr ||
            a.id - b.id
        )[0] || null;

    } else if (!S.cur) {

        const ld = S.procs.filter(p => p.loaded);

        S.cur = ld.sort((a, b) =>
            (pol === 'SJF' ? a.burst - b.burst : 0) ||
            a.arr - b.arr ||
            a.id - b.id
        )[0] || null;
    }

    const c = S.cur;

    // Registrar el proceso ejecutado.
    S.gantt.push(c ? c.id : 0);

    if (c) {
        if (c.firstStart === null) {
            c.firstStart = S.t;
        }

        c.rem--;

        if (pol === 'Round Robin') {
            S.qleft--;
        }
    }

    S.t++;

    // Primero se comprueba si el proceso terminó.
    if (c && c.rem <= 0) {
        release(c);

        S.rrq = S.rrq.filter(p => p !== c);

        S.cur = null;
        S.qleft = 0;

    } else if (
        c &&
        pol === 'Round Robin' &&
        S.qleft <= 0
    ) {
        // Quantum agotado: vuelve al final de la cola.
        if (!S.rrq.includes(c)) {
            S.rrq.push(c);
        }

        S.cur = null;
        S.qleft = 0;
    }

    if (S.procs.every(p => p.done)) {
        S.end = true;
        S.msg = 'Simulación finalizada.';
        stop();
    } else {
        admit();
    }

    draw();
    snap();
}

/* =====================================
   REPRESENTACIÓN DE LA MEMORIA
===================================== */

function bar(blocks, m, fe) {
    return `<div class="mem">` + blocks.map(b => {
        const g = `class="blk" style="flex-grow:${b.size}"`;

        if (b.sys) {
            return `
                <div ${g}>
                    <div class="so" style="flex-grow:1">
                        ${m == 1 ? 'S.O. ' + b.size + 'K' :
                          m == 2 ? 'SO' : ''}
                    </div>
                </div>
            `;
        }

        if (!b.pid) {
            const isFrag =
                fe &&
                !S.fixed &&
                b.size < Math.max(
                    0,
                    ...blocks.filter(x => !x.pid).map(x => x.size)
                );

            return `
                <div ${g}>
                    <div class="${isFrag ? 'fe' : 'fr'}"
                         style="flex-grow:1">
                        ${m == 1
                            ? b.size + 'K libre' +
                              (isFrag ? ' (F.E.)' : '')
                            : ''
                        }
                    </div>
                </div>
            `;
        }

        return `
            <div ${g}>
                <div style="flex-grow:${b.used};background:${col(b.pid - 1)}">
                    ${m == 1 ? 'P' + b.pid + ' ' + b.used + 'K' :
                      m == 2 ? 'P' + b.pid : ''}
                </div>

                ${b.size > b.used
                    ? `<div class="fi"
                           style="flex-grow:${b.size - b.used}">
                            ${m == 1
                                ? 'F.I. ' + (b.size - b.used) + 'K'
                                : ''
                            }
                       </div>`
                    : ''
                }
            </div>
        `;
    }).join('') + '</div>';
}

/* =====================================
   DIAGRAMA DE GANTT
===================================== */

function renderGantt() {
    const root = $('gantt');

    if (!S.gantt.length) {
        root.innerHTML = `
            <div class="gantt-empty">
                Inicia la simulación para visualizar la planificación.
            </div>
        `;
        return;
    }

    const total = S.gantt.length;
    const runs = [];

    let start = 0;
    let current = S.gantt[0];

    for (let i = 1; i <= total; i++) {
        if (i === total || S.gantt[i] !== current) {
            runs.push({
                id: current,
                start,
                end: i
            });

            start = i;
            current = S.gantt[i];
        }
    }

    const lanes = [
        ...S.procs.map(p => p.id),
        0
    ];

    const divisions = Math.min(total, 10);
    const ticks = [];

    for (let i = 0; i <= divisions; i++) {
        const tick = Math.round(i * total / divisions);

        if (!ticks.includes(tick)) {
            ticks.push(tick);
        }
    }

    const axis = ticks.map(tick => `
        <span style="left:${tick / total * 100}%">
            ${fmt(tick)}
        </span>
    `).join('');

    const rows = lanes.map(id => {
        const label = id === 0 ? 'CPU inactiva' : 'P' + id;

        const bars = runs
            .filter(r => r.id === id)
            .map(r => {
                const left = r.start / total * 100;
                const width = (r.end - r.start) / total * 100;

                const background = id === 0
                    ? '#e9edf3'
                    : col(id - 1);

                return `
                    <div
                        class="gantt-task ${id === 0 ? 'idle' : ''}"
                        style="
                            left:${left}%;
                            width:${width}%;
                            background:${background};
                        "
                        title="${label}: ${fmt(r.start)} - ${fmt(r.end)} s"
                    >
                        <span>
                            ${id === 0 ? 'Inactivo' : 'P' + id}
                        </span>
                    </div>
                `;
            }).join('');

        return `
            <div class="gantt-lane">
                <div class="gantt-lane-label">${label}</div>

                <div class="gantt-track">
                    <div class="gantt-grid"></div>
                    ${bars}
                </div>
            </div>
        `;
    }).join('');

    root.innerHTML = `
        <div class="gantt-inner">

            <div class="gantt-axis">
                <div></div>

                <div class="gantt-axis-track">
                    ${axis}
                </div>
            </div>

            ${rows}

            <div class="gantt-footer">
                <span>Inicio: 0 s</span>
                <span>Duración: ${fmt(total)} s</span>
            </div>

        </div>
    `;

    root.scrollLeft = root.scrollWidth;
}

/* =====================================
   ACTUALIZACIÓN DE LA INTERFAZ
===================================== */

function draw() {
    $('tm').textContent = 't = ' + fmt(S.t) + ' s';

    const i = ind();
    const T = S.total;

    $('mem').innerHTML = bar(S.blocks, 1, i.fe > 0);

    const pc = v => (v / T * 100).toFixed(1) + '%';

    $('ind').innerHTML = [
        ['Ocupado (con S.O.)', i.occ],
        ['Libre', i.fr],
        ['Frag. interna', i.fi],
        ['Frag. externa', i.fe]
    ].map(r => `
        <tr>
            <td>${r[0]}</td>
            <td>${r[1]}K</td>
            <td>${pc(r[1])}</td>
        </tr>
    `).join('') + `
        <tr>
            <td>Total</td>
            <td>${T}K</td>
            <td></td>
        </tr>
    `;

    // Métricas de utilización.
    const busy = S.gantt.filter(g => g !== 0).length;
    const elapsed = S.gantt.length;

    const cpuPercent = elapsed > 0
        ? (busy / elapsed) * 100
        : 0;

    const ramPercent = T > 0
        ? (i.occ / T) * 100
        : 0;

    const u = (name, pct, detail) => `
        <div class="u">
            ${name}: <b>${pct.toFixed(1)}%</b> (${detail})
            <div class="tr">
                <div style="width:${Math.min(100, pct)}%"></div>
            </div>
        </div>
    `;

    $('uso').innerHTML =
        u(
            'RAM ocupada',
            ramPercent,
            i.occ + 'K de ' + T + 'K'
        ) +
        u(
            'CPU ocupada',
            cpuPercent,
            fmt(busy) + ' s de ' + fmt(elapsed) + ' s'
        ) +
        `
        <div class="u">
            Tiempo simulado: <b>${fmt(S.t)} s</b>
        </div>
        `;

    const w = S.procs
        .filter(p => p.arr <= S.t && !p.loaded && !p.done)
        .map(p => p.name);

    $('st').textContent =
        `CPU: ${S.cur ? S.cur.name : '-'}   ` +
        `En espera: ${w.join(', ') || '-'}   ${S.msg}`;

    renderGantt();

    $('ps').innerHTML = S.procs.map(p => `
        <tr>
            <td>
                <span style="
                    background:${col(p.id - 1)};
                    padding:0 8px;
                    margin-right:6px
                "></span>
                ${p.name}
            </td>
            <td>${fmt(Math.max(p.rem, 0))}</td>
            <td>
                ${p.done ? 'Terminado' :
                  S.cur === p ? 'Ejecutando' :
                  p.loaded ? 'Listo en memoria' :
                  p.arr <= S.t ? 'Espera de memoria' :
                  'No llegó'}
            </td>
            <td>${p.done ? fmt(p.end) : '-'}</td>
            <td>${p.done ? fmt(p.end - p.arr) : '-'}</td>
            <td>${p.done ? fmt(p.end - p.arr - p.burst) : '-'}</td>
            <td>${p.firstStart !== null
                ? fmt(p.firstStart - p.arr)
                : '-'}
            </td>
        </tr>
    `).join('');

    const dn = S.procs.filter(p => p.done);

    $('avg').textContent = dn.length
        ? (
            dn.reduce((a, p) => a + p.end - p.arr, 0) /
            dn.length * S.dt
          ).toFixed(3) + ' s' +
          (dn.length < S.procs.length ? ' (parcial)' : '')
        : '-';

    $('avgwait').textContent = dn.length
        ? (
            dn.reduce(
                (a, p) => a + p.end - p.arr - p.burst,
                0
            ) / dn.length * S.dt
          ).toFixed(3) + ' s'
        : '-';

    $('avgresp').textContent = dn.length
        ? (
            dn.reduce(
                (a, p) => a + (p.firstStart - p.arr),
                0
            ) / dn.length * S.dt
          ).toFixed(3) + ' s'
        : '-';
}

/* =====================================
   CONTROLES
===================================== */

function stop() {
    clearInterval(timer);
    timer = null;
    $('go').textContent = 'Iniciar';
}

$('go').onclick = () => {
    if (timer) return stop();

    if (S.end) init();

    $('go').textContent = 'Pausar';
    timer = setInterval(step, +$('spd').value);
    step();
};

$('spd').onchange = () => {
    if (timer) {
        clearInterval(timer);
        timer = setInterval(step, +$('spd').value);
    }
};

$('stp').onclick = () => {
    stop();
    step();
};

$('rst').onclick = init;

init();
