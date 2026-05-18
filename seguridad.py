import subprocess
import requests
import sys

def obtener_hwid():
    try: 
        if sys.platform == "win32":
            cmd = "wmic csproduct get uuid"
            resultado = subprocess.check_output(cmd, shell=True).decode().split()
            if len(resultado) >= 2:
                return resultado[1].strip()
        return "HWID_NO_DETECTADO_O_NO_WINDOWS"
    except Exception as e:
        return f"ERROR_HWID_{str(e)}"
    
def obtener_ip_publica():
    try:
        respuesta = requests.get("https://api.ipify.org", timeout=5)
        if respuesta.status_code == 200:
            return respuesta.text.strip()
        return "IP_NO_DISPONIBLE"
    except requests.RequestException:
        return"ERROR_CONEXION_IP"
        
if __name__ == "__main__":
    print("=== EXTRAYENDO INFORMACION ===")
    hwid_usuario = obtener_hwid()
    ip_usuario = obtener_ip_publica()
        
    print (f"TU HWID UNICO ES: {hwid_usuario}")
    print (f"TU IP ES:{ip_usuario}")