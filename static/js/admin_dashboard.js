
/* =========================================
   KOVA - PANEL ADMINISTRATIVO
   ========================================= */

document.addEventListener('DOMContentLoaded', () => {

    'use strict';

    const sidebar = document.getElementById('sidebar');
    const menuToggle = document.getElementById('menuToggle');
    const overlay = document.getElementById('sidebarOverlay');

    const pageTitle = document.getElementById('pageTitle');
    const breadcrumb = document.getElementById('breadcrumb');

    const navItems = document.querySelectorAll('.nav-item');
    const sections = document.querySelectorAll('.admin-section');

    const mobileMedia = window.matchMedia('(max-width: 1000px)');

    /* =========================================
       NOMBRES DE LOS MÓDULOS
       ========================================= */

    const sectionTitles = {
        inicio: 'Panel administrativo',
        usuarios: 'Gestión de usuarios',
        mascotas: 'Gestión de mascotas',
        vendedores: 'Gestión de vendedores',
        prestadores: 'Prestadores de servicios',
        productos: 'Gestión de productos',
        servicios: 'Gestión de servicios',
        pedidos: 'Pedidos y pagos',
        suscripciones: 'Gestión de suscripciones',
        administradores: 'Gestión de administradores',
        seguridad: 'Seguridad y actividad',
        configuracion: 'Configuración general',
        galeria: 'Galería de efectos',
        paypal: 'Transacciones PayPal',
        auditoria: 'Auditoría'
    };

    /* =========================================
       MENÚ RESPONSIVE
       ========================================= */

    function openMenu() {

        if (!mobileMedia.matches) return;

        sidebar.classList.add('open');
        overlay.classList.add('active');

        document.body.classList.add('menu-open');

        menuToggle.setAttribute('aria-expanded', 'true');
        menuToggle.setAttribute('aria-label', 'Cerrar menú');

        sidebar.inert = false;

        const activeButton = sidebar.querySelector(
            '.nav-item.active'
        );

        if (activeButton) {
            activeButton.focus();
        }
    }

    function closeMenu(restoreFocus = false) {

        sidebar.classList.remove('open');
        overlay.classList.remove('active');

        document.body.classList.remove('menu-open');

        menuToggle.setAttribute('aria-expanded', 'false');
        menuToggle.setAttribute('aria-label', 'Abrir menú');

        if (restoreFocus && mobileMedia.matches) {
            menuToggle.focus();
        }

        sidebar.inert = mobileMedia.matches;
    }

    menuToggle.addEventListener('click', () => {

        if (sidebar.classList.contains('open')) {
            closeMenu(true);
        } else {
            openMenu();
        }
    });

    overlay.addEventListener('click', () => {
        closeMenu(true);
    });

    document.addEventListener('keydown', (event) => {

        if (
            event.key === 'Escape' &&
            sidebar.classList.contains('open')
        ) {
            closeMenu(true);
        }
    });

    mobileMedia.addEventListener('change', () => {
        closeMenu();
    });

    /* =========================================
       NAVEGACIÓN ENTRE MÓDULOS
       ========================================= */

    function showSection(sectionId, updateUrl = true) {

        const target = document.getElementById(sectionId);

        if (
            !target ||
            !target.classList.contains('admin-section')
        ) {
            return;
        }

        sections.forEach(section => {

            const isActive = section.id === sectionId;

            section.hidden = !isActive;

            section.classList.toggle(
                'active',
                isActive
            );
        });

        navItems.forEach(item => {

            const isActive =
                item.dataset.section === sectionId;

            item.classList.toggle(
                'active',
                isActive
            );

            if (isActive) {
                item.setAttribute('aria-current', 'page');
            } else {
                item.removeAttribute('aria-current');
            }
        });

        const title =
            sectionTitles[sectionId] ||
            'Panel administrativo';

        pageTitle.textContent = title;

        breadcrumb.textContent =
            'Administración / ' +
            (sectionId === 'inicio' ? 'Inicio' : title);

        document.title = title + ' | KOVA';

        if (updateUrl) {

            history.replaceState(
                null,
                '',
                '#' + sectionId
            );
        }

        closeMenu(
            sidebar.classList.contains('open')
        );

        window.scrollTo({
            top: 0,
            behavior: 'auto'
        });
    }

    /* =========================================
       BOTONES DEL MENÚ LATERAL
       ========================================= */

    navItems.forEach(item => {

        item.addEventListener('click', () => {

            showSection(
                item.dataset.section
            );
        });
    });

    /* =========================================
       TARJETAS Y ACCESOS RÁPIDOS
       ========================================= */

    document.querySelectorAll('[data-go]').forEach(button => {

        button.addEventListener('click', () => {

            showSection(
                button.dataset.go
            );
        });
    });

    /* =========================================
       FECHA Y AÑO ACTUAL
       ========================================= */

    const currentDate = document.getElementById('currentDate');
    const currentYear = document.getElementById('currentYear');

    const now = new Date();

    if (currentDate) {

        currentDate.textContent =
            new Intl.DateTimeFormat('es-MX', {
                weekday: 'long',
                day: 'numeric',
                month: 'long',
                year: 'numeric'
            }).format(now);
    }

    if (currentYear) {
        currentYear.textContent = now.getFullYear();
    }

    /* =========================================
       RESTAURAR MÓDULO AL RECARGAR
       ========================================= */

    function restoreSection() {

        const sectionFromUrl =
            window.location.hash.substring(1);

        const requestedSection =
            document.getElementById(sectionFromUrl);

        if (
            requestedSection &&
            requestedSection.classList.contains('admin-section')
        ) {

            showSection(sectionFromUrl, false);

        } else {

            showSection('inicio', false);
        }
    }

    /* =========================================
       ESTADÍSTICAS ADMINISTRATIVAS
       ========================================= */

    let consultandoEstadisticas = false;

    const formatoNumero = new Intl.NumberFormat('es-MX');

    const formatoMoneda = new Intl.NumberFormat('es-MX', {
        style: 'currency',
        currency: 'MXN',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });

    function actualizarEstadoMySQL(estado, mensaje) {

        const elemento = document.getElementById(
            'mysqlStatus'
        );

        if (!elemento) return;

        elemento.className = 'status-badge ' + estado;
        elemento.textContent = mensaje;
    }

    /* =========================================
       GRÁFICAS DEL PANEL PRINCIPAL
       ========================================= */

    function renderChart(stats) {

        const chart = document.getElementById(
            'activityChart'
        );

        const items = [
            ['usuarios', 'Usuarios'],
            ['mascotas', 'Mascotas'],
            ['productos', 'Productos'],
            ['servicios', 'Servicios'],
            ['pedidos', 'Pedidos'],
            ['suscripciones', 'Suscripciones']
        ].filter(([key]) =>
            stats[key] != null &&
            Number.isFinite(Number(stats[key]))
        );

        const max = Math.max(
            1,
            ...items.map(([key]) => Number(stats[key]))
        );

        chart.replaceChildren();

        for (const [key, label] of items) {

            const row = document.createElement('div');
            row.className = 'chart-row';

            const name = document.createElement('span');
            name.textContent = label;

            const bar = document.createElement('progress');
            bar.max = max;
            bar.value = Number(stats[key]);
            bar.setAttribute('aria-label', label);

            const count = document.createElement('strong');

            count.textContent =
                formatoNumero.format(stats[key]);

            row.append(name, bar, count);
            chart.append(row);
        }
    }

    /* =========================================
       CONSULTAR ESTADÍSTICAS DESDE FLASK
       ========================================= */

    async function cargarEstadisticas() {

        if (consultandoEstadisticas) return;

        consultandoEstadisticas = true;

        try {

            const respuesta = await fetch(
                '/api/admin/estadisticas',
                {
                    method: 'GET',
                    credentials: 'same-origin',
                    cache: 'no-store',
                    headers: {
                        'Accept': 'application/json'
                    }
                }
            );

            if (
                respuesta.redirected ||
                respuesta.status === 401 ||
                respuesta.status === 403
            ) {

                window.location.href = '/login';
                return;
            }

            if (!respuesta.ok) {

                throw new Error(
                    'No fue posible consultar las estadísticas.'
                );
            }

            const datos = await respuesta.json();

            if (!datos.success || !datos.estadisticas) {

                throw new Error(
                    'Respuesta del servidor incorrecta.'
                );
            }

            document.querySelectorAll('[data-stat]')
                .forEach(elemento => {

                    const indicador = elemento.dataset.stat;

                    const valor =
                        datos.estadisticas[indicador];

                    const estado = document.getElementById(
                        'status-' + indicador
                    );

                    if (
                        valor === undefined ||
                        valor === null
                    ) {

                        elemento.textContent = '—';

                        if (estado) {

                            estado.textContent =
                                'Sin información';

                            estado.className =
                                'stat-status error';
                        }

                        return;
                    }

                    if (indicador.startsWith('ingresos_')) {

                        elemento.textContent =
                            formatoMoneda.format(valor);

                    } else {

                        elemento.textContent =
                            formatoNumero.format(valor);
                    }

                    if (estado) {

                        estado.textContent =
                            'Datos actualizados';

                        estado.className =
                            'stat-status updated';
                    }
                });

            renderChart(datos.estadisticas);

            actualizarEstadoMySQL(
                'success',
                'Conectada'
            );

        } catch (error) {

            console.error(
                'Error en estadísticas KOVA:',
                error
            );

            document.querySelectorAll('[data-stat]')
                .forEach(elemento => {

                    const estado = document.getElementById(
                        'status-' + elemento.dataset.stat
                    );

                    if (estado) {

                        estado.textContent =
                            'No se pudo actualizar';

                        estado.className =
                            'stat-status error';
                    }
                });

            actualizarEstadoMySQL(
                'error',
                'No disponible'
            );

        } finally {

            consultandoEstadisticas = false;
        }
    }

    /* =========================================
       INICIALIZACIÓN DEL PANEL
       ========================================= */

    window.addEventListener(
        'hashchange',
        restoreSection
    );

    closeMenu();
    restoreSection();

    cargarEstadisticas();

    // Actualizar estadísticas cada 30 segundos.

    setInterval(() => {

        if (!document.hidden) {
            cargarEstadisticas();
        }

    }, 30000);

    // Actualizar al regresar a la pestaña.

    document.addEventListener(
        'visibilitychange',
        () => {

            if (!document.hidden) {
                cargarEstadisticas();
            }
        }
    );

});


