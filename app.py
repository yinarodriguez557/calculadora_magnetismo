import math
import os
from flask import Flask, render_template, request

app = Flask(__name__)
MU_0 = 4 * math.pi * 1e-7  # T·m/A


def parse_float(form, name, label):
    raw = form.get(name, "").strip()
    if raw == "":
        raise ValueError(f"Falta ingresar el valor de {label}.")
    try:
        return float(raw)
    except ValueError:
        raise ValueError(f"El valor de {label} no es un número válido.")


@app.route("/", methods=["GET", "POST"])
def index():
    resultado = None
    detalle = None
    error = None

    tema = request.form.get("tema", "lorentz_magnitud")
    incognita = request.form.get("incognita", "F")
    valores = request.form.to_dict()

    if request.method == "POST":
        try:
            # --- 1. FUERZA DE LORENTZ (MAGNITUD: F = |q| * v * B * sin(theta)) ---
            if tema == "lorentz_magnitud":
                if incognita == "F":
                    q = parse_float(request.form, "q", "carga q (C)")
                    v = parse_float(request.form, "v", "velocidad v (m/s)")
                    B = parse_float(request.form, "B", "campo B (T)")
                    ang = parse_float(request.form, "ang", "ángulo θ (°)")
                    val = abs(q) * v * B * math.sin(math.radians(ang))
                    resultado = f"F = {val:.4e} N"
                    detalle = f"F = |{q}| · {v} · {B} · sin({ang}°)"

                elif incognita == "q":
                    F = parse_float(request.form, "F", "fuerza F (N)")
                    v = parse_float(request.form, "v", "velocidad v (m/s)")
                    B = parse_float(request.form, "B", "campo B (T)")
                    ang = parse_float(request.form, "ang", "ángulo θ (°)")
                    denom = v * B * math.sin(math.radians(ang))
                    if denom == 0:
                        raise ValueError("v · B · sin(θ) no puede ser 0 para despejar |q|.")
                    val = abs(F) / abs(denom)
                    resultado = f"|q| = {val:.4e} C"
                    detalle = f"|q| = |{F}| / ({v} · {B} · sin({ang}°))"

                elif incognita == "v":
                    F = parse_float(request.form, "F", "fuerza F (N)")
                    q = parse_float(request.form, "q", "carga q (C)")
                    B = parse_float(request.form, "B", "campo B (T)")
                    ang = parse_float(request.form, "ang", "ángulo θ (°)")
                    denom = abs(q) * B * math.sin(math.radians(ang))
                    if denom == 0:
                        raise ValueError("|q| · B · sin(θ) no puede ser 0 para despejar v.")
                    val = abs(F) / abs(denom)
                    resultado = f"v = {val:.4e} m/s"
                    detalle = f"v = |{F}| / (|{q}| · {B} · sin({ang}°))"

                elif incognita == "B":
                    F = parse_float(request.form, "F", "fuerza F (N)")
                    q = parse_float(request.form, "q", "carga q (C)")
                    v = parse_float(request.form, "v", "velocidad v (m/s)")
                    ang = parse_float(request.form, "ang", "ángulo θ (°)")
                    denom = abs(q) * v * math.sin(math.radians(ang))
                    if denom == 0:
                        raise ValueError("|q| · v · sin(θ) no puede ser 0 para despejar B.")
                    val = abs(F) / abs(denom)
                    resultado = f"B = {val:.4e} T"
                    detalle = f"B = |{F}| / (|{q}| · {v} · sin({ang}°))"

                elif incognita == "ang":
                    F = parse_float(request.form, "F", "fuerza F (N)")
                    q = parse_float(request.form, "q", "carga q (C)")
                    v = parse_float(request.form, "v", "velocidad v (m/s)")
                    B = parse_float(request.form, "B", "campo B (T)")
                    denom = abs(q) * v * B
                    if denom == 0:
                        raise ValueError("|q| · v · B no puede ser 0 para despejar θ.")
                    seno = abs(F) / denom
                    if seno > 1.0 + 1e-12:
                        raise ValueError("El valor de sen(θ) supera 1; revisa los datos ingresados.")
                    seno = min(1.0, seno)
                    ang_deg = math.degrees(math.asin(seno))
                    resultado = f"θ = {ang_deg:.4f}° (o {180 - ang_deg:.4f}°)"
                    detalle = f"sen(θ) = |{F}| / (|{q}| · {v} · {B}) = {seno:.4f}"

            # --- 2. FUERZA DE LORENTZ VECTORIAL 3D: F = q * (v x B) ---
            elif tema == "lorentz_vector":
                q = parse_float(request.form, "q", "carga q (C)")
                vx = parse_float(request.form, "vx", "vx (m/s)")
                vy = parse_float(request.form, "vy", "vy (m/s)")
                vz = parse_float(request.form, "vz", "vz (m/s)")
                bx = parse_float(request.form, "bx", "Bx (T)")
                by = parse_float(request.form, "by", "By (T)")
                bz = parse_float(request.form, "bz", "Bz (T)")

                cx = vy * bz - vz * by
                cy = vz * bx - vx * bz
                cz = vx * by - vy * bx

                fx, fy, fz = q * cx, q * cy, q * cz
                mag_f = math.sqrt(fx**2 + fy**2 + fz**2)
                resultado = f"F = ({fx:.4e} î + {fy:.4e} ĵ + {fz:.4e} k̂) N  |  |F| = {mag_f:.4e} N"
                detalle = "F = q · (v × B)"

            #  3. BIOT-SAVART CARGA PUNTUAL: B = (mu_0 * |q| * v * sin(theta)) / (4 * pi * r^2) 
            elif tema == "biot_carga":
                if incognita == "B":
                    q = parse_float(request.form, "q", "carga q (C)")
                    v = parse_float(request.form, "v", "velocidad v (m/s)")
                    r = parse_float(request.form, "r", "distancia r (m)")
                    ang = parse_float(request.form, "ang", "ángulo θ entre v y r (°)")
                    if r <= 0:
                        raise ValueError("La distancia r debe ser mayor que 0.")
                    val = (MU_0 * abs(q) * v * math.sin(math.radians(ang))) / (4 * math.pi * r**2)
                    resultado = f"B = {val:.4e} T"
                    detalle = f"B = (μ₀ · |{q}| · {v} · sin({ang}°)) / (4π · {r}²)"

                elif incognita == "r":
                    B = parse_float(request.form, "B", "campo B (T)")
                    q = parse_float(request.form, "q", "carga q (C)")
                    v = parse_float(request.form, "v", "velocidad v (m/s)")
                    ang = parse_float(request.form, "ang", "ángulo θ (°)")
                    num = MU_0 * abs(q) * v * abs(math.sin(math.radians(ang)))
                    if B <= 0 or num == 0:
                        raise ValueError("B y el numerador deben ser mayores que 0 para despejar r.")
                    val = math.sqrt(num / (4 * math.pi * B))
                    resultado = f"r = {val:.4e} m"
                    detalle = f"r = √[ (μ₀ · |{q}| · {v} · |sin({ang}°)|) / (4π · {B}) ]"

                elif incognita == "v":
                    B = parse_float(request.form, "B", "campo B (T)")
                    q = parse_float(request.form, "q", "carga q (C)")
                    r = parse_float(request.form, "r", "distancia r (m)")
                    ang = parse_float(request.form, "ang", "ángulo θ (°)")
                    denom = abs(q) * abs(math.sin(math.radians(ang)))
                    if r <= 0 or denom == 0:
                        raise ValueError("Revisa r > 0 y |q|·|sin(θ)| > 0 para despejar v.")
                    val = (4 * math.pi * B * r**2) / (MU_0 * denom)
                    resultado = f"v = {val:.4e} m/s"
                    detalle = f"v = (4π · {B} · {r}²) / (μ₀ · |{q}| · |sin({ang}°)|)"

            #  4. ALAMBRE RECTO LARGO (BIOT-SAVART / AMPÈRE): B = (mu_0 * I) / (2 * pi * r) 
            elif tema == "alambre_largo":
                if incognita == "B":
                    I = parse_float(request.form, "I", "corriente I (A)")
                    r = parse_float(request.form, "r", "distancia r (m)")
                    if r <= 0:
                        raise ValueError("La distancia r debe ser mayor que 0.")
                    val = (MU_0 * I) / (2 * math.pi * r)
                    resultado = f"B = {val:.4e} T"
                    detalle = f"B = (μ₀ · {I}) / (2π · {r})"

                elif incognita == "I":
                    B = parse_float(request.form, "B", "campo B (T)")
                    r = parse_float(request.form, "r", "distancia r (m)")
                    if r <= 0:
                        raise ValueError("La distancia r debe ser mayor que 0.")
                    val = (2 * math.pi * r * B) / MU_0
                    resultado = f"I = {val:.4e} A"
                    detalle = f"I = (2π · {r} · {B}) / μ₀"

                elif incognita == "r":
                    B = parse_float(request.form, "B", "campo B (T)")
                    I = parse_float(request.form, "I", "corriente I (A)")
                    if B == 0:
                        raise ValueError("El campo B no puede ser 0 para despejar r.")
                    val = abs((MU_0 * I) / (2 * math.pi * B))
                    resultado = f"r = {val:.4e} m"
                    detalle = f"r = (μ₀ · |{I}|) / (2π · |{B}|)"

            # 5. ESPIRA CIRCULAR EN SU EJE: B = (mu_0 * N * I * R^2) / (2 * (R^2 + z^2)^(3/2)) 
            elif tema == "espira_eje":
                N = parse_float(request.form, "N", "número de espiras N")
                I = parse_float(request.form, "I", "corriente I (A)")
                R = parse_float(request.form, "R", "radio R (m)")
                z = parse_float(request.form, "z", "distancia axial z (m)")
                if R <= 0:
                    raise ValueError("El radio R debe ser mayor que 0.")
                if N <= 0:
                    raise ValueError("El número de espiras N debe ser mayor que 0.")
                val = (MU_0 * N * I * (R**2)) / (2 * ((R**2 + z**2) ** 1.5))
                resultado = f"B = {val:.4e} T"
                detalle = f"B = (μ₀ · {N} · {I} · {R}²) / [2 · ({R}² + {z}²)^(3/2)]"

            # --- 6. LEY DE FARADAY (FEM MEDIA): |ε| = N * |ΔΦ| / Δt ---
            elif tema == "faraday":
                if incognita == "eps":
                    N = parse_float(request.form, "N", "número de espiras N")
                    dphi = parse_float(request.form, "dphi", "cambio de flujo ΔΦ (Wb)")
                    dt = parse_float(request.form, "dt", "intervalo de tiempo Δt (s)")
                    if dt <= 0:
                        raise ValueError("Δt debe ser mayor que 0.")
                    val = N * abs(dphi) / dt
                    resultado = f"|ε| = {val:.4e} V"
                    detalle = f"|ε| = {N} · |{dphi}| / {dt}"

                elif incognita == "dphi":
                    eps = parse_float(request.form, "eps", "FEM |ε| (V)")
                    N = parse_float(request.form, "N", "número de espiras N")
                    dt = parse_float(request.form, "dt", "intervalo de tiempo Δt (s)")
                    if N <= 0:
                        raise ValueError("N debe ser mayor que 0.")
                    val = abs(eps) * dt / N
                    resultado = f"|ΔΦ| = {val:.4e} Wb"
                    detalle = f"|ΔΦ| = (|{eps}| · {dt}) / {N}"

                elif incognita == "dt":
                    eps = parse_float(request.form, "eps", "FEM |ε| (V)")
                    N = parse_float(request.form, "N", "número de espiras N")
                    dphi = parse_float(request.form, "dphi", "cambio de flujo ΔΦ (Wb)")
                    if eps == 0:
                        raise ValueError("La FEM |ε| no puede ser 0 para despejar Δt.")
                    val = (N * abs(dphi)) / abs(eps)
                    resultado = f"Δt = {val:.4e} s"
                    detalle = f"Δt = ({N} · |{dphi}|) / |{eps}|"

        except ValueError as exc:
            error = str(exc)

    return render_template(
        "index.html",
        active_page="calculadora",
        tema=tema,
        incognita=incognita,
        valores=valores,
        resultado=resultado,
        detalle=detalle,
        error=error,
    )


@app.route("/teoria")
def teoria():
    return render_template("teoria.html", active_page="teoria")


@app.route("/nosotros")
def nosotros():
    return render_template("nosotros.html", active_page="nosotros")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)