import uuid
from datetime import datetime
import logging
import json
import os
from abc import ABC, abstractmethod

# ==========================================
# 1. SISTEMA DE LOGS Y EXCEPCIONES AVANZADAS
# ==========================================
LOG_FILE = 'logs_software_fj.txt'
logging.basicConfig(filename=LOG_FILE, level=logging.INFO, 
                    format='[%(asctime)s] [%(levelname)s] %(message)s')

def log_info(msg):
    logging.info(msg)

def log_error(msg, cause=None):
    if cause:
        logging.error(f"{msg} - Causa: {cause}")
    else:
        logging.error(msg)

class AppError(Exception): pass
class ValidationError(AppError): pass
class AuthError(AppError): pass
class StateError(AppError): pass
class ProcessingException(AppError): pass

# ==========================================
# 2. POO: ABSTRACCIÓN, ENCAPSULACIÓN Y HERENCIA
# ==========================================

class EntidadSistema(ABC):
    def __init__(self):
        self.id = 'ID-' + str(uuid.uuid4())[:8].upper()
        self.fecha_registro = datetime.now().strftime("%d/%m/%Y, %H:%M:%S")

class Cliente(EntidadSistema):
    def __init__(self, username, password, nombre, correo, telefono, rol="Cliente"):
        super().__init__()
        self.username = username
        self.rol = rol
        self.__password = None
        self.__nombre = None
        self.__correo = None
        self.__telefono = None
        
        self.password = password
        self.nombre = nombre
        self.correo = correo
        self.telefono = telefono

    @property
    def nombre(self): return self.__nombre
    @nombre.setter
    def nombre(self, valor):
        if not valor or len(valor) < 3: raise ValidationError("El nombre debe tener al menos 3 caracteres.")
        self.__nombre = valor

    @property
    def correo(self): return self.__correo
    @correo.setter
    def correo(self, valor):
        if '@' not in valor or '.' not in valor: raise ValidationError("Formato de correo inválido.")
        self.__correo = valor

    @property
    def telefono(self): return self.__telefono
    @telefono.setter
    def telefono(self, valor):
        if not valor.isdigit() and valor != '': raise ValidationError("El teléfono solo debe contener números.")
        self.__telefono = valor

    @property
    def password(self): return self.__password
    @password.setter
    def password(self, valor):
        if not valor or len(valor) < 4: raise ValidationError("Contraseña muy corta (min 4 caracteres).")
        self.__password = valor

    def verificar_password(self, intento):
        return self.__password == intento
    
    def to_dict(self):
        return {
            "id": self.id, "username": self.username, "nombre": self.nombre,
            "correo": self.correo, "telefono": self.telefono, "rol": self.rol,
            "_pwd": self.password
        }

class Servicio(EntidadSistema):
    def __init__(self, nombre, tipo, detalle):
        super().__init__()
        self.nombre_servicio = nombre
        self.tipo = tipo
        self.detalle = detalle
        self.__precio_base = 0

    @property
    def precio_base(self): return self.__precio_base
    @precio_base.setter
    def precio_base(self, valor):
        if valor < 0: raise ValidationError("El precio no puede ser negativo.")
        self.__precio_base = valor

    def calcular_costos(self, duracion, impuesto=None, descuento=None):
        if duracion <= 0: raise ValidationError("La duración debe ser mayor a 0")
        
        costo_base = self._calcular_base(duracion)
        costo_final = costo_base

        if descuento: costo_final -= (costo_base * descuento)
        if impuesto: costo_final += (costo_base * impuesto)
        
        return costo_final

    @abstractmethod
    def _calcular_base(self, duracion): pass

class ReservaSala(Servicio):
    def __init__(self, tamano, cantidad):
        super().__init__("Reserva de Sala", "Sala", f"{cantidad}x Sala {tamano}")
        self.tamano = tamano
        self.cantidad = int(cantidad)
        if self.cantidad < 1: raise ValidationError("Cantidad de salas inválida")
        
        if tamano == 'Pequeño': self.precio_base = 50000
        elif tamano == 'Mediano': self.precio_base = 100000
        elif tamano == 'Grande': self.precio_base = 200000

    def _calcular_base(self, duracion): return (self.precio_base * self.cantidad) * int(duracion)

class AlquilerEquipo(Servicio):
    def __init__(self, gama, cantidad):
        super().__init__("Alquiler de Equipo", "Equipo", f"{cantidad}x Equipo {gama}")
        self.cantidad = int(cantidad)
        if self.cantidad < 1: raise ValidationError("Cantidad de equipos inválida")
        
        if gama == 'Baja': self.precio_base = 25000
        elif gama == 'Media': self.precio_base = 60000
        elif gama == 'Alta': self.precio_base = 150000

    def _calcular_base(self, duracion): return (self.precio_base * self.cantidad) * int(duracion)

class Asesoria(Servicio):
    def __init__(self, tipo):
        super().__init__("Asesoría Especializada", "Asesoría", f"Modalidad: {tipo}")
        if tipo == 'Personalizada': self.precio_base = 120000
        elif tipo == 'Grupal': self.precio_base = 80000
        elif tipo == 'Continua': self.precio_base = 500000

    def _calcular_base(self, duracion): return self.precio_base * int(duracion)