/* =========================================
   KOVA - GESTIÓN INTEGRAL DE MÓDULOS
   TARJETAS, TABLAS Y EDICIÓN
   ========================================= */

document.addEventListener('DOMContentLoaded', () => {

    'use strict';

    const csrf = document.querySelector(
        '[name="csrf_token"]'
    ).value;

    const dialog = document.getElementById('recordDialog');
    const form = document.getElementById('recordForm');
    const fields = document.getElementById('recordFields');
    const message = document.getElementById('recordMessage');
    const save = document.getElementById('recordSave');

    let submit = null;


    /* =========================================
       KOVA - ACCIONES ADMINISTRATIVAS
       ========================================= */

    const adminActions = {

        usuarios: {
            campo: 'estado_cuenta',
            acciones: [
                'reactivar',
                'suspender',
                'bloquear',
                'eliminar'
            ]
        },

        vendedores: {
            campo: 'estado_cuenta',
            acciones: [
                'reactivar',
                'suspender',
                'bloquear',
                'eliminar'
            ]
        },

        prestadores: {
            campo: 'estado_cuenta',
            acciones: [
                'reactivar',
                'suspender',
                'bloquear',
                'eliminar'
            ]
        },

        mascotas: {
            campo: 'estado_registro',
            acciones: [
                'reactivar',
                'suspender',
                'bloquear',
                'eliminar'
            ]
        },

        productos: {
            campo: 'estado_publicacion',
            acciones: [
                'reactivar',
                'despublicar',
                'eliminar'
            ]
        },

        servicios: {
            campo: 'estado_publicacion',
            acciones: [
                'reactivar',
                'despublicar',
                'eliminar'
            ]
        }
    };

    const actionInfo = {

        reactivar: {
            titulo: 'Activar',
            estado: 'activo',
            icono: 'fa-circle-check',
            clase: 'action-activate',
            descripcion:
                'Restablecer la disponibilidad y los permisos del registro.'
        },

        suspender: {
            titulo: 'Suspender',
            estado: 'suspendido',
            icono: 'fa-circle-pause',
            clase: 'action-suspend',
            descripcion:
                'Permitir consultas, pero impedir nuevas operaciones.'
        },

        bloquear: {
            titulo: 'Bloquear',
            estado: 'bloqueado',
            icono: 'fa-lock',
            clase: 'action-block',
            descripcion:
                'Restringir el acceso del usuario a KOVA.'
        },

        eliminar: {
            titulo: 'Eliminar',
            estado: 'eliminado',
            icono: 'fa-trash',
            clase: 'action-delete',
            descripcion:
                'Dar de baja el registro sin eliminar físicamente sus datos.'
        },

        despublicar: {
            titulo: 'Despublicar',
            estado: 'despublicado',
            icono: 'fa-eye-slash',
            clase: 'action-suspend',
            descripcion:
                'Retirar temporalmente la publicación del catálogo.'
        }
    };

    /* =========================================
       ENVIAR ACCIÓN AL SERVIDOR
       ========================================= */

    async function executeAdminAction(
        modulo,
        id,
        accion,
        motivo
    ) {

        const response = await fetch(

            '/api/admin/acciones/' +
            encodeURIComponent(modulo) +
            '/' +
            encodeURIComponent(id),

            {
                method: 'POST',
                credentials: 'same-origin',
                cache: 'no-store',

                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'X-CSRF-Token': csrf
                },

                body: JSON.stringify({
                    accion,
                    motivo
                })
            }
        );

        if (
            response.redirected ||
            response.status === 401
        ) {

            window.location.href = '/login';

            throw new Error(
                'La sesión ha finalizado.'
            );
        }

        const result = await response.json()
            .catch(() => null);

        if (!response.ok || !result?.success) {

            throw new Error(

                result?.message ||

                'No fue posible ejecutar la acción.'
            );
        }

        return result;
    }

    /* =========================================
       NOTIFICACIONES CORPORATIVAS
       ========================================= */

    function adminToast(text, error = false) {

        const previous = document.querySelector(
            '.admin-action-toast'
        );

        if (previous) {
            previous.remove();
        }

        const toast = document.createElement('div');

        toast.className =
            'admin-action-toast' +
            (error ? ' toast-error' : '');

        toast.setAttribute('role', 'status');

        const icon = document.createElement('i');

        icon.className = error
            ? 'fa-solid fa-circle-exclamation'
            : 'fa-solid fa-circle-check';

        const content = document.createElement('span');

        content.textContent = text;

        toast.append(icon, content);

        document.body.append(toast);

        setTimeout(() => {
            toast.remove();
        }, 5000);
    }

    /* =========================================
       VENTANA DE GESTIÓN ADMINISTRATIVA
       ========================================= */

    function openAdminActions(
        modulo,
        record,
        pk,
        reload
    ) {

        const config = adminActions[modulo];

        if (!config) return;

        fields.replaceChildren();

        message.textContent = '';

        save.hidden = false;
        save.disabled = true;

        save.textContent = 'Confirmar acción';

        submit = null;

        document.getElementById(
            'recordTitle'
        ).textContent = 'Gestión administrativa';

        const currentState = String(
            record[config.campo] ?? ''
        ).trim().toLowerCase();

        const recordName =

            record.nombre_completo ||

            record.nombre_mascota ||

            record.nombre_producto ||

            record.nombre_servicio ||

            record.tipo_servicio ||

            'Registro ' + record[pk];

        /* INFORMACIÓN DEL REGISTRO */

        const summary = node(
            'div',
            null,
            'admin-action-summary'
        );

        summary.append(

            node('h3', recordName),

            node(
                'small',
                'Identificador: ' + record[pk]
            ),

            badge(
                currentState || 'Estado no disponible'
            )
        );

        fields.append(summary);

        /* VALIDAR DISPONIBILIDAD DEL ESTADO */

        if (!currentState) {

            message.textContent =
                'No se pudo determinar el estado actual del registro.';

            save.hidden = true;

            dialog.showModal();

            return;
        }

        /* LISTADO DE ACCIONES */

        fields.append(

            node(
                'h3',
                'Selecciona una acción',
                'admin-action-heading'
            )
        );

        const actionList = node(
            'div',
            null,
            'admin-action-list'
        );

        let selectedAction = null;

        const availableActions = config.acciones;

        for (const action of availableActions) {

            const info = actionInfo[action];

            const button = node(
                'button',
                null,
                'admin-action-option ' + info.clase
            );

            button.type = 'button';

            button.disabled =

                actionInfo[action].estado === currentState ||

                (
                    currentState === 'eliminado' &&
                    action !== 'reactivar'
                );

            if (button.disabled) {

                button.title =
                    'Esta acción no está disponible para el estado actual.';
            }

            button.setAttribute(
                'aria-pressed',
                'false'
            );

            const icon = node('i');

            icon.className =
                'fa-solid ' + info.icono;

            const description = node(
                'div',
                null,
                'admin-action-description'
            );

            description.append(

                node('strong', info.titulo),

                node(
                    'small',

                    modulo === 'mascotas' && action === 'bloquear'

                        ? 'Restringir el acceso a las funciones de esta mascota.'

                        : info.descripcion
                )
            );

            button.append(icon, description);

            button.onclick = () => {

                selectedAction = action;

                actionList.querySelectorAll('button')
                    .forEach(item => {

                        item.classList.remove('selected');

                        item.setAttribute(
                            'aria-pressed',
                            'false'
                        );
                    });

                button.classList.add('selected');

                button.setAttribute(
                    'aria-pressed',
                    'true'
                );

                confirmation.checked = false;

                warning.textContent =

                    'El estado cambiará de "' +

                    currentState +

                    '" a "' +

                    info.estado +

                    '".';

                message.textContent = '';

                validate();
            };

            actionList.append(button);
        }

        fields.append(actionList);

        /* MOTIVO OBLIGATORIO */

        const reasonGroup = node(
            'label',
            'Motivo de la acción',
            'admin-reason-group'
        );

        const reason = node('textarea');

        reason.placeholder =
            'Describe el motivo de la decisión administrativa...';

        reason.minLength = 5;
        reason.maxLength = 500;
        reason.rows = 4;
        reason.required = true;

        const counter = node(
            'small',
            '0 / 500 caracteres',
            'admin-reason-counter'
        );

        reasonGroup.append(reason, counter);

        fields.append(reasonGroup);

        /* ADVERTENCIA Y CONFIRMACIÓN */

        const warning = node(
            'div',
            'Selecciona una acción administrativa.',
            'admin-action-warning'
        );

        fields.append(warning);

        const confirmGroup = node(
            'label',
            null,
            'admin-confirm-group'
        );

        const confirmation = node('input');

        confirmation.type = 'checkbox';

        confirmGroup.append(

            confirmation,

            node(
                'span',
                'Confirmo que deseo realizar esta acción.'
            )
        );

        fields.append(confirmGroup);

        function validate() {

            const length = reason.value.trim().length;

            counter.textContent =
                reason.value.length +
                ' / 500 caracteres';

            save.disabled = !(

                selectedAction &&

                length >= 5 &&

                length <= 500 &&

                confirmation.checked
            );
        }

        reason.oninput = () => {

            confirmation.checked = false;

            validate();
        };

        confirmation.onchange = validate;

        /* EJECUTAR Y ACTUALIZAR */

        submit = async () => {

            if (
                !selectedAction ||
                !confirmation.checked ||
                reason.value.trim().length < 5
            ) {

                throw new Error(
                    'Completa el motivo y confirma la acción.'
                );
            }

            const result = await executeAdminAction(

                modulo,

                record[pk],

                selectedAction,

                reason.value.trim()
            );

            adminToast(
                result.message ||
                'Acción realizada correctamente.'
            );

            await reload();
        };

        dialog.showModal();
    }


    /* =========================================
       FUNCIONES AUXILIARES
       ========================================= */

    const label = key =>
        key.replaceAll('_', ' ')
            .replace(/^./, s => s.toUpperCase());

    const node = (tag, text, cls) => {

        const element = document.createElement(tag);

        if (text != null) {
            element.textContent = String(text);
        }

        if (cls) {
            element.className = cls;
        }

        return element;
    };

    /* =========================================
       PROTECCIÓN DE CAMPOS SENSIBLES
       ========================================= */

    const sensitive = key =>
        /contrasena|password|secret|token|hash/i.test(key);

    const statusKey = key =>
    /^(estado(_cuenta|_pago|_registro|_publicacion|_pedido)?|activo|estatus)$/i.test(key);

    const pictureKey = key =>
        /foto|imagen|avatar/i.test(key);

    const display = value =>

        value == null || value === ''
            ? '—'
            : typeof value === 'object'
                ? JSON.stringify(value)
                : String(value);

    /* =========================================
       FOTOGRAFÍAS DE LOS REGISTROS
       ========================================= */

    
    
    function photo(record, keys) {

        for (const key of keys.filter(pictureKey)) {

            if (typeof record[key] !== 'string') {
                continue;
            }

            const value = record[key].trim();

            if (!value) continue;

            /* IMÁGENES BASE64 CON ENCABEZADO */

            if (
                /^data:image\/(jpeg|jpg|png|webp|gif);base64,[A-Za-z0-9+/=\s]+$/i.test(value)
            ) {

                return value;
            }

            /* IMÁGENES BASE64 SIN ENCABEZADO */

            const base64 = value.replace(/\s/g, '');

            if (
                base64.length > 100 &&
                /^[A-Za-z0-9+/]+={0,2}$/.test(base64)
            ) {

                let mime = null;

                if (base64.startsWith('/9j/')) {
                    mime = 'image/jpeg';
                }

                else if (base64.startsWith('iVBORw0KGgo')) {
                    mime = 'image/png';
                }

                else if (base64.startsWith('UklGR')) {
                    mime = 'image/webp';
                }

                else if (base64.startsWith('R0lGOD')) {
                    mime = 'image/gif';
                }

                if (mime) {

                    return 'data:' +
                        mime +
                        ';base64,' +
                        base64;
                }
            }

            /* IMÁGENES ALMACENADAS EN STATIC */

            try {

                const url = new URL(
                    value,
                    location.origin
                );

                if (
                    url.origin === location.origin &&
                    /^\/static\/(uploads|img)\//.test(
                        url.pathname
                    )
                ) {

                    return url.href;
                }

            } catch {
                // Ignorar imágenes no válidas.
            }
        }

        return null;
    }




    /* =========================================
       INDICADORES DE ESTADO
       ========================================= */

    function badge(value) {

        const state = String(value).toLowerCase();

        const color =
            /^(activo|pagado|true|1)$/.test(state)
                ? 'success'
                : /^(suspendido|bloqueado|cancelado|inactivo|false|0)$/.test(state)
                    ? 'error'
                    : 'pending';

        return node(
            'span',
            display(value),
            'status-badge ' + color
        );
    }

    /* =========================================
       COMUNICACIÓN CON EL BACKEND
       ========================================= */

    async function request(section, options = {}) {

        const response = await fetch(
            '/api/admin/modulos/' + section,
            {
                credentials: 'same-origin',
                cache: 'no-store',
                ...options
            }
        );

        if (
            response.redirected ||
            response.status === 401
        ) {

            location.href = '/login';

            throw Error('Sesión finalizada.');
        }

        const result = await response.json()
            .catch(() => null);

        if (!response.ok || !result?.success) {

            throw Error(
                result?.message ||
                'No fue posible completar la consulta.'
            );
        }

        return result;
    }

    /* =========================================
       CONTROL DE VENTANAS MODALES
       ========================================= */

    for (const id of ['recordClose', 'recordCancel']) {

        document.getElementById(id).onclick = () => {

            if (form.dataset.saving !== 'true') {
                dialog.close();
            }
        };
    }

    dialog.addEventListener('cancel', event => {

        if (form.dataset.saving === 'true') {
            event.preventDefault();
        }
    });

        form.onsubmit = async event => {

        event.preventDefault();

        if (!submit || save.disabled) return;

        save.disabled = true;

        form.dataset.saving = 'true';

        try {

            await submit();

            dialog.close();

        } catch (error) {

            message.textContent = error.message;

        } finally {

            form.dataset.saving = 'false';

            save.disabled = false;
        }
    };

    /* =========================================
       INICIALIZACIÓN DE TODOS LOS MÓDULOS
       ========================================= */

    for (
        const section of document.querySelectorAll(
            '.admin-section'
        )
    ) {

        const table = section.querySelector(
            '.admin-table'
        );

        if (!table) continue;

        const grid = section.querySelector(
            '.record-grid'
        );

        const wrap = section.querySelector(
            '.admin-table-wrap'
        );

        const status = section.querySelector(
            '.module-status'
        );

        const search = section.querySelector(
            '.module-search'
        );

        const filter = section.querySelector(
            '.module-filter'
        );

        const prev = section.querySelector(
            '.module-prev'
        );

        const next = section.querySelector(
            '.module-next'
        );

        const toggle = section.querySelector(
            '.view-toggle'
        );

        let data = null;
        let page = 0;
        let tableMode = false;
        let loading = false;

        const size = 10;

        const keys = () =>
            data.columns.filter(
                key => !sensitive(key)
            );

        /* =========================================
           VENTANA DE DETALLES Y EDICIÓN
           ========================================= */

        function open(record, edit = false) {

            fields.replaceChildren();

            message.textContent = '';

            save.hidden = !edit;

            submit = null;

            document.getElementById(
                'recordTitle'
            ).textContent = edit
                ? 'Editar registro'
                : 'Detalles del registro';

            const inputs = [];

            const visibleFields = edit
                ? data.editable.filter(
                    key => !sensitive(key)
                )
                : keys();

            for (const key of visibleFields) {

                const group = node(
                    'label',
                    label(key),
                    'record-field'
                );

                if (edit) {

                    const input = node('input');

                    input.value = record[key] ?? '';

                    group.append(input);

                    inputs.push([key, input]);

                
                } else {

                    if (pictureKey(key)) {

                        const imageUrl = photo(
                            record,
                            [key]
                        );

                        if (imageUrl) {

                            const image = node('img');

                            image.src = imageUrl;

                            image.alt = 'Fotografía del registro';

                            image.className =
                                'admin-detail-image';

                            image.onerror = () => {

                                image.replaceWith(

                                    node(
                                        'span',
                                        'Imagen no disponible'
                                    )
                                );
                            };

                            group.append(image);

                        } else {

                            group.append(

                                node(
                                    'span',
                                    'Sin fotografía disponible'
                                )
                            );
                        }

                    } else {

                        group.append(

                            node(
                                'span',
                                display(record[key])
                            )
                        );
                    }
                }


                fields.append(group);
            }

            /* =========================================
               GUARDAR CAMBIOS ADMINISTRATIVOS
               ========================================= */

            if (edit) {

                submit = async () => {

                    const changes = {};

                    for (const [key, input] of inputs) {

                        if (
                            input.value !==
                            String(record[key] ?? '')
                        ) {

                            changes[key] = input.value;
                        }
                    }

                    if (!Object.keys(changes).length) {
                        return;
                    }

                    await request(
                        section.id,
                        {
                            method: 'PATCH',

                            headers: {

                                'Content-Type':
                                    'application/json',

                                'X-CSRF-Token':
                                    csrf
                            },

                            body: JSON.stringify({

                                id: record[data.pk],

                                changes
                            })
                        }
                    );

                    await load();
                };
            }

            dialog.showModal();
        }

        
        function actions(record) {

            const container = node(
                'div',
                null,
                'record-actions'
            );

            /* BOTÓN DETALLES */

            const details = node(
                'button',
                'Detalles',
                'view-toggle'
            );

            details.type = 'button';

            details.onclick = () => {

                save.textContent = 'Guardar cambios';
                save.disabled = false;

                open(record);
            };

            container.append(details);

            /* BOTÓN DE GESTIÓN ADMINISTRATIVA */

            if (adminActions[section.id]) {

                const edit = node(
                    'button',
                    'Editar',
                    'primary-button'
                );

                edit.type = 'button';

                edit.onclick = () => {

                    openAdminActions(

                        section.id,

                        record,

                        data.pk,

                        load
                    );
                };

                container.append(edit);
            }

            /* CONFIGURACIÓN GENERAL */

            else if (

                section.id === 'configuracion' &&

                data.editable.some(
                    key => !sensitive(key)
                )
            ) {

                const edit = node(
                    'button',
                    'Editar',
                    'primary-button'
                );

                edit.type = 'button';

                edit.onclick = () => {

                    save.textContent = 'Guardar cambios';

                    save.disabled = false;

                    open(record, true);
                };

                container.append(edit);
            }

            return container;
        }


        /* =========================================
           MOSTRAR REGISTROS
           ========================================= */

        function draw() {

            if (!data) return;

            const query = search.value
                .toLowerCase()
                .trim();

            const rows = data.rows.filter(record =>

                keys().some(key =>

                    display(record[key])
                        .toLowerCase()
                        .includes(query)

                ) && (

                    !filter.value ||

                    keys().some(key =>

                        statusKey(key) &&

                        String(record[key]) === filter.value
                    )
                )
            );

            const pages = Math.max(
                1,
                Math.ceil(rows.length / size)
            );

            page = Math.max(
                0,
                Math.min(page, pages - 1)
            );

            grid.replaceChildren();

            table.replaceChildren();

            /* =========================================
               ENCABEZADOS DE LA TABLA
               ========================================= */

            const head = table.createTHead().insertRow();

            for (const key of keys()) {

                head.append(
                    node('th', label(key))
                );
            }

            head.append(
                node('th', 'Acciones')
            );

            const body = table.createTBody();

            /* =========================================
               CONSTRUIR TABLAS Y TARJETAS
               ========================================= */

            for (
                const record of rows.slice(
                    page * size,
                    (page + 1) * size
                )
            ) {

                /* VISTA DE TABLA */

                const tr = body.insertRow();

                for (const key of keys()) {

                    const td = tr.insertCell();


                    if (pictureKey(key)) {

                        const imageUrl = photo(
                            record,
                            [key]
                        );

                        if (imageUrl) {

                            const image = node('img');

                            image.src = imageUrl;

                            image.alt = 'Fotografía';

                            image.className =
                                'admin-table-image';

                            image.loading = 'lazy';

                            image.onerror = () => {

                                image.replaceWith(

                                    node(
                                        'span',
                                        'Sin imagen'
                                    )
                                );
                            };

                            td.append(image);

                        } else {

                            td.textContent = 'Sin imagen';
                        }

                        continue;
                    }


                    td.append(

                        statusKey(key)

                            ? badge(record[key])

                            : node(
                                'span',
                                display(record[key])
                            )
                    );
                }

                tr.insertCell().append(
                    actions(record)
                );

                /* VISTA DE TARJETAS */

                const card = node(
                    'article',
                    null,
                    'record-card'
                );

                const top = node(
                    'div',
                    null,
                    'record-top'
                );

                const avatar = node(
                    'div',
                    null,
                    'record-avatar'
                );

                const url = photo(
                    record,
                    keys()
                );

                /* ICONO PREDETERMINADO */

                const fallback = () => {

                    avatar.replaceChildren();

                    const icon = section.querySelector(
                        '.module-icon i'
                    );

                    avatar.append(

                        icon

                            ? icon.cloneNode(true)

                            : node('span', 'K')
                    );
                };

                fallback();

                /* MOSTRAR FOTOGRAFÍA */

                if (url) {

                    const image = node('img');

                    image.alt = 'Imagen del registro';

                    image.loading = 'lazy';

                    image.onerror = fallback;

                    image.src = url;

                    avatar.replaceChildren(image);
                }

                /* TÍTULO DE LA TARJETA */

                const titleKey = [

                    'nombre_completo',
                    'nombre_mascota',
                    'nombre_producto',
                    'nombre_servicio',
                    'nombre',
                    'titulo',
                    'plan'

                ].find(key =>

                    keys().includes(key) &&
                    record[key]
                );

                const heading = node(
                    'div',
                    null,
                    'record-heading'
                );

                heading.append(

                    node(
                        'h3',

                        titleKey

                            ? record[titleKey]

                            : 'Registro ' +
                                display(record[data.pk])
                    ),

                    node(
                        'small',

                        'ID: ' +
                        display(record[data.pk])
                    )
                );

                top.append(
                    avatar,
                    heading
                );

                card.append(top);

                /* INFORMACIÓN DEL REGISTRO */

                const info = node(
                    'dl',
                    null,
                    'record-info'
                );

                const cardFields = keys()

                    .filter(key =>

                        key !== titleKey &&

                        key !== data.pk &&

                        !pictureKey(key)
                    )

                    .slice(0, 8);

                for (const key of cardFields) {

                    info.append(
                        node('dt', label(key))
                    );

                    const dd = node('dd');

                    dd.append(

                        statusKey(key)

                            ? badge(record[key])

                            : node(
                                'span',
                                display(record[key])
                            )
                    );

                    info.append(dd);
                }

                card.append(
                    info,
                    actions(record)
                );

                grid.append(card);
            }

            /* =========================================
               ESTADO SIN REGISTROS
               ========================================= */

            if (!rows.length) {

                grid.append(

                    node(
                        'p',

                        'No hay registros que coincidan.',

                        'record-empty'
                    )
                );
            }

            /* =========================================
               CONTADOR Y PAGINACIÓN
               ========================================= */

            status.textContent =
                rows.length + ' registros';

            section.querySelector(
                '.module-page'
            ).textContent =

                (page + 1) +
                ' / ' +
                pages;

            prev.disabled = page === 0;

            next.disabled = page >= pages - 1;
        }

        /* =========================================
           CONSULTAR INFORMACIÓN DESDE MYSQL
           ========================================= */

        async function load() {

            if (loading) return;

            loading = true;

            status.textContent = 'Consultando…';

            try {

                const result = await request(
                    section.id
                );

                if (
                    !Array.isArray(result.rows) ||
                    !Array.isArray(result.columns)
                ) {

                    throw Error(
                        'Formato de registros incorrecto.'
                    );
                }

                data = {

                    ...result,

                    editable:
                        Array.isArray(result.editable)

                            ? result.editable

                            : []
                };

                /* =========================================
                   FILTROS DINÁMICOS DE ESTADO
                   ========================================= */

                const selected = filter.value;

                filter.replaceChildren(

                    new Option(
                        'Todos los estados',
                        ''
                    )
                );

                const values = new Set();

                for (const record of data.rows) {

                    for (
                        const key of keys().filter(statusKey)
                    ) {

                        if (
                            record[key] != null &&
                            record[key] !== ''
                        ) {

                            values.add(
                                String(record[key])
                            );
                        }
                    }
                }

                for (const value of values) {

                    filter.add(
                        new Option(value, value)
                    );
                }

                if (values.has(selected)) {

                    filter.value = selected;
                }

                filter.hidden = !values.size;

                draw();

            } catch (error) {

                data = null;

                grid.replaceChildren();

                table.replaceChildren();

                status.textContent = error.message;

            } finally {

                loading = false;
            }
        }

        /* =========================================
           BUSCADOR Y FILTROS
           ========================================= */

        search.oninput = filter.onchange = () => {

            page = 0;

            draw();
        };

        /* =========================================
           PAGINACIÓN
           ========================================= */

        prev.onclick = () => {

            page--;

            draw();
        };

        next.onclick = () => {

            page++;

            draw();
        };

        /* =========================================
           ACTUALIZAR REGISTROS
           ========================================= */

        section.querySelector(
            '.module-refresh'
        ).onclick = load;

        /* =========================================
           CAMBIAR ENTRE TARJETAS Y TABLA
           ========================================= */

        toggle.onclick = () => {

            tableMode = !tableMode;

            grid.hidden = tableMode;

            wrap.hidden = !tableMode;

            toggle.textContent = tableMode

                ? 'Ver tarjetas'

                : 'Ver tabla';

            toggle.setAttribute(

                'aria-pressed',

                String(tableMode)
            );
        };

        /* =========================================
           DETECTAR CAMBIOS DE MÓDULO
           ========================================= */

        new MutationObserver(() => {

            if (!section.hidden) {

                load();
            }

        }).observe(

            section,

            {

                attributes: true,

                attributeFilter: ['hidden']
            }
        );

        /* =========================================
           CARGA INICIAL DEL MÓDULO
           ========================================= */

        if (!section.hidden) {

            load();
        }
    }

});

/* =========================================
   FIN DEL ARCHIVO ADMIN_DASHBOARD.JS
   ========================================= */
