import json
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime
from bson import ObjectId
from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "ccss_pacientes_nosql"

# Plantillas con la estructura exacta del Avance 1 para las 12 colecciones
PLANTILLAS = {
    "hospitales": {
        "codigo_centro": "HOSP-002",
        "nombre": "Hospital México",
        "tipo": "hospital",
        "ubicacion": {"provincia": "San José", "canton": "San José", "distrito": "Uruca"},
        "contacto": {"telefono": "2242-6700", "correo": "hmexico@ccss.sa.cr"},
        "estado": "activo"
    },
    "pacientes": {
        "identificacion": "ENC_204560789",
        "nombre": {"nombres": "María Fernanda", "apellidos": "Jiménez Castro"},
        "fecha_nacimiento": "1994-08-20",
        "sexo_registrado": "F",
        "contacto": {"telefono": "8700-1122", "direccion": "Heredia Centro"},
        "contacto_emergencia": {"nombre": "Jorge Jiménez", "telefono": "8700-3344"},
        "alergias": [{"sustancia": "Ibuprofeno", "reaccion": "Gastritis aguda"}]
    },
    "profesionales": {
        "codigo_profesional": "MED-7890",
        "nombre": {"nombres": "Dr. Andrés", "apellidos": "Solano Quesada"},
        "especialidad": "Cardiología",
        "hospital_ids": [],
        "estado": "activo"
    },
    "usuarios_acceso": {
        "profesional_id": None,
        "nombre_usuario": "asolano",
        "password_hash": "sha256$5e884898da28047151d0e56f8dc62927",
        "rol": "medico",
        "permisos": ["leer_paciente", "crear_consulta"],
        "activo": True
    },
    "consultas": {
        "paciente_id": "6b21360087215974c6a95002",
        "hospital_id": "6b21360087215974c6a95001",
        "profesional_id": "6b21360087215974c6a95003",
        "tipo": "urgencias",
        "motivo": "Dolor torácico leve",
        "signos_vitales": {"presion": "140/90", "pulso": 88, "temp": 37.0},
        "diagnosticos": [{"codigo": "R07.4", "descripcion": "Dolor en el pecho"}],
        "notas_clinicas": "Se realiza valoración inicial.",
        "estado": "abierta"
    },
    "eventos_clinicos": {
        "paciente_id": "6b21360087215974c6a95002",
        "consulta_id": "6b21360087215974c6a95005",
        "hospital_id": "6b21360087215974c6a95001",
        "tipo": "traslado",
        "detalle": {"servicio": "Observación", "observacion": "Traslado interno"},
        "profesional_id": "6b21360087215974c6a95003"
    },
    "resultados_lab": {
        "consulta_id": "6b21360087215974c6a95005",
        "paciente_id": "6b21360087215974c6a95002",
        "hospital_id": "6b21360087215974c6a95001",
        "estado": "completado",
        "pruebas": [{"codigo": "HEM", "nombre": "Hemoglobina", "valor": 13.8, "unidad": "g/dL", "rango": "12-16"}],
        "observaciones": "Valores dentro de rango normal"
    },
    "prescripciones": {
        "consulta_id": "6b21360087215974c6a95005",
        "paciente_id": "6b21360087215974c6a95002",
        "profesional_id": "6b21360087215974c6a95003",
        "medicamentos": [{"codigo": "ACET-500", "nombre": "Acetaminofén", "dosis": "500 mg", "via": "oral", "frecuencia": "cada 8h", "duracion_dias": 5}],
        "indicaciones": "Tomar solo si presenta dolor",
        "estado": "activa"
    },
    "procedimientos": {
        "consulta_id": "6b21360087215974c6a95005",
        "paciente_id": "6b21360087215974c6a95002",
        "hospital_id": "6b21360087215974c6a95001",
        "responsable_id": "6b21360087215974c6a95003",
        "tipo": "Sutura simple",
        "estado": "realizado",
        "observaciones": "Sin complicaciones"
    },
    "estudios_imagen": {
        "consulta_id": "6b21360087215974c6a95005",
        "paciente_id": "6b21360087215974c6a95002",
        "hospital_id": "6b21360087215974c6a95001",
        "tipo": "US",
        "archivo": {"uri_segura": "s3://ccss-imagenes/us_012.dcm", "formato": "DICOM", "hash_sha256": "9988776655aa"},
        "informe": "Ultrasonido abdominal sin hallazgos patológicos",
        "estado": "completado"
    },
    "auditoria_accesos": {
        "usuario_id": None,
        "paciente_id": None,
        "accion": "lectura",
        "recurso": "pacientes",
        "recurso_id": None,
        "resultado": "permitido",
        "origen": {"ip": "127.0.0.1", "sistema": "manual_admin"}
    },
    "reportes_generados": {
        "solicitante_id": None,
        "tipo": "diagnosticos",
        "filtros": {"desde": "2026-10-01", "hasta": "2026-12-15"},
        "resumen": {"total": 2, "indicadores": "Generado desde módulo administrativo"},
        "archivo_ref": "reporte_diagnosticos.json",
        "estado": "generado"
    }
}


