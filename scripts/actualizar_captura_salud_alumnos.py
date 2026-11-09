"""Update capture workbook from a private, read-only school export; no application writes."""
from pathlib import Path
from copy import copy
import json,unicodedata,shutil,datetime,hashlib
import openpyxl
from openpyxl.styles import PatternFill,Font,Alignment
from openpyxl.comments import Comment
from openpyxl.worksheet.datavalidation import DataValidation,DataValidationList
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.table import Table,TableStyleInfo
from openpyxl.formatting.rule import FormulaRule
from openpyxl.formatting.formatting import ConditionalFormattingList
from openpyxl.workbook.properties import CalcProperties

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'entregables/salud/Captura_Arranque_Escuela_de_Salud_Guiado.xlsx'
backup=path.parent/'historial'/('Captura_Arranque_Escuela_de_Salud_Guiado_antes_alumnos_2026-10-28.xlsx')
backup.parent.mkdir(exist_ok=True)
if not backup.exists():shutil.copy2(path,backup)
state=ROOT/'deploy/demo/runtime/plantilla-salud-20261028/workbook.sha256'
expected=state.read_text().strip() if state.exists() else hashlib.sha256(backup.read_bytes()).hexdigest()
assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,'El archivo tiene cambios posteriores: revisarlos y preservarlos antes de actualizar.'
w=openpyxl.load_workbook(backup)
people_before=list(w['Personas'].values)[5:]
rows=json.loads((ROOT/'deploy/demo/runtime/plantilla-salud-20261028/alumnos.json').read_text())
assert len(rows)==717 and len({r['username'] for r in rows})==717
assert all(r['username']==r['enrollment'] for r in rows)
def sortkey(r):
 s=(r['last_name']+' '+r['first_name']).casefold().replace('ñ','n~')
 return ''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c))
rows.sort(key=sortkey)
source={r['proposed_username']:r for r in json.loads((ROOT/'deploy/demo/runtime/alumnos-20261028/audit.json').read_text())['rows'] if r['Escuela']=='ESA'}
BLUE='DDEFFB';YELLOW='FFF5D6';GRAY='E7EBEF';NAVY='09264B';ORANGE='FFE0B2'
colors={'SELECCIONAR':BLUE,'ESCRIBIR':YELLOW,'AUTOMÁTICO':GRAY,'REGISTRADO':GRAY}
legend='AZUL: SELECCIONAR · AMARILLO: ESCRIBIR · GRIS: NO MODIFICAR · NARANJA: REVISAR'
help_old={(r[0],r[1]):r[2] for r in list(w['Ayuda de campos'].values)[1:]}
objectives={
'Personas':['Identificar a la persona sin confundir sus apellidos.','Completar su identidad.','Distinguir su relación con la escuela; no concede funciones.','Evitar duplicar cuentas ya creadas.','Definir el dato con el que ingresará a la aplicación.','Contar con un medio de contacto personal.','Poder localizar a la persona.','Vincular la cuenta con su registro académico.','Identificar el programa académico del alumno.','Indicar qué debe revisar o corregir la escuela.'],
'Servicios':['Identificar el servicio que se pondrá en operación.','Ubicar dónde recibirá atención el usuario.','Ayudar a encontrar el espacio exacto.','Conocer cuándo puede operar el servicio.','Disponer de un contacto escrito del servicio.','Disponer de un contacto telefónico del servicio.','Distinguir datos revisados de datos pendientes.','Decidir si es necesario preparar caja.','Definir cuánto dura la reserva mientras se acepta una cita.','Orientar al usuario antes de acudir.','Conservar dudas y ajustes por resolver.'],
'Responsables':['Vincular la función al servicio correcto.','Definir qué trabajo realizará la persona.','Identificar a quien se propone para la función.','Evitar escribir un usuario equivocado.','Distinguir responsable principal y cobertura temporal.','Identificar a quién se suplirá.','Establecer desde cuándo tendrá la función.','Evitar funciones sin fecha de término.','Dejar claro quién aprueba la designación.','Documentar la razón de la designación.'],
'Recursos':['Relacionar el recurso con el servicio que lo utilizará.','Evitar reservar un recurso de otra sede.','Distinguir un espacio físico de una persona.','Identificar un recurso real y evitar duplicados.','Vincular al profesional con su cuenta existente.','Permitir o impedir que el recurso se use al agendar.','Facilitar su ubicación e identificación.'],
'Ciclos':['Identificar de forma única el ciclo académico.','Mostrar un nombre comprensible del ciclo.','Delimitar cuándo pueden comenzar las prácticas.','Delimitar cuándo debe terminar el ciclo.','Identificar a quien revisó los datos.','Señalar acuerdos o datos pendientes.'],
'Asignar alumnos':['Elegir un alumno real de Salud sin duplicarlo.','Vincular la práctica con su cuenta y registro académico.','Relacionar la práctica con el ciclo correcto.','Definir dónde realizará su práctica.','Identificar quién revisará y validará su participación.','Organizar al alumno dentro del grupo de práctica.','Delimitar el inicio de su participación.','Delimitar el fin de su participación.','Comparar después el tiempo validado con la meta acordada.','Explicar condiciones o datos pendientes de la asignación.'],
'Evaluación':['Situar los criterios en el ciclo correspondiente.','Relacionar el criterio con el servicio.','Aplicar el criterio sólo al programa indicado, si corresponde.','Identificar la competencia y enlazar sus niveles.','Expresar qué capacidad se evaluará.','Definir una evidencia observable de aprendizaje.','Acordar el nivel que se espera alcanzar.','Distinguir criterios exigidos de complementarios.','Conservar el acuerdo académico que respalda el criterio.'],
'Niveles':['Enlazar la escala con el ciclo correcto.','Enlazar la escala con el servicio correcto.','Mantener el mismo alcance de programa que la competencia.','Vincular los niveles con una competencia existente.','Ordenar la escala del menor al mayor desempeño.','Hacer comprensible el resultado de la evaluación.','Distinguir con claridad un nivel de otro.'],
'Caja':['Identificar qué servicio recibirá el efectivo.','Reconocer el turno que se abrirá.','Identificar a quien manejará el efectivo.','Ubicar el comienzo del turno.','Delimitar la hora de apertura.','Ubicar el término del turno.','Delimitar la hora de cierre.','Identificar quién autoriza el turno.','Documentar los conceptos e importes acordados.','Señalar condiciones antes de abrir caja.'],
'Seguimiento':['Vincular el pendiente con un servicio cuando corresponda.','Definir un resultado concreto por completar.','Ordenar lo indispensable para el arranque.','Identificar a quien se hará cargo.','Organizar cuándo se empezará.','Establecer una fecha para revisar el resultado.','Estimar el tiempo de trabajo necesario.','Identificar quién comprobará el resultado.','Distinguir lo pendiente de lo ya capturado.','Dejar una referencia para comprobar el acuerdo.']}
# Keep employee selectors separate: students do not become supervisors or responsible staff.
lists=w['Listas']
for i,r in enumerate(rows,1):
 lists.cell(i,15,r['last_name']+' '+r['first_name']+' | '+r['enrollment']);lists.cell(i,16,r['enrollment'])
