/* =========================================
   KOVA - FUNCIONES DEL ENCABEZADO GLOBAL
========================================= */

(function () {

    function iniciarEncabezado() {

        const header = document.getElementById(
            "kova-header"
        );

        if (!header) return;

        const menu = document.getElementById(
            "kova-header-menu"
        );

        const nav = document.getElementById(
            "kova-header-nav"
        );

        if (!menu || !nav) return;

        function cerrarMenu() {
            nav.classList.remove("is-open");

            menu.setAttribute(
                "aria-expanded", "false"
            );

            menu.setAttribute(
                "aria-label", "Abrir menú"
            );

            menu.textContent = "☰";
        }

        menu.addEventListener("click", function () {

            const abierto = nav.classList.toggle(
                "is-open"
            );

            menu.setAttribute(
                "aria-expanded",
                String(abierto)
            );

            menu.setAttribute(
                "aria-label",
                abierto ? "Cerrar menú" : "Abrir menú"
            );

            menu.textContent = abierto ? "✕" : "☰";
        });

        // Identificar el módulo actual.

        const rutaActual =
            window.location.pathname.replace(/\/+$/, "")
            || "/";

        // Identificador dinámico de cada módulo.

        const etiquetasModulos = {
            "/usuarios": "EXPEDIENTE 360°",
            "/mapa": "MAPA SATELITAL IoT",
            "/galeria": "GALERÍA DE EFECTOS",
            "/catalogo": "PRODUCTOS Y SERVICIOS",
            "/suscripciones": "SUSCRIPCIONES",
            "/perfil": "MI PERFIL"
        };

        const etiqueta = document.getElementById(
            "kova-header-etiqueta"
        );

        if (etiqueta) {

            etiqueta.textContent =
                etiquetasModulos[rutaActual] || "KOVA";

        }

        nav.querySelectorAll("a").forEach(function (link) {

            const rutaEnlace =
                new URL(link.href).pathname.replace(/\/+$/, "")
                || "/";

            const activo = rutaActual === rutaEnlace;

            link.classList.toggle("active", activo);

            if (activo) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }

            link.addEventListener("click", cerrarMenu);
        });

        // Cerrar el menú al presionar fuera.

        document.addEventListener("click", function (event) {

            if (!header.contains(event.target)) {
                cerrarMenu();
            }

        });

        // Cerrar el menú con Escape.

        document.addEventListener("keydown", function (event) {

            if (
                event.key === "Escape" &&
                nav.classList.contains("is-open")
            ) {
                cerrarMenu();
                menu.focus();
            }

        });

        // Restablecer el menú al cambiar de tamaño.

        window.addEventListener("resize", function () {

            if (window.innerWidth > 900) {
                cerrarMenu();
            }

        });

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            iniciarEncabezado
        );

    } else {

        iniciarEncabezado();

    }

})();

/* =========================================
   KOVA - CIERRE DE SESIÓN GLOBAL
========================================= */

(function () {

    "use strict";

    let cierreSesionEnProceso = false;

    window.cerrarSesion = async function () {

        if (cierreSesionEnProceso) {
            return;
        }

        cierreSesionEnProceso = true;

        const botones = document.querySelectorAll(
            ".kova-header-salir, .kova-header-salir-movil"
        );

        botones.forEach(function (boton) {

            boton.disabled = true;
            boton.textContent = "Cerrando sesión...";

        });

        try {

            const respuesta = await fetch("/api/logout", {

                method: "POST",
                credentials: "same-origin",
                cache: "no-store"

            });

            const datos = await respuesta.json();

            if (
                respuesta.status !== 401 &&
                (!respuesta.ok || datos.success !== true)
            ) {

                throw new Error(
                    datos.message ||
                    "No fue posible cerrar la sesión."
                );

            }

            // Eliminar información local de autenticación.

            const clavesSesion = [
                "kova_current_user",
                "user"
            ];

            clavesSesion.forEach(function (clave) {

                localStorage.removeItem(clave);
                sessionStorage.removeItem(clave);

            });

            // Conservar las órdenes pendientes de PayPal.
            // No utilizar localStorage.clear().

            window.location.replace("/login");

        } catch (error) {

            console.error(
                "Error al cerrar sesión en KOVA:",
                error
            );

            alert(
                "No fue posible cerrar la sesión. " +
                "Por favor, inténtalo nuevamente."
            );

            botones.forEach(function (boton) {

                boton.disabled = false;
                boton.textContent = "Cerrar sesión";

            });

            cierreSesionEnProceso = false;

        }

    };

})();