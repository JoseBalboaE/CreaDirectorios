# -*- coding: cp1252 -*-
#Rutina para crear carpetas y Copiar archivos Base
#Creado por José Rosales Garrido
import datetime
from datetime import date, datetime, timedelta
import calendar
import os
import shutil
import urllib
from urllib.request import urlretrieve
import zipfile
import ssl
import base64
import requests
from pathlib import Path


def validar_fecha(fecha):
    try:
        fecha_obj = datetime.strptime(fecha, "%Y%m%d")
        return fecha_obj
    except ValueError:
        return None

input_fecha = input("Ingrese la fecha en formato YYYYMMDD: ")

fecha_obj = validar_fecha(input_fecha)
if fecha_obj:
    # Extraer día, mes y año
    dia = str(fecha_obj.day).zfill(2)
    mes = str(fecha_obj.month).zfill(2)
    ano = str(fecha_obj.year)

    print(f"Fecha válida ingresada: {input_fecha}")
    print(f"Día: {dia}, Mes: {mes}, Año: {ano}")

    # Verificar si la carpeta ya existe
    carpeta_pid = os.path.join(r'\\nas-cen1\DPID', '1-Productivo_PID',ano, f'PID_{ano}{mes}', f'PID_{ano}{mes}{dia}')
    if os.path.exists(carpeta_pid):
        respuesta = input(f"La carpeta '{carpeta_pid}' ya existe. ¿Desea crearla nuevamente? (y/n): ").strip().lower()
        if respuesta == 'y':
            os.makedirs(carpeta_pid, exist_ok=True)
            print(f"Carpeta '{carpeta_pid}' creada exitosamente.")
        else:
            print("Operación cancelada. La carpeta no fue creada.")
    else:
        os.makedirs(carpeta_pid)
        print(f"Carpeta '{carpeta_pid}' creada exitosamente.")
else:
    print("Error: formato de fecha incorrecto. Debe ser YYYYMMDD.")




print("Creando carpeta base...")
shutil.copytree("E:\\1-Productivo_PID\\0-Carpetas_Base", carpeta_pid, dirs_exist_ok=True)
print("Carpeta Creada, extrayendo archivos PCP del disco...")


cont=os.listdir(fr"E:\\02 PCP\\{ano}\\{mes}\\{dia}")
for elem in cont:
    if elem != "AGC":
        shutil.copy2(fr"E:\\02 PCP\\{ano}\\{mes}\\{dia}\\"+elem,fr"{carpeta_pid}\\Macros\\Input")
print("Arhivos PCP copiados, descargando archivos de programacion...")


# Verificar si es el primer día del mes
fecha_actual = date(int(ano), int(mes), int(dia))
if fecha_actual.day == 1:
    # Calcular el mes y año anteriores
    fecha_anterior = fecha_actual - timedelta(days=1)
    mes_url = f"{fecha_anterior.month:02d}"
    ano_url = str(fecha_anterior.year)
else:
    # Usar el mes y año actuales
    mes_url = mes
    ano_url = ano


##DESCARGA DE ARCHIVOS DE PROGRAMACION
#Base Plexos
# Crear un contexto SSL que no verifique el certificado
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

# Instalar un opener global con el contexto SSL
opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context))
urllib.request.install_opener(opener)

def archivo_existe(url):
    try:
        with urllib.request.urlopen(url) as response:
            return response.status == 200
    except:
        return False

PRESIGNED_ENDPOINT = (
    "https://administracion.api.coordinador.cl/"
    "programa-operacion/bucket-s3/s3/presigned-url-download"
)
 
def build_encoded_key(yyyymmdd: str, tipo:str) -> str:
    key = Rf"PCP/{tipo}{yyyymmdd}.zip"
    return base64.b64encode(key.encode("utf-8")).decode("ascii")



def get_presigned_url(tipo : str, yyyymmdd: str, timeout: int = 30, user_key: str = "f3cdad2758436a0a2c2c1fec92853de7") -> str:
    params = {
        "encodedKey": build_encoded_key(yyyymmdd, tipo),
        "user_key": user_key,
    }
 
    r = requests.get(PRESIGNED_ENDPOINT, params=params, timeout=timeout)
    r.raise_for_status()
    data = r.json()
 
    # Caso real que te devolvió la API
    if "presignedUrlDownload" in data and data["presignedUrlDownload"]:
        return data["presignedUrlDownload"]
 
    # Fallback por si cambia el nombre del campo
    for k, v in data.items():
        if isinstance(v, str) and v.startswith("https://") and "X-Amz-" in v:
            return v
 
    raise KeyError(f"No encontré la URL presignada en la respuesta: {data}")
 