programs=sorted({r['program'] for r in rows})
for i,p in enumerate(programs,1):lists.cell(i,17,p)
for name,ref in [('AlumnosSalud',"'Listas'!$O$1:$O$717"),('MatriculasSalud',"'Listas'!$P$1:$P$717"),('CarrerasSalud',f"'Listas'!$Q$1:$Q${len(programs)}")]:
 if name in w.defined_names:del w.defined_names[name]
 w.defined_names.append(DefinedName(name,attr_text=ref))
# Large enough for two assignments per pupil, without inventing assignments.
s=w['Asignar alumnos'];end=1505
for row in range(66,end+1):
 for col in range(1,11):s.cell(row,col)._style=copy(s.cell(6,col)._style)
for dv in s.data_validations.dataValidation:
 dv.sqref=str(dv.sqref).replace('65','1505')
for row in range(6,end+1):s.cell(row,2,f'=IF(A{row}="","",IFERROR(INDEX(MatriculasSalud,MATCH(A{row},AlumnosSalud,0)),""))')
s.conditional_formatting=ConditionalFormattingList()
s.conditional_formatting.add(f'A6:B{end}',FormulaRule(formula=['AND($A6<>"",$B6="")'],fill=PatternFill('solid',fgColor=ORANGE)))
s['A2']='Una fila por alumno y servicio. Elija al alumno por apellidos y matrícula; su usuario/matrícula se completa solo. Complete Ciclos antes de elegirlo. El supervisor debe tener nombramiento vigente.'
s['A5']='Alumno de Salud *';s['B5']='Usuario / matrícula (automático)'
for t in s.tables.values():t.ref=f'A5:J{end}'
# Add a reviewable pupil directory, with editable contact corrections only.
s=w.create_sheet('Alumnos',w.sheetnames.index('Personas')+1)
for n,text in [(1,'Alumnos registrados · Escuela de Salud'),(2,'717 cuentas ya creadas. No vuelva a registrarlas en Personas. Revise el contacto pendiente; los cambios en este archivo deben capturarse después en la aplicación.'),(3,'Campus, semestre, grupo y periodo son datos del archivo de origen; no son asignaciones de prácticas.')]:
 s.merge_cells(start_row=n,start_column=1,end_row=n,end_column=12);s.cell(n,1,text)
