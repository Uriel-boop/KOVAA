
/* =========================================================
   KOVA ASSISTANT - CONTROL DE CONVERSACIONES
   ========================================================= */

(function () {

    "use strict";

    function iniciarKovaAssistant() {

        const assistant = document.getElementById("kova-assistant");

        if (!assistant || assistant.dataset.initialized === "true") {
            return;
        }

        assistant.dataset.initialized = "true";

        const ventana = document.getElementById("ka-window");
        const toggle = document.getElementById("ka-toggle");
        const cerrar = document.getElementById("ka-close");
        const iconChat = document.getElementById("ka-icon-chat");
        const iconClose = document.getElementById("ka-icon-close");

        const formulario = document.getElementById("ka-form");
        const input = document.getElementById("ka-input");
        const enviar = document.getElementById("ka-send");

        const mensajes = document.getElementById("ka-messages");
        const preguntas = document.getElementById("ka-questions");
        const escribiendo = document.getElementById("ka-typing");

        let procesando = false;

        /* ================================================
           ABRIR Y CERRAR CHAT
           ================================================ */

        
        function abrirChat() {

            ventana.hidden = false;
            iconChat.hidden = true;
            iconClose.hidden = false;

            toggle.setAttribute("aria-expanded", "true");
            toggle.setAttribute("aria-label", "Cerrar KOVA Assistant");

            if (!preguntas.hidden) {

                mensajes.scrollTop = 0;

            } else {

                desplazarAbajo();

            }
        }


        function cerrarChat() {

            ventana.hidden = true;
            iconChat.hidden = false;
            iconClose.hidden = true;

            toggle.setAttribute("aria-expanded", "false");
            toggle.setAttribute("aria-label", "Abrir KOVA Assistant");

            toggle.focus();
        }

        toggle.addEventListener("click", function () {

            if (ventana.hidden) {
                abrirChat();
            } else {
                cerrarChat();
            }

        });

        cerrar.addEventListener("click", cerrarChat);

        document.addEventListener("keydown", function (evento) {

            if (evento.key === "Escape" && !ventana.hidden) {
                cerrarChat();
            }

        });

        /* ================================================
           DESPLAZAMIENTO DE CONVERSACION
           ================================================ */

        function desplazarAbajo() {

            mensajes.scrollTop = mensajes.scrollHeight;

        }

        /* ================================================
           HORA DEL MENSAJE
           ================================================ */

        function obtenerHora() {

            return new Date().toLocaleTimeString("es-MX", {
                hour: "2-digit",
                minute: "2-digit"
            });

        }

        /* ================================================
           VALIDAR ENLACES INTERNOS
           ================================================ */

        const rutasPermitidas = new Set([
            "/",
            "/usuarios",
            "/perfil",
            "/galeria",
            "/mapa",
            "/catalogo",
            "/suscripciones",
            "/login",
            "/vendedor",
            "/prestador"
        ]);

        /* ================================================
           AGREGAR MENSAJES
           ================================================ */

        function agregarMensaje(texto, tipo, enlace, boton) {

            const mensaje = document.createElement("div");

            mensaje.className = tipo === "usuario"
                ? "ka-message ka-message-user"
                : "ka-message ka-message-bot";

            const contenido = document.createElement("div");

            contenido.textContent = texto;

            mensaje.appendChild(contenido);

            if (
                enlace &&
                boton &&
                rutasPermitidas.has(enlace)
            ) {

                const accion = document.createElement("a");

                accion.className = "ka-action-link";
                accion.href = enlace;
                accion.textContent = boton;

                mensaje.appendChild(accion);

            }

            const hora = document.createElement("span");

            hora.className = "ka-message-time";
            hora.textContent = obtenerHora();

            mensaje.appendChild(hora);

            mensajes.insertBefore(mensaje, escribiendo);

            desplazarAbajo();

        }

        /* ================================================
           INDICADOR DE CARGA
           ================================================ */

        function establecerCarga(estado) {

            procesando = estado;

            escribiendo.hidden = !estado;

            enviar.disabled = estado;

            preguntas.querySelectorAll("button").forEach(
                function (boton) {
                    boton.disabled = estado;
                }
            );

            desplazarAbajo();

        }

        /* ================================================
           ENVIAR MENSAJE AL BACKEND
           ================================================ */

        async function enviarMensaje(texto) {

            const mensaje = texto.trim();

            if (
                !mensaje ||
                procesando ||
                mensaje.length > 500
            ) {
                return;
            }

            agregarMensaje(mensaje, "usuario");

            preguntas.hidden = true;

            input.value = "";

            establecerCarga(true);

            const controlador = new AbortController();

            const tiempoLimite = setTimeout(function () {
                controlador.abort();
            }, 15000);

            try {

                const respuesta = await fetch(
                    "/api/assistant/chat",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        credentials: "same-origin",

                        signal: controlador.signal,

                        body: JSON.stringify({
                            mensaje: mensaje
                        })
                    }
                );

                
                const datos = await respuesta.json();

                if (!respuesta.ok || !datos.success) {

                    console.error(
                        "KOVA Assistant - Error HTTP:",
                        respuesta.status,
                        datos
                    );

                    agregarMensaje(
                        datos.respuesta ||
                        datos.message ||
                        "No fue posible procesar tu pregunta. Código: " +
                        respuesta.status,
                        "bot"
                    );

                    return;
                }

                if (typeof datos.respuesta !== "string") {

                    throw new Error(
                        "El servidor devolvió una respuesta no válida."
                    );

                }


                agregarMensaje(
                    datos.respuesta,
                    "bot",
                    datos.enlace,
                    datos.boton
                );

            } catch (error) {

                console.error("Error de KOVA Assistant:", error);

                agregarMensaje(
                    "Por el momento no puedo conectarme con el servidor. Inténtalo nuevamente en unos momentos.",
                    "bot"
                );

            } finally {

                clearTimeout(tiempoLimite);

                establecerCarga(false);

            }

        }

        /* ================================================
           FORMULARIO
           ================================================ */

        formulario.addEventListener("submit", function (evento) {

            evento.preventDefault();

            enviarMensaje(input.value);

        });

        /* ================================================
           PREGUNTAS FRECUENTES
           ================================================ */

        document.querySelectorAll(
            "#kova-assistant .ka-question"
        ).forEach(function (boton) {

            boton.addEventListener("click", function () {

                enviarMensaje(boton.dataset.question);

            });

        });

    }

    /* ====================================================
       INICIALIZACION
       ==================================================== */

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            iniciarKovaAssistant
        );

    } else {

        iniciarKovaAssistant();

    }

})();
