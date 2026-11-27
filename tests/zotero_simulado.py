"""Zotero simulado para las pruebas (DD-014): un transporte HTTP falso, sin red.

Imita la forma de las respuestas de la API local de Zotero 10.0.8, incluida la paginación.
Anota cada petición en `peticiones` como (método, ruta).
"""
import json
from urllib.parse import parse_qs, urlsplit

import httpx2 as httpx


class ZoteroSimulado:
    def __init__(self):
        self.encendido = True          # False: Zotero cerrado (la conexión falla)
        self.api_activa = True         # False: responde 403
        self.grupos: dict[int, str] = {}
        self.colecciones: dict[str, list[dict]] = {"users/0": []}    # prefijo → colecciones
        self.elementos: dict[str, list[dict]] = {"users/0": []}      # prefijo → todos los elementos
        self.peticiones: list[tuple[str, str]] = []
        self.clave_escritura = "clave-de-escritura-simulada"
        self.autoriza = True               # False: el investigador no aprueba la ventana de Zotero
        self.rechaza_escritura = False     # True: Zotero responde 403 a toda escritura
        self.autorizaciones = 0
        self.espera_del_permiso = None     # un threading.Event: el permiso no llega hasta que se active
        self.notas_creadas: list[dict] = []
        self._n = 0

    # ---------------------------------------------------------------- construir la biblioteca
    def _clave(self) -> str:
        self._n += 1
        return f"K{self._n:07d}"

    def grupo(self, ident: int, nombre: str) -> str:
        self.grupos[ident] = nombre
        prefijo = f"groups/{ident}"
        self.colecciones[prefijo] = []
        self.elementos[prefijo] = []
        return prefijo

    def coleccion(self, prefijo: str, nombre: str, madre: str | None = None) -> str:
        clave = self._clave()
        self.colecciones[prefijo].append(
            {"key": clave, "version": 1, "data": {"key": clave, "name": nombre, "parentCollection": madre or False}})
        return clave

    def documento(self, prefijo: str, coleccion: str, titulo: str, *, tipo="journalArticle", autores=(("Ana", "Pérez"),),
                  fecha="2024-09-06", revista="Revista de Prueba", pdfs=1, con_nota=False, con_html=False) -> str:
        clave = self._clave()
        self.elementos[prefijo].append({
            "key": clave, "meta": {"parsedDate": fecha, "numChildren": pdfs},
            "data": {"key": clave, "itemType": tipo, "title": titulo, "date": fecha, "publicationTitle": revista,
                     "creators": [{"creatorType": "author", "firstName": n, "lastName": a} for n, a in autores],
                     "collections": [coleccion]}})
        for i in range(pdfs):
            self.adjunto(prefijo, coleccion, f"{titulo[:10]} {i + 1}.pdf", madre=clave, agregado=f"2026-01-0{i + 1}T00:00:00Z")
        if con_html:
            self.adjunto(prefijo, coleccion, "captura.html", madre=clave, tipo_contenido="text/html")
        if con_nota:
            nota = self._clave()
            self.elementos[prefijo].append({"key": nota, "data": {"key": nota, "itemType": "note", "note": "<p>nota</p>",
                                                                  "parentItem": clave, "collections": []}})
        return clave

    def adjunto(self, prefijo: str, coleccion: str, archivo: str, *, madre: str | None = None,
                tipo_contenido="application/pdf", modo="imported_url", agregado="2026-01-01T00:00:00Z",
                carpeta="C:/Users/prueba/Zotero/storage") -> str:
        clave = self._clave()
        datos = {"key": clave, "itemType": "attachment", "linkMode": modo, "contentType": tipo_contenido,
                 "title": "PDF" if madre else archivo, "filename": archivo, "dateAdded": agregado,
                 "collections": [] if madre else [coleccion]}
        if madre:
            datos["parentItem"] = madre
        enlaces = {"enclosure": {"href": f"file:///{carpeta}/{clave}/{archivo.replace(' ', '%20')}", "type": tipo_contenido}}
        self.elementos[prefijo].append({"key": clave, "links": enlaces, "data": datos, "_coleccion": coleccion})
        return clave

    def nota_suelta(self, prefijo: str, coleccion: str) -> str:
        clave = self._clave()
        self.elementos[prefijo].append({"key": clave, "data": {"key": clave, "itemType": "note", "note": "<p>suelta</p>",
                                                              "collections": [coleccion]}})
        return clave

    # ---------------------------------------------------------------- responder
    def transporte(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._atender)

    def _atender(self, peticion: httpx.Request) -> httpx.Response:
        partes = urlsplit(str(peticion.url))
        self.peticiones.append((peticion.method, partes.path))
        assert partes.hostname == "127.0.0.1", "ZoteroReader solo habla con el equipo local"
        if not self.encendido:
            raise httpx.ConnectError("conexión rechazada", request=peticion)
        if not self.api_activa:
            return httpx.Response(403, text="Local API is not enabled")
        if peticion.method == "POST":
            return self._escribir(peticion, partes.path)
        if peticion.method != "GET":
            return httpx.Response(400, text="el simulador no acepta este método")
        q = {k: v[0] for k, v in parse_qs(partes.query).items()}
        ruta = partes.path.removeprefix("/api/").strip("/").split("/")
        lista = self._buscar(ruta, q)
        if lista is None:
            return httpx.Response(404, text="Not found")
        inicio, limite = int(q.get("start", 0)), min(int(q.get("limit", 25)), 100)
        pagina = [{k: v for k, v in e.items() if not k.startswith("_")} for e in lista[inicio:inicio + limite]]
        return httpx.Response(200, content=json.dumps(pagina), headers={"Total-Results": str(len(lista)), "Zotero-Server-ID": "SIM",
                                                                        "Content-Type": "application/json"})

    def _escribir(self, peticion: httpx.Request, ruta: str) -> httpx.Response:
        if peticion.headers.get("Zotero-Server-ID") != "SIM":
            return httpx.Response(400, text="falta Zotero-Server-ID")
        if ruta == "/api/local/authorize":
            self.autorizaciones += 1
            if self.espera_del_permiso is not None:
                self.espera_del_permiso.wait(20)
            if not self.autoriza:
                return httpx.Response(403, text="denegado")
            return httpx.Response(200, content=json.dumps({"key": self.clave_escritura, "remember": True}))
        partes = ruta.removeprefix("/api/").strip("/").split("/")
        prefijo = "/".join(partes[:2])
        if partes[2:] != ["items"] or prefijo not in self.elementos:
            return httpx.Response(404, text="Not found")
        if self.rechaza_escritura or peticion.headers.get("Zotero-API-Key") != self.clave_escritura:
            return httpx.Response(403, text="Forbidden")
        cuerpo = json.loads(peticion.content)
        creadas = {}
        for i, nuevo in enumerate(cuerpo):
            assert nuevo["itemType"] == "note", "ZoteroReader solo puede crear notas"
            clave = self._clave()
            self.elementos[prefijo].append({"key": clave, "data": {**nuevo, "key": clave, "collections": []}})
            self.notas_creadas.append({"biblioteca": prefijo, "clave": clave, **nuevo})
            creadas[str(i)] = {"key": clave}
        return httpx.Response(200, content=json.dumps({"successful": creadas, "failed": {}}))

    def _buscar(self, ruta: list[str], q: dict) -> list[dict] | None:
        if ruta == ["users", "0", "groups"]:
            return [{"id": i, "data": {"id": i, "name": n}} for i, n in self.grupos.items()]
        prefijo, resto = "/".join(ruta[:2]), ruta[2:]
        if prefijo not in self.colecciones:
            return None
        if resto == ["collections"]:
            return self.colecciones[prefijo]
        if len(resto) >= 3 and resto[0] == "collections" and resto[2] == "items":
            clave = resto[1]
            if clave not in {c["key"] for c in self.colecciones[prefijo]}:
                return None
            de_la_coleccion = []
            madres = set()
            for e in self.elementos[prefijo]:
                if clave in e["data"].get("collections", []):
                    de_la_coleccion.append(e)
                    madres.add(e["key"])
            hijos = [e for e in self.elementos[prefijo] if e["data"].get("parentItem") in madres]
            if resto[3:] == ["top"]:
                return de_la_coleccion
            if resto[3:] == []:
                todos = de_la_coleccion + hijos
                if "itemType" in q:
                    todos = [e for e in todos if e["data"]["itemType"] == q["itemType"]]
                return todos
        return None