s.cell(4,1,'← Volver a Inicio');s.cell(4,1).hyperlink="#'Inicio'!B2";s.merge_cells('C4:L4');s.cell(4,3,legend)
headers=['Apellidos','Nombre(s)','Matrícula registrada','Usuario registrado','Programa registrado (código)','Correo para confirmar / corregir','Móvil para confirmar / corregir','Campus de origen (código)','Semestre de origen','Grupo de origen','Año / periodo de origen','Pendiente / corrección solicitada']
s.append(headers)
for r in rows:
 a=source.get(r['enrollment'],{});pending=[]
 if not r['email']:pending.append('Completar correo')
 if not r['mobile']:pending.append('Completar móvil')
 s.append([r['last_name'],r['first_name'],r['enrollment'],r['username'],r['program'],r['email'],r['mobile'],a.get('Campus'),a.get('Semestre'),a.get('Grupo'),f"{a.get('Año','')} / {a.get('Periodo','')}",'; '.join(pending)])
objectives['Alumnos']=['Identificar al alumno de forma inequívoca.','Completar su identidad.','Identificar su registro académico.','Recordar el usuario de ingreso; debe ser la matrícula.','Conservar el programa registrado, sin inventar su nombre.','Corregir o completar un contacto válido.','Corregir o completar un contacto válido.','Conservar la procedencia sin suponer una sede de práctica.','Conservar el semestre informado en el archivo de origen.','Consultar el grupo de origen sin asignar uno automáticamente.','Conservar la referencia del periodo sin inventar fechas.','Explicar lo que la escuela debe corregir en la aplicación.']
alumno_help=['Dato ya registrado. Si hay un error, descríbalo en la última columna.','Dato ya registrado. Si hay un error, descríbalo en la última columna.','Matrícula oficial confirmada por el usuario; no cambie este valor.','La cuenta ya existe. Se ingresa con esta matrícula; no cree otra cuenta.','Código original de carrera. La escuela debe confirmar su denominación oficial.','Revise el correo real del alumno. Si está vacío, capture uno confirmado; no invente una dirección.','Capture diez dígitos mexicanos o + y código de país. No complete dígitos faltantes por suposición.','Código del Excel de origen. No lo use como sede de una rotación sin confirmación.','Número informado en el archivo de alumnos; no implica que tenga prácticas asignadas.','Grupo informado en el archivo original. El grupo de práctica se confirma en Asignar alumnos.','Año y código de periodo del archivo original. No equivalen a un ciclo con fechas aprobadas.','Indique el dato incorrecto y la corrección confirmada. No incluya contraseñas ni información clínica.']
for h,desc in zip(headers,alumno_help):help_old['Alumnos',h]=desc
# Review instructions while preserving original entered values.
overrides={('Personas',5):'Para alumnos nuevos, escriba exactamente su matrícula como usuario, incluidos ceros iniciales. No vuelva a crear a los alumnos de la hoja Alumnos. Conserve el usuario de los colaboradores.',('Personas',6):'Capture correo real confirmado. Las altas ordinarias de alumnos lo requieren; los alumnos importados con faltantes se revisan en Alumnos.',('Personas',9):'Elija el código de carrera registrado en Salud. Si necesita otro programa, anótelo en Observaciones para confirmar el catálogo antes de capturar.',('Asignar alumnos',1):'Elija apellidos, nombres y matrícula de uno de los 717 alumnos de Salud. Puede consultar y filtrar la hoja Alumnos para localizarlo.',('Asignar alumnos',2):'Se completa al seleccionar al alumno. Es su matrícula y también su usuario. No escriba ni borre la fórmula.',('Asignar alumnos',6):'Escriba el grupo confirmado para esta práctica. Consulte el grupo de origen en Alumnos, pero no lo copie sin confirmarlo.',('Evaluación',3):'Elija el mismo código de programa del registro académico. Deje vacío si el criterio aplica a todos los programas del servicio.',('Niveles',3):'Seleccione el mismo código de programa que en Evaluación, o deje vacío si allí está vacío.',('Servicios',9):'Escriba entre 1 y 168 horas; la aplicación utiliza 24 por defecto. La propuesta vence antes si comienza la cita.',('Ciclos',1):'Escriba el código de ciclo aprobado por la escuela. El periodo 3 del Excel de alumnos no define por sí solo un ciclo.',('Personas',8):'Sólo para altas nuevas de alumnos: escriba la matrícula oficial como texto y el mismo dato en Usuario. Los 717 alumnos ya creados se consultan en Alumnos.'}
list_changes={('Asignar alumnos',1):'=AlumnosSalud',('Personas',9):'=CarrerasSalud',('Evaluación',3):'=CarrerasSalud',('Niveles',3):'=CarrerasSalud'}
help_rows=[]
for name,objectives_for_sheet in objectives.items():
 s=w[name];last=s.max_row
 if name!='Alumnos':s['A3']='Complete sólo las filas que necesite. * = dato necesario. Revise la indicación ESCRIBIR, SELECCIONAR o AUTOMÁTICO de cada columna.'
 s['C4']=legend
 existing=list(s.data_validations.dataValidation);s.data_validations=DataValidationList()
 for col,objective in enumerate(objectives_for_sheet,1):
  cell=s.cell(5,col);header=str(cell.value);letter=cell.column_letter
  mode='ESCRIBIR';desc=overrides.get((name,col),help_old.get((name,header),'Complete el dato con información confirmada.'))
  old=next((v for v in existing if s.cell(6,col).coordinate in v),None)
  dv=copy(old) if old else DataValidation(type='custom',formula1='TRUE',allow_blank=True)
  if (name,col) in list_changes:dv=DataValidation(type='list',formula1=list_changes[name,col],allow_blank=True)
  if dv.type=='list':mode='SELECCIONAR'
  if name=='Responsables' and col==4:mode='AUTOMÁTICO';desc='Se completa al elegir la persona. No escriba ni borre la fórmula.'
  if name=='Asignar alumnos' and col==2:mode='AUTOMÁTICO';dv=DataValidation(type='custom',formula1='TRUE',allow_blank=True)
  if name=='Alumnos' and col not in [6,7,12]:mode='REGISTRADO'
  title=f'{header}\n[{mode}]';cell.value=title
  cell.font=Font(name='Calibri',size=11,bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor=NAVY);cell.alignment=Alignment(wrap_text=True,vertical='center')
  full=f'{mode}\nCómo completar: {desc}\nPara qué sirve: {objective}'
  cell.comment=Comment(full,'Guía de captura · Salud')
  dv.sqref=f'{letter}6:{letter}{last}';dv.showInputMessage=True;dv.promptTitle=mode+' · guía';dv.prompt=(desc+' Para: '+objective)[:250];dv.showDropDown=False;dv.showErrorMessage=True;dv.errorStyle='stop';dv.errorTitle='Revise el dato';dv.error='Elija una opción de la lista.' if mode=='SELECCIONAR' else 'Revise el formato y los límites indicados en Ayuda de campos.'
  s.add_data_validation(dv)
  for row in range(6,last+1):
   c=s.cell(row,col);c.fill=PatternFill('solid',fgColor=colors[mode]);c.alignment=Alignment(vertical='top',wrap_text=True);c.font=Font(name='Calibri',size=11,color='153747')
   if (name=='Alumnos' and col in [3,4,7]) or (name=='Asignar alumnos' and col==2):c.number_format='@'
  when='En cada fila que utilice.' if '*' in header else 'Opcional: complete sólo si corresponde o necesita aclarar algo.'
  if mode in ['AUTOMÁTICO','REGISTRADO']:when='No se teclea. Revise el dato; informe cualquier diferencia en Observaciones.'
  elif name=='Alumnos':when='Cuando falte contacto o exista una corrección confirmada; después se captura en la aplicación.'
  elif name=='Personas' and col in [6,7,8,9]:when='Obligatorio en altas ordinarias de alumnos; para los ya importados revise la hoja Alumnos.'
  elif name=='Responsables' and col==6:when='Sólo si se propone una suplencia.'
  elif name=='Recursos' and col==5:when='Sólo cuando el recurso sea un profesional.'
  elif name=='Asignar alumnos' and col==9:when='Sólo si la escuela ha definido una meta para esta práctica.'
  elif name in ['Evaluación','Niveles'] and col==3:when='Sólo si el criterio se limita a un programa; si aplica a todos, déjelo vacío.'
  elif name=='Caja':when='Sólo para servicios con cobros en efectivo; complete los campos marcados *.'
  elif name=='Niveles':when='De dos a seis filas por competencia, en orden del nivel menor al mayor.'
  help_rows.append([name,header,mode,desc,objective,when])
 s.row_dimensions[5].height=65;s.freeze_panes='C6' if name in ['Alumnos','Asignar alumnos'] else 'A6'
 s.auto_filter.ref=f'A5:{s.cell(5,s.max_column).column_letter}{last}'
 for t in s.tables.values():
  t.ref=s.auto_filter.ref
  for col,tc in enumerate(t.tableColumns,1):tc.name=str(s.cell(5,col).value)
  if t.autoFilter:t.autoFilter.ref=t.ref
  if t.tableStyleInfo:t.tableStyleInfo.showRowStripes=False
 for row in [2,3,4]:s.row_dimensions[row].height=42 if row!=4 else 32
 s.print_title_rows='1:5';s.sheet_properties.pageSetUpPr.fitToPage=True;s.page_setup.orientation='landscape';s.page_setup.paperSize=s.PAPERSIZE_A3;s.page_setup.fitToWidth=1;s.page_setup.fitToHeight=0
 if name=='Alumnos':
  for col in range(1,13):s.column_dimensions[s.cell(5,col).column_letter].width=26
  for col in ['A','B','F','L']:s.column_dimensions[col].width=38
  t=Table(displayName='AlumnosSaludRegistrados',ref=s.auto_filter.ref);t.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=False);s.add_table(t)
  for col in ['F','G']:s.conditional_formatting.add(f'{col}6:{col}{last}',FormulaRule(formula=[f'{col}6=""'],fill=PatternFill('solid',fgColor=ORANGE)))
 if name=='Asignar alumnos':s.column_dimensions['A'].width=57;s.column_dimensions['B'].width=25