class Reserva(EntidadSistema):
    def __init__(self, cliente_username, servicio_obj, duracion, precio_final):
        super().__init__()
        self.cliente = cliente_username
        self.servicio = servicio_obj
        self.duracion = duracion
        self.precio_final = precio_final
        self.__estado = "Pendiente"

    @property
    def estado(self): return self.__estado

    def confirmar(self):
        if self.__estado != "Pendiente": raise StateError(f"No se puede confirmar. Estado actual: {self.__estado}")
        self.__estado = "Confirmada"
        log_info(f"Reserva {self.id} confirmada exitosamente.")

    def cancelar(self):
        if self.__estado == "Cancelada": raise StateError("La reserva ya fue cancelada previamente.")
        self.__estado = "Cancelada"
        log_info(f"Reserva {self.id} cancelada.")

    def procesar_pago(self, forzar_fallo=False):
        try:
            log_info(f"Procesando pago de reserva {self.id}")
            if forzar_fallo: raise Exception("Conexión perdida con el banco simulada")
            self.confirmar()
        except Exception as error:
            custom_error = ProcessingException(f"Fallo crítico al procesar pago de {self.id}")
            log_error(str(custom_error), cause=error)
            raise custom_error from error
        else:
            log_info("[ELSE] El procesamiento terminó limpio, sin levantar excepciones.")
            return True
        finally:
            log_info(f"[FINALLY] Cierre de intento de transacción para {self.id}")

