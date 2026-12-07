
document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("adminLoginForm");
    const correo = document.getElementById("correo");
    const contrasena = document.getElementById("contrasena");
    const csrfToken = document.getElementById("csrfToken");
    const togglePassword = document.getElementById("togglePassword");
    const loginButton = document.getElementById("loginButton");
    const buttonText = document.getElementById("buttonText");
    const loginMessage = document.getElementById("loginMessage");

    let enviando = false;

    // MOSTRAR U OCULTAR CONTRASEÑA

    togglePassword.addEventListener("click", function () {

        const mostrar = contrasena.type === "password";

        contrasena.type = mostrar ? "text" : "password";

        const icon = togglePassword.querySelector("i");

        icon.classList.toggle("fa-eye", !mostrar);
        icon.classList.toggle("fa-eye-slash", mostrar);

        togglePassword.setAttribute(
            "aria-label",
            mostrar ? "Ocultar contraseña" : "Mostrar contraseña"
        );

        togglePassword.setAttribute(
            "aria-pressed",
            String(mostrar)
        );

    });

    // MOSTRAR MENSAJES

    function mostrarMensaje(mensaje, tipo) {

        loginMessage.textContent = mensaje;
        loginMessage.className = "login-message " + tipo;
        loginMessage.hidden = false;

    }

    function ocultarMensaje() {

        loginMessage.hidden = true;
        loginMessage.textContent = "";

    }

    // ESTADO DEL BOTÓN

    function establecerCarga(cargando) {

        enviando = cargando;
        loginButton.disabled = cargando;

        const icon = loginButton.querySelector("i");

        if (cargando) {

            buttonText.textContent = "Verificando credenciales...";

            icon.className =
                "fa-solid fa-spinner fa-spin";

        } else {

            buttonText.textContent = "Iniciar sesión";

            icon.className =
                "fa-solid fa-right-to-bracket";

        }

    }

    // INICIO DE SESIÓN

    form.addEventListener("submit", async function (event) {

        event.preventDefault();

        if (enviando) {
            return;
        }

        ocultarMensaje();

        const email = correo.value.trim().toLowerCase();
        const password = contrasena.value;

        if (!email || !password) {

            mostrarMensaje(
                "Ingresa tu correo electrónico y contraseña.",
                "error"
            );

            return;

        }

        establecerCarga(true);

        let accesoAutorizado = false;

        try {

            const respuesta = await fetch("/admin/login", {

                method: "POST",

                credentials: "same-origin",

                cache: "no-store",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    correo: email,

                    contrasena: password,

                    csrf_token: csrfToken.value

                })

            });

            const resultado = await respuesta.json();

            if (respuesta.ok && resultado.success === true) {

                accesoAutorizado = true;

                mostrarMensaje(
                    "Acceso autorizado. Abriendo panel administrativo...",
                    "success"
                );

                contrasena.value = "";

                window.location.replace("/admin");

            } else {

                mostrarMensaje(
                    resultado.message ||
                    "No fue posible iniciar sesión.",
                    "error"
                );

                contrasena.value = "";
                contrasena.focus();

            }

        } catch (error) {

            mostrarMensaje(
                "No fue posible conectar con el servidor. Inténtalo nuevamente.",
                "error"
            );

        } finally {

            if (!accesoAutorizado) {
                establecerCarga(false);
            }

        }

    });

});
