import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "clave-academica-normandia")

DATABASE_URL = os.environ.get("DATABASE_URL", "")


def get_conn():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


@app.route("/", methods=["GET", "POST"])
def index():
    mensaje_error = None

    if request.method == "POST":
        chip = request.form.get("chip", "").strip()
        codigo_predio = request.form.get("codigo_predio", "").strip()
        direccion = request.form.get("direccion", "").strip()
        area_terreno = request.form.get("area_terreno", "").strip()
        id_manzana = request.form.get("id_manzana", "").strip()

        try:
            area_val = float(area_terreno)
            manzana_id = int(id_manzana)
            if not chip or not codigo_predio or not direccion or area_val < 0:
                raise ValueError("Datos inválidos")

            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT id_fuente FROM fuente_informacion LIMIT 1;")
                    fuente = cur.fetchone()
                    if not fuente:
                        raise RuntimeError("No hay registro en fuente_informacion")

                    cur.execute(
                        """
                        INSERT INTO predio (chip, codigo_predio, direccion, area_terreno, id_manzana, id_fuente)
                        VALUES (%s, %s, %s, %s, %s, %s);
                        """,
                        (chip, codigo_predio, direccion, area_val, manzana_id, fuente["id_fuente"]),
                    )
                conn.commit()
            flash("Predio guardado correctamente en PostgreSQL.")
            return redirect(url_for("index", q=codigo_predio))
        except Exception as exc:
            mensaje_error = f"No se pudo guardar el predio: {exc}"

    busqueda = request.args.get("q", "").strip()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id_manzana, codigo_manzana FROM manzana ORDER BY codigo_manzana;")
            manzanas = cur.fetchall()

            if busqueda:
                patron = f"%{busqueda}%"
                cur.execute(
                    """
                    SELECT p.id_predio, p.chip, p.codigo_predio, p.direccion,
                           p.area_terreno, m.codigo_manzana
                    FROM predio p
                    JOIN manzana m ON m.id_manzana = p.id_manzana
                    WHERE p.codigo_predio ILIKE %s OR p.direccion ILIKE %s OR p.chip ILIKE %s
                    ORDER BY p.id_predio DESC
                    LIMIT 50;
                    """,
                    (patron, patron, patron),
                )
            else:
                cur.execute(
                    """
                    SELECT p.id_predio, p.chip, p.codigo_predio, p.direccion,
                           p.area_terreno, m.codigo_manzana
                    FROM predio p
                    JOIN manzana m ON m.id_manzana = p.id_manzana
                    ORDER BY p.id_predio DESC
                    LIMIT 25;
                    """
                )
            predios = cur.fetchall()

    return render_template(
        "index.html",
        manzanas=manzanas,
        predios=predios,
        busqueda=busqueda,
        mensaje_error=mensaje_error,
    )


if __name__ == "__main__":
    app.run(debug=True)