# ==========================================
# 3. INTERFAZ INTERACTIVA DE CONSOLA (SIMIL HTML)
# ==========================================
class AppController:
    def __init__(self):
        self.usuarios = []
        self.reservas = []
        self.current_user = None
        self.carrito = []
        self.descuento_aplicado = False

    def menu_principal(self):
        while True:
            print("\n" + "="*40)
            print("   SOFTWARE FJ - GESTIÓN DE SERVICIOS")
            print("="*40)
            print("1. Iniciar Sesión")
            print("2. Registrar Nuevo Usuario")
            print("3. Salir del Sistema")
            
            opcion = input("Elige una opción: ")
            
            if opcion == '1':
                self.login()
            elif opcion == '2':
                self.registro()
            elif opcion == '3':
                print("¡Gracias por usar Software FJ!")
                break
            else:
                print("[!] Opción inválida.")

    def login(self):
        user = input("\nUsuario: ").strip()
        pwd = input("Contraseña: ").strip()
        
        encontrado = next((u for u in self.usuarios if u["username"] == user and u["_pwd"] == pwd), None)
        if encontrado:
            self.current_user = encontrado
            print(f"\n[+] ¡Bienvenido, {encontrado['nombre']}!")
            if encontrado["rol"] == "Cliente":
                self.menu_cliente()
            else:
                self.menu_admin()
        else:
            print("[-] Credenciales incorrectas.")

    def registro(self):
        print("\n--- Registro de Usuario ---")
        try:
            user = input("Nombre de usuario: ").strip()
            pwd = input("Contraseña: ").strip()
            nombre = input("Nombre completo: ").strip()
            correo = input("Correo electrónico: ").strip()
            tel = input("Teléfono: ").strip()
            rol = input("Rol (Cliente / Administrador) [Por defecto: Cliente]: ").strip()
            if not rol: rol = "Cliente"

            if any(u["username"] == user for u in self.usuarios):
                raise AuthError("El usuario ya existe.")

            nuevo_cliente = Cliente(user, pwd, nombre, correo, tel, rol)
            self.usuarios.append(nuevo_cliente.to_dict())
            log_info(f"Usuario registrado exitosamente: {user}")
            print("\n[+] Registro exitoso. Ya puedes iniciar sesión.")
        except Exception as e:
            print(f"[-] Error en el registro: {e}")
            log_error("Error en registro de usuario", e)

    def menu_cliente(self):
        while self.current_user:
            print("\n" + "-"*30)
            print(f"PANEL DE CLIENTE: {self.current_user['nombre']}")
            print("-"*30)
            print("1. Agregar Reserva de Sala al Carrito")
            print("2. Agregar Alquiler de Equipo al Carrito")
            print("3. Agregar Asesoría al Carrito")
            print(f"4. Ver Carrito y Pagar ({len(self.carrito)} items)")
            print("5. Ver Mis Reservas")
            print("6. Cerrar Sesión")
            
            opcion = input("Opción: ")
            
            try:
                if opcion == '1':
                    tamano = input("Tamaño de Sala (Pequeño/Mediano/Grande): ").capitalize()
                    cantidad = input("Cantidad de Salas: ")
                    dur = input("Horas: ")
                    obj = ReservaSala(tamano, cantidad)
                    precio = obj.calcular_costos(int(dur))
                    self.carrito.append({"obj": obj, "duracion": int(dur), "precio": precio})
                    print(f"[+] Agregado: {obj.detalle} al carrito.")
                
                elif opcion == '2':
                    gama = input("Rendimiento del equipo (Baja/Media/Alta): ").capitalize()
                    cantidad = input("Cantidad de Equipos: ")
                    dur = input("Días: ")
                    obj = AlquilerEquipo(gama, cantidad)
                    precio = obj.calcular_costos(int(dur))
                    self.carrito.append({"obj": obj, "duracion": int(dur), "precio": precio})
                    print(f"[+] Agregado: {obj.detalle} al carrito.")

                elif opcion == '3':
                    tipo = input("Modalidad de Asesoría (Personalizada/Grupal/Continua): ").capitalize()
                    dur = input("Cantidad de sesiones/meses: ")
                    obj = Asesoria(tipo)
                    precio = obj.calcular_costos(int(dur))
                    self.carrito.append({"obj": obj, "duracion": int(dur), "precio": precio})
                    print(f"[+] Agregado: {obj.detalle} al carrito.")
                
                elif opcion == '4':
                    self.ver_carrito()
                
                elif opcion == '5':
                    self.ver_mis_reservas()
                    
                elif opcion == '6':
                    self.current_user = None
                    self.carrito = []
                    self.descuento_aplicado = False
                    print("[i] Sesión cerrada.")
            
            except Exception as e:
                print(f"[-] Error: {e}")

    def ver_carrito(self):
        if not self.carrito:
            print("\n[i] Tu carrito está vacío.")
            return

        print("\n--- CARRITO DE COMPRAS ---")
        subtotal = 0
        for i, item in enumerate(self.carrito):
            print(f"{i+1}. {item['obj'].nombre_servicio} | {item['obj'].detalle} | Precio: ${item['precio']:,.0f}")
            subtotal += item['precio']

        print(f"\nSubtotal: ${subtotal:,.0f}")
        
        desc = input("¿Tienes un código de descuento? (O presiona Enter para omitir): ")
        if desc.lower() == "d3scu3nt0":
            self.descuento_aplicado = True
            print("[+] Descuento del 15% aplicado!")
        
        total = subtotal * 0.85 if self.descuento_aplicado else subtotal
        print(f"TOTAL A PAGAR: ${total:,.0f}")
        
        if input("\n¿Proceder al pago? (s/n): ").lower() == 's':
            fallo_intencional = input("¿Simular fallo en el pago? (s/n): ").lower() == 's'
            procesados = 0
            
            for item in self.carrito:
                precio_final = item['precio'] * 0.85 if self.descuento_aplicado else item['precio']
                reserva = Reserva(self.current_user["username"], item['obj'], item['duracion'], precio_final)
                try:
                    reserva.procesar_pago(forzar_fallo=fallo_intencional)
                    self.reservas.append(reserva)
                    procesados += 1
                except Exception as e:
                    print(f"[-] Transacción declinada para {item['obj'].nombre_servicio}: {e}")
            
            if procesados > 0:
                print(f"\n[+] {procesados} reserva(s) procesadas con éxito.")
                self.carrito = []
                self.descuento_aplicado = False

    def ver_mis_reservas(self):
        mis_res = [r for r in self.reservas if r.cliente == self.current_user["username"]]
        print("\n--- MIS RESERVAS ---")
        if not mis_res:
            print("No tienes reservas.")
            return
        
        for i, r in enumerate(mis_res):
            print(f"{i+1}. [{r.estado}] {r.servicio.nombre_servicio} - {r.servicio.detalle} | Total: ${r.precio_final:,.0f} | ID: {r.id}")
            
        idx = input("\nIngresa el número de una reserva para CANCELARLA (o Enter para volver): ")
        if idx.isdigit() and 1 <= int(idx) <= len(mis_res):
            try:
                reserva_a_cancelar = mis_res[int(idx)-1]
                reserva_a_cancelar.cancelar()
                print("[+] Reserva cancelada.")
            except Exception as e:
                print(f"[-] Error al cancelar: {e}")

    def menu_admin(self):
        while self.current_user:
            print("\n" + "-"*30)
            print(f"PANEL DE ADMINISTRACIÓN: {self.current_user['nombre']}")
            print("-"*30)
            print("1. Ver Todas las Reservas")
            print("2. Ver Archivo de Logs del Sistema")
            print("3. Cerrar Sesión")
            
            opcion = input("Opción: ")
            
            if opcion == '1':
                print("\n--- TODAS LAS RESERVAS GLOBALES ---")
                if not self.reservas:
                    print("No hay reservas registradas en el sistema.")
                for r in self.reservas:
                    print(f"Cliente: {r.cliente} | {r.servicio.nombre_servicio} | Estado: {r.estado} | ${r.precio_final:,.0f}")
            
            elif opcion == '2':
                print("\n--- VISOR DE LOGS ---")
                if os.path.exists(LOG_FILE):
                    with open(LOG_FILE, 'r') as f:
                        print(f.read())
                else:
                    print("No hay logs registrados todavía.")
                    
            elif opcion == '3':
                self.current_user = None
                print("[i] Sesión cerrada.")

if __name__ == '__main__':
    app = AppController()
    app.menu_principal()
