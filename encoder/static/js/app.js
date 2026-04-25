const statusEl = document.getElementById("status");
const estadoMotor = document.getElementById("estadoMotor");
const comandoActual = document.getElementById("comandoActual");
const vueltasEl = document.getElementById("vueltas");
const respuestaEl = document.getElementById("respuesta");

const btnGiro1 = document.getElementById("btnGiro1");
const btnParar = document.getElementById("btnParar");
const btnGiro2 = document.getElementById("btnGiro2");
const btnReset = document.getElementById("btnReset");

function setStatus(texto) {
  if (statusEl) {
    statusEl.textContent = texto;
  }
}

function setEstadoMotor(comando) {
  if (!estadoMotor || !comandoActual) return;

  comandoActual.textContent = comando;

  if (comando === "1") {
    estadoMotor.textContent = "Girando lado 1";
  } else if (comando === "0") {
    estadoMotor.textContent = "Detenido";
  } else if (comando === "2") {
    estadoMotor.textContent = "Girando lado 2";
  } else if (comando === "R") {
    estadoMotor.textContent = "Reset aplicado";
  }
}

function extraerVueltas(texto) {
  if (!texto || !vueltasEl) return;

  const match = texto.match(/Vueltas:\s*(-?\d+(\.\d+)?)/i);

  if (match) {
    vueltasEl.textContent = match[1];
  }

  if (texto.includes("Vueltas reiniciadas") || texto.includes("reiniciadas")) {
    vueltasEl.textContent = "0.00";
  }
}

async function enviarComando(comando) {
  setStatus("Enviando...");

  if (respuestaEl) {
    respuestaEl.textContent = "Enviando comando: " + comando;
  }

  try {
    const res = await fetch("/api/motor", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ cmd: comando })
    });

    if (res.status === 401) {
      window.location.href = "/login";
      return;
    }

    const data = await res.json();

    if (data.ok) {
      setStatus("OK");
      setEstadoMotor(comando);

      const respuesta = data.resp || "Comando enviado correctamente";

      if (respuestaEl) {
        respuestaEl.textContent =
          "Comando: " + comando + "\n" +
          "Accion: " + (data.accion || "Sin descripcion") + "\n" +
          "Respuesta: " + respuesta;
      }

      extraerVueltas(respuesta);
    } else {
      setStatus("Error");

      if (respuestaEl) {
        respuestaEl.textContent =
          "Error: " + (data.error || data.resp || "desconocido");
      }
    }
  } catch (e) {
    setStatus("Error de conexion");

    if (respuestaEl) {
      respuestaEl.textContent = "Error de comunicacion: " + e;
    }
  }
}

if (btnGiro1) {
  btnGiro1.addEventListener("click", () => {
    enviarComando("1");
  });
}

if (btnParar) {
  btnParar.addEventListener("click", () => {
    enviarComando("0");
  });
}

if (btnGiro2) {
  btnGiro2.addEventListener("click", () => {
    enviarComando("2");
  });
}

if (btnReset) {
  btnReset.addEventListener("click", () => {
    enviarComando("R");
  });
}

// Estado inicial de la interfaz
setStatus("Listo");