# Complete, human-readable help, one row per field.
idx=w.sheetnames.index('Ayuda de campos');del w['Ayuda de campos'];s=w.create_sheet('Ayuda de campos',idx)
s.append(['Hoja','Campo','Cómo se llena','Qué capturar o seleccionar','Para qué sirve','Cuándo llenarlo'])
for r in help_rows:s.append(r)
for c in s[1]:c.fill=PatternFill('solid',fgColor=NAVY);c.font=Font(color='FFFFFF',bold=True)
for row in s.iter_rows(min_row=2):
 for c in row:c.alignment=Alignment(wrap_text=True,vertical='top')
 row[2].fill=PatternFill('solid',fgColor=colors[row[2].value]);row[0].hyperlink=f"#'{row[0].value}'!A5"
 s.row_dimensions[row[0].row].height=65
for col,width in [('A',22),('B',36),('C',20),('D',68),('E',55),('F',43)]:s.column_dimensions[col].width=width
s.freeze_panes='D2';s.auto_filter.ref=s.dimensions
home=w['Inicio'];home['B7']='Personas conserva las 55 cuentas del personal. Alumnos incluye 717 cuentas activas de Salud, ya creadas. Revise datos faltantes sin volver a dar de alta a esas personas.'
home['B10']='Revise Alumnos, complete Ciclos y luego Asignar alumnos. La lista de alumnos muestra apellidos y matrícula; su usuario se completa automáticamente. Evaluación y Niveles se preparan después.'
home['B13']='1. AZUL / SELECCIONAR: use la lista. AMARILLO / ESCRIBIR: teclee el dato. GRIS / AUTOMÁTICO o REGISTRADO: no modificar. NARANJA: requiere revisión.'
home['B15']='3. Los alumnos ya tienen cuenta: no los repita en Personas. Si falta contacto, complete Alumnos. Para corregir datos grises, explique el cambio en la última columna.'
home['B30']='Alumnos · 717 cuentas registradas';home['B30'].hyperlink="#'Alumnos'!A1";home['B30'].style='Hyperlink'
home['B35']='Disponible: cuentas, espacio del alumno, prácticas, evaluación, agenda, caja y seguimiento. Para que el alumno vea sus prácticas, la escuela debe registrar sus asignaciones reales.'
home['B37']='Actualizado 28/10/2026 · 717 alumnos activos de Salud consultados en la aplicación. La selección de personal no acredita nombramientos ni permisos.'
for row in [7,10,13,14,15,16,17,35,37]:home.row_dimensions[row].height=52
w.calculation=CalcProperties(calcMode='auto',fullCalcOnLoad=True,forceFullCalc=True)
# Preserve original personnel capture and source lists; overwrite only requested template.
assert list(w['Personas'].values)[5:]==people_before
assert len(help_rows)==102
# Excel compatibility: use plain filtered ranges, avoiding overlapping table/filter metadata.
for sheet in w:
 for table_name in list(sheet.tables):del sheet.tables[table_name]
w.save(path)
state.write_text(hashlib.sha256(path.read_bytes()).hexdigest())
print(path);print('Students:',len(rows),'assignment rows:',1500,'documented fields:',len(help_rows))
