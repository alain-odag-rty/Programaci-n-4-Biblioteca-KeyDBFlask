
import json

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash
)

from redis.exceptions import RedisError, ConnectionError
from config import cliente


app = Flask(__name__)

app.secret_key = "clave-biblioteca-cambiar"


class Biblioteca:

    def agregar_libro(self, titulo, autor, genero, estado):

        id_libro = cliente.incr("libro:contador")

        libro = {
            "id": id_libro,
            "titulo": titulo,
            "autor": autor,
            "genero": genero,
            "estado": estado
        }

        cliente.set(
            f"libro:{id_libro}",
            json.dumps(libro, ensure_ascii=False)
        )

    def listar_libros(self):

        libros = []

        for clave in cliente.scan_iter(match="libro:*"):

            if clave == "libro:contador":
                continue

            datos = cliente.get(clave)

            if datos is not None:
                libros.append(json.loads(datos))

        return sorted(libros, key=lambda x: int(x["id"]))

    def buscar_libros(self, termino):

        libros = self.listar_libros()
        termino = termino.lower().strip()

        resultados = []

        for libro in libros:

            if (
                termino in libro["titulo"].lower()
                or termino in libro["autor"].lower()
                or termino in libro["genero"].lower()
            ):
                resultados.append(libro)

        return resultados

    def obtener_libro(self, id_libro):

        datos = cliente.get(f"libro:{id_libro}")

        if datos is None:
            return None

        return json.loads(datos)

    def actualizar_libro(
        self, id_libro, titulo, autor, genero, estado
    ):

        clave = f"libro:{id_libro}"
        datos = cliente.get(clave)

        if datos is None:
            return False

        libro = json.loads(datos)

        libro["titulo"] = titulo
        libro["autor"] = autor
        libro["genero"] = genero
        libro["estado"] = estado

        cliente.set(
            clave,
            json.dumps(libro, ensure_ascii=False)
        )

        return True

    def eliminar_libro(self, id_libro):

        resultado = cliente.delete(f"libro:{id_libro}")

        return resultado > 0


biblioteca = Biblioteca()

#rutas

@app.route("/")
def inicio():

    termino = request.args.get("buscar", "").strip()

    try:

        if termino:
            libros = biblioteca.buscar_libros(termino)
        else:
            libros = biblioteca.listar_libros()

        return render_template(
            "index.html",
            libros=libros,
            termino=termino
        )

    except (RedisError, ValueError, KeyError) as e:

        flash(f"Error al consultar KeyDB: {e}", "danger")

        return render_template(
            "index.html",
            libros=[],
            termino=termino
        )


#agregar

@app.route("/agregar", methods=["GET", "POST"])
def agregar():

    if request.method == "POST":

        titulo = request.form.get("titulo", "").strip()
        autor = request.form.get("autor", "").strip()
        genero = request.form.get("genero", "").strip()
        estado = request.form.get("estado", "").strip()

        if not titulo or not autor or not genero:
            flash("Todos los campos son obligatorios.", "danger")
            return render_template("agregar.html")

        if estado not in ["leído", "no leído"]:
            flash("Seleccione un estado de lectura válido.", "danger")
            return render_template("agregar.html")

        try:

            libros = biblioteca.listar_libros()

            duplicado = any(
                libro["titulo"].casefold() == titulo.casefold()
                and libro["autor"].casefold() == autor.casefold()
                for libro in libros
            )

            if duplicado:
                flash("Este libro ya está registrado para ese autor.", "warning")
                return render_template("agregar.html")

            biblioteca.agregar_libro(
                titulo, autor, genero, estado
            )

            flash("Libro agregado correctamente.", "success")

            return redirect(url_for("inicio"))

        except RedisError as e:

            flash(f"No se pudo agregar el libro: {e}", "danger")

    return render_template("agregar.html")


#Actualizar

@app.route("/editar/<int:id_libro>", methods=["GET", "POST"])
def editar(id_libro):

    try:

        libro = biblioteca.obtener_libro(id_libro)

        if libro is None:
            flash("No existe un libro con ese ID.", "danger")
            return redirect(url_for("inicio"))

        if request.method == "POST":

            titulo = request.form.get("titulo", "").strip()
            autor = request.form.get("autor", "").strip()
            genero = request.form.get("genero", "").strip()
            estado = request.form.get("estado", "").strip()

            if not titulo or not autor or not genero:
                flash("Todos los campos son obligatorios.", "danger")
                return render_template("editar.html", libro=libro)

            if estado not in ["leído", "no leído"]:
                flash("Seleccione un estado válido.", "danger")
                return render_template("editar.html", libro=libro)

            biblioteca.actualizar_libro(
                id_libro, titulo, autor, genero, estado
            )

            flash("Libro actualizado correctamente.", "success")

            return redirect(url_for("inicio"))

        return render_template("editar.html", libro=libro)

    except (RedisError, ValueError, KeyError) as e:

        flash(f"Error al actualizar el libro: {e}", "danger")
        return redirect(url_for("inicio"))


#Eliminar

@app.route("/eliminar/<int:id_libro>", methods=["POST"])
def eliminar(id_libro):

    try:

        resultado = biblioteca.eliminar_libro(id_libro)

        if resultado:
            flash("Libro eliminado correctamente.", "success")
        else:
            flash("No existe un libro con ese ID.", "warning")

    except RedisError as e:

        flash(f"Error al eliminar el libro: {e}", "danger")

    return redirect(url_for("inicio"))



if __name__ == "__main__":

    try:

        cliente.ping()
        print("Conexión con KeyDB establecida.")

        app.run(debug=True, port=5000)

    except ConnectionError as e:

        print("No se pudo conectar con KeyDB:", e)

    except RedisError as e:

        print("Error en KeyDB:", e)

    finally:

        cliente.close()