def download_file(url: str, out_path: Path, timeout: int = 120) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
 
def download_programa(tipo : str, yyyymmdd: str, out_dir: str ) -> Path:
    out_dir = Path(out_dir)
    out_file = out_dir / f"{tipo}{yyyymmdd}.zip"
 
    presigned_url = get_presigned_url(tipo, yyyymmdd)
    download_file(presigned_url, out_file)
 
    return out_file


#Base de datos de Plexos
try:
    download_programa('PLEXOS', rf'{ano}{mes}{dia}', fr"{carpeta_pid}\\Data")
    print('Archivo ' + "PLEXOS"+ano+mes+dia+".zip " + 'descargado de la web')
except Exception:
    #En caso contrario se intenta con 02 PCP
    shutil.copy2(fr"E:\\02 PCP\\{ano}\\{mes}\\{dia}\\"+"PLEXOS"+ano+mes+dia+".zip",fr"{carpeta_pid}\\Data")
    print('Archivo ' + "PLEXOS"+ano+mes+dia+".zip " + 'extraido de 02 PCP')

#Programa de Operacion
try:
    download_programa('PROGRAMA', rf'{ano}{mes}{dia}', fr"{carpeta_pid}\\Data")
    print('Archivo ' + "PROGRAMA"+ano+mes+dia+".zip " + 'descargado de la web')
except Exception:
    shutil.copy2(fr"E:\\02 PCP\\{ano}\\{mes}\\{dia}\\"+"PROGRAMA"+ano+mes+dia+".zip",fr"{carpeta_pid}\\Data")
    print('Archivo ' + "PROGRAMA"+ano+mes+dia+".zip " + 'extraido de 02 PCP')

#Servicios Complementarios
try:
    download_programa('OfertasSSCCAdj', rf'{ano}{mes}{dia}', fr"{carpeta_pid}\\Data")
    print('Archivo ' + "OfertasSSCCAdj"+ano+mes+dia+".zip " + 'descargado de la web')
except Exception:
    shutil.copy2(fr"E:\\02 PCP\\{ano}\\{mes}\\{dia}\\"+"OfertasSSCCAdj"+ano+mes+dia+".zip",fr"{carpeta_pid}\\Data")
    print('Archivo ' + "OfertasSSCCAdj"+ano+mes+dia+".zip " + 'extraido de 02 PCP')

#Costos Variables
try:
    # Intentar descargar el archivo
    download_programa('COSTOSVARIABLES', rf'{ano}{mes}{dia}', fr"{carpeta_pid}\\Data")
    print('Archivo ' + "COSTOSVARIABLES"+ano+mes+dia+".zip " + 'descargado de la web')
except Exception as e:
    # Si hay un error (por ejemplo, archivo no encontrado), imprimir un mensaje y continuar
    print("No se encuentra cargado en la web los costos variables.")




