import sys
import os
import subprocess
import requests
import json
import winreg
import platform
from pathlib import Path

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QStackedWidget, QMessageBox,
                             QTabWidget, QTextEdit, QListWidget, QListWidgetItem, QSystemTrayIcon, QMenu)
from PyQt6.QtCore import QTimer, Qt, QSize
from PyQt6.QtGui import QIcon, QColor
from seguridad import obtener_hwid, obtener_ip_publica

FIREBASE_URL = "https://ttsea-e159d-default-rtdb.firebaseio.com/"


class ArkTribeSecurity(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FORMTPYO MENU")
        self.setGeometry(100, 100, 800, 600)
        
        self.hwid = obtener_hwid()
        self.ip = obtener_ip_publica()
        self.estado_actual = "no_registrado"
        self.discord_tag = ""
        self.link_discord = ""
        self.registro_enviado = False
        
        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)
        
        self.fase_inicio = self.crear_fase_inicio()
        self.fase_aceptado = self.crear_fase_aceptado()
        self.fase_rechazado = self.crear_fase_rechazado()
        
        self.stacked_widget.addWidget(self.fase_inicio)
        self.stacked_widget.addWidget(self.fase_aceptado)
        self.stacked_widget.addWidget(self.fase_rechazado)
        
        self.configurar_system_tray()
        
        self.configurar_autoarranque_windows()
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.sincronizar_firebase)
        self.timer.start(5000)
        
        self.verificar_registro_existente()
    
    def crear_fase_inicio(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        titulo = QLabel("REGISTRO DE TRIBU ARK")
        titulo.setStyleSheet("font-size: 16px; font-weight: bold; color: #2196F3;")
        layout.addWidget(titulo)
        
        info_label = QLabel(f"HWID: {self.hwid}\nIP: {self.ip}")
        info_label.setStyleSheet("font-size: 9px; color: #999;")
        layout.addWidget(info_label)
        
        form_layout = QVBoxLayout()
        
        label_gamertag = QLabel("Gamertag / Nick:")
        self.input_gamertag = QLineEdit()
        self.input_gamertag.setPlaceholderText("Tu nombre de usuario en ARK")
        form_layout.addWidget(label_gamertag)
        form_layout.addWidget(self.input_gamertag)
        
        label_discord = QLabel("Discord Tag (@usuario):")
        self.input_discord = QLineEdit()
        self.input_discord.setPlaceholderText("Tu usuario de Discord")
        form_layout.addWidget(label_discord)
        form_layout.addWidget(self.input_discord)
        
        label_horas = QLabel("Horas en ARK:")
        self.input_horas = QLineEdit()
        self.input_horas.setPlaceholderText("Ej: 500")
        form_layout.addWidget(label_horas)
        form_layout.addWidget(self.input_horas)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        boton_enviar = QPushButton("Enviar Solicitud")
        boton_enviar.setStyleSheet("background-color: #2196F3; color: white; padding: 10px; font-weight: bold;")
        boton_enviar.clicked.connect(self.enviar_solicitud)
        layout.addWidget(boton_enviar)
        
        widget.setLayout(layout)
        return widget
    
    def crear_fase_aceptado(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        titulo = QLabel("PANEL DE LA TRIBU ARK")
        titulo.setStyleSheet("font-size: 16px; font-weight: bold; color: #4CAF50;")
        layout.addWidget(titulo)
        
        self.tab_widget = QTabWidget()
        
        self.tab_anuncios = QTextEdit()
        self.tab_anuncios.setReadOnly(True)
        self.tab_anuncios.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.tab_anuncios.setText("Cargando anuncios...")
        self.tab_widget.addTab(self.tab_anuncios, "Anuncios")
        
        self.tab_tareas = QListWidget()
        self.tab_tareas.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.tab_widget.addTab(self.tab_tareas, "Tareas de la Tribu")
        
        self.tab_admin = QListWidget()
        self.tab_admin.setStyleSheet("background-color: #f5f5f5; border: 1px solid #ddd;")
        self.tab_widget.addTab(self.tab_admin, "Administracion")
        
        layout.addWidget(self.tab_widget)
        
        discord_layout = QHBoxLayout()
        link_label = QLabel("Link de Discord:")
        self.link_button = QPushButton("Abrir Discord")
        self.link_button.clicked.connect(self.abrir_link_discord)
        discord_layout.addWidget(link_label)
        discord_layout.addWidget(self.link_button)
        discord_layout.addStretch()
        layout.addLayout(discord_layout)
        
        widget.setLayout(layout)
        return widget
    
    def crear_fase_rechazado(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        titulo = QLabel("ACCESO DENEGADO")
        titulo.setStyleSheet("font-size: 16px; font-weight: bold; color: #F44336;")
        
        mensaje = QLabel("Tu solicitud ha sido rechazada por los administradores.\nLa aplicacion se cerrara automaticamente.")
        mensaje.setStyleSheet("font-size: 12px;")
        
        layout.addWidget(titulo)
        layout.addWidget(mensaje)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
    
    def configurar_system_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        
        tray_menu = QMenu()
        
        action_abrir = tray_menu.addAction("Abrir Panel")
        action_abrir.triggered.connect(self.mostrar_ventana)
        
        tray_menu.addSeparator()
        
        action_salir = tray_menu.addAction("Salir por completo")
        action_salir.triggered.connect(self.salir_aplicacion)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
    
    def configurar_autoarranque_windows(self):
        if platform.system() != "Windows":
            return
        
        try:
            app_path = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__)
            
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            registry_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE)
            
            winreg.SetValueEx(registry_key, "FORMTPYO", 0, winreg.REG_SZ, app_path)
            
            winreg.CloseKey(registry_key)
            print("Autoarranque configurado correctamente en: " + app_path)
        except Exception as e:
            print("Error al configurar autoarranque")
    
    def sincronizar_firebase(self):
        try:
            url_estado = f"{FIREBASE_URL}solicitudes/{self.hwid}/estado.json"
            respuesta = requests.get(url_estado, timeout=5)
            
            if respuesta.status_code == 200:
                estado_nuevo = respuesta.text.strip().strip('"')
                
                if estado_nuevo != self.estado_actual:
                    self.estado_actual = estado_nuevo
                    self.actualizar_interfaz_segun_estado()
                
                if self.estado_actual == "aceptado":
                    self.cargar_datos_aceptado()
                    self.validar_hwid_seguridad()
                
                if self.estado_actual == "rechazado":
                    self.actualizar_interfaz_segun_estado()
                    QTimer.singleShot(3000, self.ejecutar_autodestruccion)
        
        except requests.RequestException as e:
            pass
        except Exception as e:
            pass
    
    def cargar_datos_aceptado(self):
        try:
            url_anuncios = f"{FIREBASE_URL}anuncios.json"
            respuesta_anuncios = requests.get(url_anuncios, timeout=5)
            if respuesta_anuncios.status_code == 200:
                datos_anuncios = respuesta_anuncios.json()
                if datos_anuncios:
                    texto_anuncios = self.procesar_anuncios(datos_anuncios)
                    self.tab_anuncios.setText(texto_anuncios)
            
            url_tareas = f"{FIREBASE_URL}tareas.json"
            respuesta_tareas = requests.get(url_tareas, timeout=5)
            if respuesta_tareas.status_code == 200:
                datos_tareas = respuesta_tareas.json()
                self.actualizar_lista_tareas(datos_tareas)
            
            url_admin = f"{FIREBASE_URL}administradores.json"
            respuesta_admin = requests.get(url_admin, timeout=5)
            if respuesta_admin.status_code == 200:
                datos_admin = respuesta_admin.json()
                self.actualizar_lista_administradores(datos_admin)
            
            url_discord = f"{FIREBASE_URL}solicitudes/{self.hwid}/link_discord.json"
            respuesta_discord = requests.get(url_discord, timeout=5)
            if respuesta_discord.status_code == 200:
                self.link_discord = respuesta_discord.text.strip().strip('"')
        
        except requests.RequestException as e:
            pass
    
    def procesar_anuncios(self, datos):
        if isinstance(datos, dict):
            anuncios_texto = ""
            for key, valor in datos.items():
                if isinstance(valor, dict):
                    titulo = valor.get("titulo", "Sin titulo")
                    contenido = valor.get("contenido", "")
                    fecha = valor.get("fecha", "")
                    anuncios_texto += f"[ANUNCIO] {titulo}\n{contenido}\n({fecha})\n\n"
                else:
                    anuncios_texto += f"[ANUNCIO] {valor}\n\n"
            return anuncios_texto if anuncios_texto else "No hay anuncios disponibles."
        return str(datos)
    
    def actualizar_lista_tareas(self, datos):
        self.tab_tareas.clear()
        if isinstance(datos, dict):
            for key, tarea in datos.items():
                if isinstance(tarea, dict):
                    nombre = tarea.get("nombre", "Tarea sin nombre")
                    responsable = tarea.get("responsable", "No asignado")
                    estado_tarea = tarea.get("estado", "Pendiente")
                    item_text = f"[TAREA] {nombre} | Responsable: {responsable} | Estado: {estado_tarea}"
                else:
                    item_text = f"[TAREA] {tarea}"
                
                item = QListWidgetItem(item_text)
                self.tab_tareas.addItem(item)
        elif isinstance(datos, list):
            for tarea in datos:
                item = QListWidgetItem(f"[TAREA] {tarea}")
                self.tab_tareas.addItem(item)
    
    def actualizar_lista_administradores(self, datos):
        self.tab_admin.clear()
        if isinstance(datos, dict):
            for key, admin in datos.items():
                if isinstance(admin, dict):
                    nombre = admin.get("nombre", "Admin sin nombre")
                    rol = admin.get("rol", "Administrador")
                    item_text = f"[ADMIN] {nombre} - {rol}"
                else:
                    item_text = f"[ADMIN] {admin}"
                
                item = QListWidgetItem(item_text)
                self.tab_admin.addItem(item)
        elif isinstance(datos, list):
            for admin in datos:
                item = QListWidgetItem(f"[ADMIN] {admin}")
                self.tab_admin.addItem(item)
    
    def validar_hwid_seguridad(self):
        try:
            url_hwid = f"{FIREBASE_URL}solicitudes/{self.hwid}/hwid.json"
            respuesta = requests.get(url_hwid, timeout=5)
            
            if respuesta.status_code == 200:
                hwid_firebase = respuesta.text.strip().strip('"')
                
                if hwid_firebase != self.hwid:
                    print("[SEGURIDAD] ALERTA: HWID no coincide. Ejecutando autodestruccion...")
                    self.ejecutar_autodestruccion()
            else:
                print("[SEGURIDAD] No se pudo validar HWID en Firebase")
        
        except Exception as e:
            pass
    
    def enviar_solicitud(self):
        gamertag = self.input_gamertag.text().strip()
        discord = self.input_discord.text().strip()
        horas = self.input_horas.text().strip()
        
        if not gamertag or not discord or not horas:
            QMessageBox.warning(self, "Error", "Por favor completa todos los campos")
            return
        
        try:
            horas_int = int(horas)
        except ValueError:
            QMessageBox.warning(self, "Error", "Las horas debe ser un numero entero")
            return
        
        try:
            url = f"{FIREBASE_URL}solicitudes/{self.hwid}.json"
            datos = {
                "hwid": self.hwid,
                "ip": self.ip,
                "gamertag": gamertag,
                "discord_tag": discord,
                "horas": horas_int,
                "estado": "pendiente"
            }
            
            respuesta = requests.put(url, data=json.dumps(datos), timeout=5)
            
            if respuesta.status_code == 200:
                self.discord_tag = discord
                self.registro_enviado = True
                self.estado_actual = "pendiente"
                QMessageBox.information(self, "Exito", "Solicitud enviada correctamente.\nEspera la revision de los administradores.")
                self.sincronizar_firebase()
            else:
                QMessageBox.critical(self, "Error", "No se pudo enviar la solicitud a Firebase")
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al enviar solicitud: {str(e)}")
    
    def verificar_registro_existente(self):
        try:
            url = f"{FIREBASE_URL}solicitudes/{self.hwid}/estado.json"
            respuesta = requests.get(url, timeout=5)
            
            if respuesta.status_code == 200:
                estado = respuesta.text.strip().strip('"')
                self.estado_actual = estado
                self.registro_enviado = True
                self.sincronizar_firebase()
            else:
                self.estado_actual = "no_registrado"
                self.stacked_widget.setCurrentWidget(self.fase_inicio)
        
        except Exception as e:
            self.estado_actual = "no_registrado"
            self.stacked_widget.setCurrentWidget(self.fase_inicio)
    
    def ejecutar_autodestruccion(self):
        try:
            print("[AUTODESTRUCCION] Acceso rechazado")
            
            QMessageBox.critical(self, "ACCESO DENEGADO",
                               "Tu solicitud ha sido rechazada.\nLa aplicacion se cerrara.",
                               QMessageBox.StandardButton.Ok)
            
            QApplication.quit()
        
        except Exception as e:
            QApplication.quit()
    
    def actualizar_interfaz_segun_estado(self):
        if self.estado_actual == "aceptado":
            self.stacked_widget.setCurrentWidget(self.fase_aceptado)
        elif self.estado_actual == "rechazado":
            self.stacked_widget.setCurrentWidget(self.fase_rechazado)
        elif self.estado_actual == "pendiente":
            self.mostrar_pantalla_pendiente()
        else:
            self.stacked_widget.setCurrentWidget(self.fase_inicio)
    
    def mostrar_pantalla_pendiente(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        titulo = QLabel("SOLICITUD ENVIADA")
        titulo.setStyleSheet("font-size: 14px; font-weight: bold; color: #FF9800;")
        
        mensaje = QLabel("Tu solicitud esta siendo revisada por los administradores.\nEspera la respuesta...")
        mensaje.setStyleSheet("font-size: 12px;")
        
        layout.addWidget(titulo)
        layout.addWidget(mensaje)
        layout.addStretch()
        
        widget.setLayout(layout)
        self.stacked_widget.addWidget(widget)
        self.stacked_widget.setCurrentWidget(widget)
    
    def abrir_link_discord(self):
        if self.link_discord:
            try:
                import webbrowser
                webbrowser.open(self.link_discord)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"No se pudo abrir Discord: {e}")
        else:
            QMessageBox.information(self, "Informacion", "Link de Discord no disponible aun.")
    
    def mostrar_ventana(self):
        self.showNormal()
        self.activateWindow()
    
    def closeEvent(self, event):
        if self.tray_icon.isVisible():
            self.hide()
            event.ignore()
        else:
            event.accept()
    
    def salir_aplicacion(self):
        self.timer.stop()
        QApplication.quit()


def main():
    app = QApplication(sys.argv)
    ventana = ArkTribeSecurity()
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()