def convertir_ids(obj):
    if isinstance(obj, dict):
        return {k: convertir_ids(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [convertir_ids(i) for i in obj]
    if isinstance(obj, str) and len(obj) == 24:
        try:
            return ObjectId(obj)
        except Exception:
            return obj
    return obj


def serializar_doc(doc):
    return json.dumps(doc, default=str, indent=2, ensure_ascii=False)


class SistemaCCSSApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CCSS - Sistema de Gestión de Pacientes (MongoDB NoSQL)")
        self.root.geometry("960x660")

        self.db = None
        self.conectar_bd()
        self.construir_ui()

    def conectar_bd(self):
        try:
            self.client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
            self.client.admin.command("ping")
            self.db = self.client[DB_NAME]
        except Exception as e:
            messagebox.showerror("Error de conexión", f"No se pudo conectar a MongoDB:\n{e}")

    def trigger_auditoria(self, accion, recurso, recurso_id=None, paciente_id=None, resultado="permitido"):
        if self.db is None:
            return
        self.db["auditoria_accesos"].insert_one({
            "usuario_id": None,
            "paciente_id": paciente_id,
            "fecha_hora": datetime.now(),
            "accion": accion,
            "recurso": recurso,
            "recurso_id": recurso_id,
            "resultado": resultado,
            "origen": {"ip": "127.0.0.1", "sistema": "app_escritorio_ccss"}
        })

    def trigger_evento_clinico(self, paciente_id, consulta_id, hospital_id, tipo_evento, observacion, profesional_id=None):
        if self.db is None:
            return
        self.db["eventos_clinicos"].insert_one({
            "paciente_id": paciente_id,
            "consulta_id": consulta_id,
            "hospital_id": hospital_id,
            "tipo": tipo_evento,
            "fecha_hora": datetime.now(),
            "detalle": {"servicio": "Atención Clínica", "observacion": observacion},
            "profesional_id": profesional_id
        })

    def trigger_validar_paciente(self, paciente_id):
        if not isinstance(paciente_id, ObjectId):
            return False
        existe = self.db["pacientes"].find_one({"_id": paciente_id}) is not None
        if not existe:
            self.trigger_auditoria("alta", "validacion_paciente", None, paciente_id, resultado="denegado")
        return existe

    def sp_registrar_consulta_integral(self, paciente_id_str, hospital_id_str, prof_id_str, tipo, motivo, presion, pulso, temp):
        pac_id = ObjectId(paciente_id_str.strip())
        hosp_id = ObjectId(hospital_id_str.strip())
        prof_id = ObjectId(prof_id_str.strip())

        if not self.trigger_validar_paciente(pac_id):
            raise ValueError("El paciente indicado no existe en la base de datos (Acceso denegado).")

        doc_consulta = {
            "paciente_id": pac_id,
            "hospital_id": hosp_id,
            "profesional_id": prof_id,
            "fecha_hora": datetime.now(),
            "tipo": tipo,
            "motivo": motivo,
            "signos_vitales": {"presion": presion, "pulso": int(pulso), "temp": float(temp)},
            "diagnosticos": [],
            "notas_clinicas": "Consulta iniciada mediante procedimiento almacenado.",
            "estado": "abierta"
        }
        res = self.db["consultas"].insert_one(doc_consulta)
        self.trigger_evento_clinico(pac_id, res.inserted_id, hosp_id, "ingreso", f"Ingreso por {tipo}", prof_id)
        self.trigger_auditoria("alta", "consultas", res.inserted_id, pac_id, "permitido")
        return res.inserted_id

    def sp_cerrar_consulta_con_diagnostico(self, consulta_id_str, cod_diag, desc_diag, nota_final):
        cons_id = ObjectId(consulta_id_str.strip())
        consulta = self.db["consultas"].find_one({"_id": cons_id})
        if not consulta:
            raise ValueError("No se encontró la consulta especificada.")

        self.db["consultas"].update_one(
            {"_id": cons_id},
            {
                "$set": {"estado": "cerrada", "notas_clinicas": nota_final},
                "$push": {"diagnosticos": {"codigo": cod_diag, "descripcion": desc_diag}}
            }
        )
        self.trigger_evento_clinico(
            consulta["paciente_id"], cons_id, consulta["hospital_id"],
            "alta", f"Consulta cerrada con diagnóstico {cod_diag}", consulta.get("profesional_id")
        )
        self.trigger_auditoria("edicion", "consultas", cons_id, consulta["paciente_id"], "permitido")

    def construir_ui(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.tab_crud = ttk.Frame(notebook)
        self.tab_procs = ttk.Frame(notebook)
        self.tab_reportes = ttk.Frame(notebook)

        notebook.add(self.tab_crud, text="1. CRUD (12 Colecciones)")
        notebook.add(self.tab_procs, text="2. Procedimientos y Triggers")
        notebook.add(self.tab_reportes, text="3. Consultas y Reportería")

        self.construir_tab_crud()
        self.construir_tab_procs()
        self.construir_tab_reportes()

    def construir_tab_crud(self):
        barra = tk.Frame(self.tab_crud, pady=6)
        barra.pack(fill=tk.X, padx=8)

        tk.Label(barra, text="Colección:").pack(side=tk.LEFT)
        self.combo_col = ttk.Combobox(barra, values=list(PLANTILLAS.keys()), state="readonly", width=22)
        self.combo_col.current(1)
        self.combo_col.pack(side=tk.LEFT, padx=6)
        self.combo_col.bind("<<ComboboxSelected>>", lambda e: self.cargar_plantilla())

        tk.Button(barra, text="Cargar Plantilla", command=self.cargar_plantilla).pack(side=tk.LEFT, padx=3)
        tk.Button(barra, text="Crear (Insert)", command=self.crud_crear).pack(side=tk.LEFT, padx=3)
        tk.Button(barra, text="Leer Todo (Find)", command=self.crud_leer).pack(side=tk.LEFT, padx=3)
        tk.Button(barra, text="Actualizar por _id", command=self.crud_actualizar).pack(side=tk.LEFT, padx=3)
        tk.Button(barra, text="Eliminar por _id", command=self.crud_eliminar).pack(side=tk.LEFT, padx=3)

        fila_id = tk.Frame(self.tab_crud, pady=4)
        fila_id.pack(fill=tk.X, padx=8)
        tk.Label(fila_id, text="Target _id (para Actualizar / Eliminar / Buscar):").pack(side=tk.LEFT)
        self.entry_id = tk.Entry(fila_id, width=32)
        self.entry_id.pack(side=tk.LEFT, padx=6)
        tk.Button(fila_id, text="Buscar por _id", command=self.crud_buscar_id).pack(side=tk.LEFT)

        tk.Label(self.tab_crud, text="Documento JSON (editable):").pack(anchor="w", padx=8)
        self.txt_json = scrolledtext.ScrolledText(self.tab_crud, height=11)
        self.txt_json.pack(fill=tk.X, padx=8, pady=4)

        tk.Label(self.tab_crud, text="Resultado de operación en MongoDB:").pack(anchor="w", padx=8)
        self.txt_crud_out = scrolledtext.ScrolledText(self.tab_crud, height=14)
        self.txt_crud_out.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        self.cargar_plantilla()

    def cargar_plantilla(self):
        col = self.combo_col.get()
        self.txt_json.delete("1.0", tk.END)
        self.txt_json.insert(tk.END, json.dumps(PLANTILLAS[col], indent=2, ensure_ascii=False))

    def crud_crear(self):
        col = self.combo_col.get()
        try:
            data = json.loads(self.txt_json.get("1.0", tk.END))
            data = convertir_ids(data)
            data.setdefault("fecha_registro", datetime.now())
            res = self.db[col].insert_one(data)
            self.trigger_auditoria("alta", col, res.inserted_id)
            self.txt_crud_out.delete("1.0", tk.END)
            self.txt_crud_out.insert(tk.END, f"[OK] Documento insertado en '{col}'.\n_id generado: {res.inserted_id}\n(Disparador de auditoría ejecutado)")
        except Exception as e:
            messagebox.showerror("Error al crear", str(e))

    def crud_leer(self):
        col = self.combo_col.get()
        docs = list(self.db[col].find().limit(25))
        self.trigger_auditoria("lectura", col)
        self.txt_crud_out.delete("1.0", tk.END)
        self.txt_crud_out.insert(tk.END, f"=== {col.upper()} ({len(docs)} documentos) ===\n\n" + serializar_doc(docs))

    def crud_buscar_id(self):
        col = self.combo_col.get()
        try:
            oid = ObjectId(self.entry_id.get().strip())
            doc = self.db[col].find_one({"_id": oid})
            self.trigger_auditoria("lectura", col, oid)
            self.txt_crud_out.delete("1.0", tk.END)
            self.txt_crud_out.insert(tk.END, serializar_doc(doc) if doc else "No encontrado.")
        except Exception as e:
            messagebox.showerror("Error", f"ObjectId inválido: {e}")

    def crud_actualizar(self):
        col = self.combo_col.get()
        try:
            oid = ObjectId(self.entry_id.get().strip())
            data = convertir_ids(json.loads(self.txt_json.get("1.0", tk.END)))
            data.pop("_id", None)
            res = self.db[col].update_one({"_id": oid}, {"$set": data})
            self.trigger_auditoria("edicion", col, oid)
            self.txt_crud_out.delete("1.0", tk.END)
            self.txt_crud_out.insert(tk.END, f"[OK] Documentos modificados en '{col}': {res.modified_count}\n(Disparador de auditoría ejecutado)")
        except Exception as e:
            messagebox.showerror("Error al actualizar", str(e))

    def crud_eliminar(self):
        col = self.combo_col.get()
        try:
            oid = ObjectId(self.entry_id.get().strip())
            res = self.db[col].delete_one({"_id": oid})
            self.trigger_auditoria("baja", col, oid)
            self.txt_crud_out.delete("1.0", tk.END)
            self.txt_crud_out.insert(tk.END, f"[OK] Documentos eliminados en '{col}': {res.deleted_count}\n(Disparador de auditoría ejecutado)")
        except Exception as e:
            messagebox.showerror("Error al eliminar", str(e))

    def construir_tab_procs(self):
        frame = tk.Frame(self.tab_procs, padx=12, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="Procedimiento 1: Registrar Consulta + Trigger Evento Clínico + Trigger Auditoría", font=("Arial", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=4)

        campos = [
            ("Paciente _id:", 1, 0), ("Hospital _id:", 1, 2),
            ("Profesional _id:", 2, 0), ("Tipo (externa/urgencias):", 2, 2),
            ("Motivo:", 3, 0), ("Presión arterial:", 3, 2),
            ("Pulso:", 4, 0), ("Temperatura (°C):", 4, 2)
        ]
        self.proc1_entries = {}
        for texto, r, c in campos:
            tk.Label(frame, text=texto).grid(row=r, column=c, sticky="w", pady=3)
            ent = tk.Entry(frame, width=28)
            ent.grid(row=r, column=c + 1, padx=6, pady=3)
            self.proc1_entries[texto] = ent

        self.proc1_entries["Paciente _id:"].insert(0, "6b21360087215974c6a95002")
        self.proc1_entries["Hospital _id:"].insert(0, "6b21360087215974c6a95001")
        self.proc1_entries["Profesional _id:"].insert(0, "6b21360087215974c6a95003")
        self.proc1_entries["Tipo (externa/urgencias):"].insert(0, "externa")
        self.proc1_entries["Motivo:"].insert(0, "Control médico general")
        self.proc1_entries["Presión arterial:"].insert(0, "120/80")
        self.proc1_entries["Pulso:"].insert(0, "75")
        self.proc1_entries["Temperatura (°C):"].insert(0, "36.6")

        tk.Button(frame, text="Ejecutar Procedimiento 1", command=self.ui_ejecutar_proc1).grid(row=5, column=0, columnspan=2, sticky="w", pady=8)

        ttk.Separator(frame, orient="horizontal").grid(row=6, column=0, columnspan=4, sticky="ew", pady=10)

        tk.Label(frame, text="Procedimiento 2: Cerrar Consulta + Diagnóstico + Trigger Alta Clínica", font=("Arial", 10, "bold")).grid(row=7, column=0, columnspan=4, sticky="w", pady=4)
        tk.Label(frame, text="Consulta _id:").grid(row=8, column=0, sticky="w")
        self.ent_cierre_id = tk.Entry(frame, width=28)
        self.ent_cierre_id.insert(0, "6b21360087215974c6a95005")
        self.ent_cierre_id.grid(row=8, column=1, padx=6, pady=3)

        tk.Label(frame, text="Código CIE-10:").grid(row=8, column=2, sticky="w")
        self.ent_cie = tk.Entry(frame, width=28)
        self.ent_cie.insert(0, "J00")
        self.ent_cie.grid(row=8, column=3, padx=6, pady=3)

        tk.Label(frame, text="Descripción:").grid(row=9, column=0, sticky="w")
        self.ent_desc_diag = tk.Entry(frame, width=28)
        self.ent_desc_diag.insert(0, "Rinofaringitis aguda")
        self.ent_desc_diag.grid(row=9, column=1, padx=6, pady=3)

        tk.Label(frame, text="Nota de egreso:").grid(row=9, column=2, sticky="w")
        self.ent_nota_cierre = tk.Entry(frame, width=28)
        self.ent_nota_cierre.insert(0, "Alta médica con tratamiento ambulatorio.")
        self.ent_nota_cierre.grid(row=9, column=3, padx=6, pady=3)

        tk.Button(frame, text="Ejecutar Procedimiento 2", command=self.ui_ejecutar_proc2).grid(row=10, column=0, columnspan=2, sticky="w", pady=8)

        self.txt_proc_out = scrolledtext.ScrolledText(frame, height=11)
        self.txt_proc_out.grid(row=11, column=0, columnspan=4, sticky="nsew", pady=6)

    def ui_ejecutar_proc1(self):
        try:
            cid = self.sp_registrar_consulta_integral(
                self.proc1_entries["Paciente _id:"].get(),
                self.proc1_entries["Hospital _id:"].get(),
                self.proc1_entries["Profesional _id:"].get(),
                self.proc1_entries["Tipo (externa/urgencias):"].get(),
                self.proc1_entries["Motivo:"].get(),
                self.proc1_entries["Presión arterial:"].get(),
                self.proc1_entries["Pulso:"].get(),
                self.proc1_entries["Temperatura (°C):"].get()
            )
            self.txt_proc_out.delete("1.0", tk.END)
            self.txt_proc_out.insert(tk.END, f"[OK] Procedimiento 1 ejecutado.\nConsulta creada: {cid}\nSe disparó evento en 'eventos_clinicos' y registro en 'auditoria_accesos'.")
        except Exception as e:
            messagebox.showerror("Error en Procedimiento 1", str(e))

    def ui_ejecutar_proc2(self):
        try:
            self.sp_cerrar_consulta_con_diagnostico(
                self.ent_cierre_id.get(),
                self.ent_cie.get(),
                self.ent_desc_diag.get(),
                self.ent_nota_cierre.get()
            )
            self.txt_proc_out.delete("1.0", tk.END)
            self.txt_proc_out.insert(tk.END, "[OK] Consulta cerrada, diagnóstico anexado y evento de alta registrado.")
        except Exception as e:
            messagebox.showerror("Error en Procedimiento 2", str(e))

    def construir_tab_reportes(self):
        top = tk.Frame(self.tab_reportes, pady=8)
        top.pack(fill=tk.X, padx=8)

        tk.Button(top, text="1. Atenciones por Tipo y Estado", command=self.rep_atenciones).pack(side=tk.LEFT, padx=4)
        tk.Button(top, text="2. Labs e Imágenes Pendientes", command=self.rep_pendientes).pack(side=tk.LEFT, padx=4)
        tk.Button(top, text="3. Auditoría de Accesos", command=self.rep_auditoria).pack(side=tk.LEFT, padx=4)

        fila_pac = tk.Frame(self.tab_reportes, pady=4)
        fila_pac.pack(fill=tk.X, padx=8)
        tk.Label(fila_pac, text="Expediente por Paciente _id:").pack(side=tk.LEFT)
        self.ent_rep_pac = tk.Entry(fila_pac, width=30)
        self.ent_rep_pac.insert(0, "6b21360087215974c6a95002")
        self.ent_rep_pac.pack(side=tk.LEFT, padx=6)
        tk.Button(fila_pac, text="4. Generar Expediente Integral", command=self.rep_expediente_paciente).pack(side=tk.LEFT)

        self.txt_rep_out = scrolledtext.ScrolledText(self.tab_reportes, height=24)
        self.txt_rep_out.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

    def rep_atenciones(self):
        pipeline = [
            {"$group": {"_id": {"tipo": "$tipo", "estado": "$estado"}, "total": {"$sum": 1}}},
            {"$sort": {"total": -1}}
        ]
        datos = list(self.db["consultas"].aggregate(pipeline))
        self.db["reportes_generados"].insert_one({
            "solicitante_id": None,
            "tipo": "atenciones",
            "filtros": {},
            "generado_en": datetime.now(),
            "resumen": {"total_grupos": len(datos), "indicadores": serializar_doc(datos)},
            "archivo_ref": None,
            "estado": "generado"
        })
        self.trigger_auditoria("lectura", "reporte_atenciones")
        self.txt_rep_out.delete("1.0", tk.END)
        self.txt_rep_out.insert(tk.END, "=== REPORTE DE ATENCIONES (AGREGACIÓN MONGODB) ===\n\n" + serializar_doc(datos))

    def rep_pendientes(self):
        labs = list(self.db["resultados_lab"].find({"estado": {"$ne": "completado"}}))
        imgs = list(self.db["estudios_imagen"].find({"estado": {"$ne": "completado"}}))
        self.trigger_auditoria("lectura", "reporte_pendientes")
        self.txt_rep_out.delete("1.0", tk.END)
        self.txt_rep_out.insert(
            tk.END,
            f"=== LABORATORIOS PENDIENTES ({len(labs)}) ===\n{serializar_doc(labs)}\n\n"
            f"=== ESTUDIOS DE IMAGEN PENDIENTES ({len(imgs)}) ===\n{serializar_doc(imgs)}"
        )

    def rep_auditoria(self):
        pipeline = [
            {"$group": {"_id": {"recurso": "$recurso", "accion": "$accion", "resultado": "$resultado"}, "eventos": {"$sum": 1}}},
            {"$sort": {"eventos": -1}}
        ]
        resumen = list(self.db["auditoria_accesos"].aggregate(pipeline))
        ultimos = list(self.db["auditoria_accesos"].find().sort("fecha_hora", -1).limit(10))
        self.txt_rep_out.delete("1.0", tk.END)
        self.txt_rep_out.insert(
            tk.END,
            f"=== RESUMEN DE AUDITORÍA ===\n{serializar_doc(resumen)}\n\n"
            f"=== ÚLTIMOS 10 EVENTOS REGISTRADOS ===\n{serializar_doc(ultimos)}"
        )

    def rep_expediente_paciente(self):
        try:
            pid = ObjectId(self.ent_rep_pac.get().strip())
            pac = self.db["pacientes"].find_one({"_id": pid})
            if not pac:
                self.trigger_auditoria("lectura", "expediente_paciente", None, pid, "denegado")
                messagebox.showwarning("No encontrado", "Paciente no encontrado.")
                return
            expediente = {
                "paciente": pac,
                "consultas": list(self.db["consultas"].find({"paciente_id": pid})),
                "resultados_lab": list(self.db["resultados_lab"].find({"paciente_id": pid})),
                "prescripciones": list(self.db["prescripciones"].find({"paciente_id": pid})),
                "estudios_imagen": list(self.db["estudios_imagen"].find({"paciente_id": pid})),
                "eventos_clinicos": list(self.db["eventos_clinicos"].find({"paciente_id": pid}))
            }
            self.trigger_auditoria("lectura", "expediente_paciente", pid, pid, "permitido")
            self.txt_rep_out.delete("1.0", tk.END)
            self.txt_rep_out.insert(tk.END, "=== EXPEDIENTE CLÍNICO INTEGRAL ===\n\n" + serializar_doc(expediente))
        except Exception as e:
            messagebox.showerror("Error", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = SistemaCCSSApp(root)
    root.mainloop()