##DESCOMPRIMIR ARCHIVOS
#Base Plexos
#Archivo PLEXOSxxxxxxxx.zip
zip = zipfile.ZipFile( fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+".zip")
zip.extractall(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia)
#Archivo Datosxxxxxxxx
zip = zipfile.ZipFile(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\DATOS"+ano+mes+dia+".zip")
zip.extractall(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia)
#Archivo Resxxxxxxxx
zip = zipfile.ZipFile(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\RES"+ano+mes+dia+".zip")
zip.extractall(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Res"+ano+mes+dia)
#Borrado de archivos
zip = []
os.remove(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+".zip")
os.remove(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+".zip")
os.remove(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Res"+ano+mes+dia+".zip")

#Programa de Operacion
zip = zipfile.ZipFile(fr"{carpeta_pid}\\Data\\PROGRAMA"+ano+mes+dia+".zip")
zip.extractall(fr"{carpeta_pid}\\Data\\PROGRAMA"+ano+mes+dia)
zip = []
os.remove(fr"{carpeta_pid}\\Data\\PROGRAMA"+ano+mes+dia+".zip")

#Servicios Complementarios
zip = zipfile.ZipFile(fr"{carpeta_pid}\\Data\\OfertasSSCCAdj"+ano+mes+dia+".zip")
zip.extractall(fr"{carpeta_pid}\\Data\\OfertasSSCCAdj"+ano+mes+dia)
zip = []
os.remove(fr"{carpeta_pid}\\Data\\OfertasSSCCAdj"+ano+mes+dia+".zip")

try:
    #Costos Variables
    zip = zipfile.ZipFile(fr"{carpeta_pid}\\Data\\COSTOSVARIABLES"+ano+mes+dia+".zip")
    zip.extractall(fr"{carpeta_pid}\\Data\\COSTOSVARIABLES"+ano+mes+dia)
    zip = []
    os.remove(fr"{carpeta_pid}\\Data\\COSTOSVARIABLES"+ano+mes+dia+".zip")
except Exception as e:
    print("No se encontro el zip de costos variables.")


print("Archivos descargados, moviendo elementos finales a carpetas...")

#Mover elementos a carpeta Modelos
cont=os.listdir(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia)
for elem in cont:
    if elem != "CFdata":
        shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\"+elem,fr"{carpeta_pid}\\Modelos")
shutil.copytree(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\CFdata", fr"{carpeta_pid}\\Modelos\\CFdata")

#Mover elementos a carpeta Macros//Input
#shutil.copy2("E:\\1-Productivo_PID\\PID_"+ano+mes+dia+"\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Gen_AuxUse.csv","E:\\1-Productivo_PID\\PID_"+ano+mes+dia+"\\Macros\\Input\\Gen_AuxUse.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Fuel_MaxOfftakeWeek.csv" ,fr"{carpeta_pid}\\Macros\\Input\\Fuel_MaxOfftakeWeek.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_AntucoBounds.csv"  ,fr"{carpeta_pid}\\Macros\\Input\\Hydro_AntucoBounds.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_EfficiencyIncr.csv",fr"{carpeta_pid}\\Macros\\Input\\Hydro_EfficiencyIncr.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_InitialVolume.csv" ,fr"{carpeta_pid}\\Macros\\Input\\Hydro_InitialVolume.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_MaxRampDay.csv"    ,fr"{carpeta_pid}\\Macros\\Input\\Hydro_MaxRampDay.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_MaxVolume.csv"     ,fr"{carpeta_pid}\\Macros\\Input\\Hydro_MaxVolume.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_MinVolume.csv"     ,fr"{carpeta_pid}\\Macros\\Input\\Hydro_MinVolume.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_StoWaterValues.csv",fr"{carpeta_pid}\\Macros\\Input\\Hydro_StoWaterValues.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\Hydro_WaterFlows.csv"    ,fr"{carpeta_pid}\\\\Macros\\Input\\Hydro_WaterFlows.csv")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Datos"+ano+mes+dia+"\\DBSEN_PRGDIARIO.xml"     ,fr"{carpeta_pid}\\Macros\\Input\\DBSEN_PRGDIARIO.xml")
shutil.copy2(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Res"+ano+mes+dia+"\\Model PRGdia_Full_Definitivo Solution\\Model PRGdia_Full_Definitivo Solution.zip",fr"{carpeta_pid}\\Macros\\Input\\Model PRGdia_Full_Definitivo Solution.zip")
shutil.copy2(fr"{carpeta_pid}\\Data\\OfertasSSCCAdj"+ano+mes+dia+"\\OfertasSSCCAdj"+ano+mes+dia+"_web.accdb",fr"{carpeta_pid}\\Macros\\Input\\OfertasSSCCAdj"+ano+mes+dia+"_web.accdb")

#En la carpeta Macros/Input: Crear copia de la MacroGen con nombre "_PID"
print("Genera copia de MacroGen para PID")
shutil.copy2(fr"{carpeta_pid}\\Macros\\Input"+"\\Coordinador_Gen_v2.5.xlsm",fr"{carpeta_pid}\\Macros\\Input"+"\\Coordinador_Gen_v2.5_PID.xlsm")

#En la carpeta Modelos: crear copia de carpeta Model PRGdia_Full_Definitivo Solution desde carpeta Data
print("Copia solucion de PCP a carpeta Modelos")
shutil.copytree(fr"{carpeta_pid}\\Data\\PLEXOS"+ano+mes+dia+"\\Res"+ano+mes+dia+"\\Model PRGdia_Full_Definitivo Solution",fr"{carpeta_pid}\\Modelos\\Model PRGdia_Full_Definitivo Solution", dirs_exist_ok=True)

print("Proceso exitoso")
