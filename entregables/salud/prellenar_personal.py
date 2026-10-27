"""Prellenar sólo Personas con una consulta escolar de sólo lectura."""
import json,locale
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.comments import Comment
ROOT=Path(__file__).resolve().parents[2]
src=ROOT/'entregables/salud/Captura_Arranque_Escuela_de_Salud.xlsx'
out=src.with_name('Captura_Arranque_Escuela_de_Salud_Prellenado.xlsx')
data=json.loads((ROOT/'deploy/demo/runtime/captura-salud-20261027/personas.json').read_text())
locale.setlocale(locale.LC_COLLATE,'es_MX.utf8')
data.sort(key=lambda p:(locale.strxfrm(p['last_name'].casefold()),locale.strxfrm(p['first_name'].casefold()),p['username']))
assert len(data)<=60
assert len({p['id'] for p in data})==len(data)
wb=load_workbook(src);ws=wb['Personas']
kinds={'unclassified':'Por clasificar','student':'Alumno','collaborator':'Colaborador','both':'Alumno y colaborador'}
for r,p in enumerate(data,6):
 notes=[]
 if p['kind']=='unclassified':notes.append('Confirmar tipo de persona.')
 if not p['active']:notes.append('Cuenta inactiva; revisar antes de usar.')
 if not p['email']:notes.append('Correo no registrado.')
 if not p['mobile']:notes.append('Móvil no registrado.')
 values=[p['last_name'],p['first_name'],kinds[p['kind']],'Sí',p['username'],p['email'],p['mobile'],p['enrollment'],p['program'],' '.join(notes)]
 for c,v in enumerate(values,1):
  cell=ws.cell(r,c);cell.value=v or None;cell.data_type='s';cell.number_format='@'
ws['A2']='55 cuentas activas registradas en Salud, consultadas el 27/10/2026. Revise los datos y complete lo faltante. «Por clasificar» requiere confirmación de Dirección.'
ws['C5'].comment=Comment('La clasificación se conserva tal como está registrada. Dirección debe confirmar Alumno, Colaborador o Alumno y colaborador. No concede funciones automáticamente.','Guía de captura')
wb['Listas']['C4']='Por clasificar';wb.defined_names['Tipos'].attr_text="'Listas'!$C$1:$C$4"
wb['Inicio']['B7']='La hoja Personas ya incluye 55 cuentas activas de Salud. Revise y complete lo faltante; conserve sus usuarios para evitar duplicados. Después continúe con servicios y agenda.'
wb['Inicio']['B37']='Prellenado: 27/10/2026 · 55 cuentas activas de Salud · Datos consultados en la aplicación; sin contraseñas ni designaciones inferidas.'
wb.properties.description='Plantilla con 55 cuentas existentes de Escuela de Salud. Clasificación y contacto pendientes se conservan sin inventar datos.'
wb.save(out)
check=load_workbook(out)
for r,p in enumerate(data,6):
 assert check['Personas'].cell(r,5).value==p['username']
 assert (check['Personas'].cell(r,7).value or '')==p['mobile']
 assert check['Personas'].cell(r,3).value==kinds[p['kind']]
for sh in wb.sheetnames:
 if sh in ['Personas','Listas','Inicio']:continue
 original=load_workbook(src)[sh]
 assert list(original.values)==list(check[sh].values),sh
print(out)
print(json.dumps({'cuentas':len(data),'correos_registrados':sum(bool(p['email']) for p in data),'moviles_registrados':sum(bool(p['mobile']) for p in data),'hojas_restantes_conservadas':True}))
