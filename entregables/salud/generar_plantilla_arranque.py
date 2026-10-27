from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule

OUT=Path(__file__).parent/'Captura_Arranque_Escuela_de_Salud.xlsx'
wb=Workbook();wb.remove(wb.active)
NAVY='08264A';TEAL='007F83';PALE='EAF5F5';BLUE='EAF2FB';WHITE='FFFFFF'
services=['Clínica de Fisioterapia','Consultorio de Nutrición','Readaptación Deportiva','Psicología · USC Casita','Atención Comunitaria · La Casita']
sites=['Universidad Modelo Campus Merida','Universidad Modelo Campus Valladolid','Universidad Modelo Campus Chetumal','Plantel Escuela Modelo','La Casita']
start=wb.create_sheet('Inicio')
cat=wb.create_sheet('Listas')
lists={'Servicios':services,'Sedes':sites,'Tipos':['Alumno','Colaborador','Alumno y colaborador'],'Cuenta':['Sí','No','Por revisar'],'SiNo':['Sí','No'],'Funciones':['Responsable de atención y agenda','Responsable de servicio','Supervisor clínico'],'Cobertura':['Titular','Suplente'],'Recursos':['Consultorio','Sillón','Profesional'],'Estado':['Por completar','Listo para revisar','Aprobado por Dirección','Capturado en la aplicación'],'Prioridad':['Primero','Después','Si aplica']}
for col,(key,items) in enumerate(lists.items(),1):
 for row,v in enumerate(items,1):cat.cell(row,col,v)
 wb.defined_names.append(DefinedName(key,attr_text=f"'Listas'!${L(col)}$1:${L(col)}${len(items)}"))
cat.sheet_state='hidden'

def sheet(name,title,note,heads,rows=25,seed=(),lists=None,dates=(),nums=None,comments=None):
 ws=wb.create_sheet(name);n=len(heads)
 for r,text in [(1,title),(2,note),(3,'Escuela de Salud  |  Complete las celdas blancas. * = necesario en las filas que utilice. Fechas: día/mes/año.')]:
  ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=n);c=ws.cell(r,1,text);c.font=Font(name='Calibri',size=18 if r==1 else 11,bold=r==1,color=WHITE if r==1 else NAVY);c.fill=PatternFill('solid',fgColor=NAVY if r==1 else PALE);c.alignment=Alignment(wrap_text=True,vertical='center')
 ws.row_dimensions[1].height=32;ws.row_dimensions[2].height=43;ws.row_dimensions[3].height=28
 ws.cell(4,1,'← Volver a Inicio').hyperlink="#'Inicio'!A1";ws.cell(4,1).font=Font(color=TEAL,underline='single')
 for c,h in enumerate(heads,1):
  cell=ws.cell(5,c,h);cell.font=Font(name='Calibri',bold=True,color=WHITE);cell.fill=PatternFill('solid',fgColor=TEAL);cell.alignment=Alignment(wrap_text=True,vertical='center');ws.column_dimensions[L(c)].width=27 if len(h)<32 else 35
  if comments and h in comments:cell.comment=Comment(comments[h],'Guía de captura')
 ws.row_dimensions[5].height=45
 for r in range(6,6+rows):
  ws.row_dimensions[r].height=31
  for c in range(1,n+1):
   cell=ws.cell(r,c);cell.number_format='@';cell.font=Font(name='Calibri',size=11,color=NAVY);cell.alignment=Alignment(wrap_text=True,vertical='top')
 for r,values in enumerate(seed,6):
  for c,v in enumerate(values,1):ws.cell(r,c,v)
 for col,key in (lists or {}).items():
  dv=DataValidation(type='list',formula1='='+key,allow_blank=True);dv.errorTitle='Seleccione una opción';dv.error='Use una opción de la lista.';dv.showErrorMessage=True;dv.errorStyle='stop';dv.showInputMessage=True;dv.promptTitle='Lista disponible';dv.prompt='Seleccione con la flecha de esta celda.';ws.add_data_validation(dv);dv.add(f'{L(col)}6:{L(col)}{5+rows}')
 for col in dates:
  for r in range(6,6+rows):ws.cell(r,col).number_format='dd/mm/yyyy'
  dv=DataValidation(type='date',operator='between',formula1='DATE(2000,1,1)',formula2='DATE(2100,12,31)',allow_blank=True);dv.showErrorMessage=True;dv.error='Escriba una fecha válida.';ws.add_data_validation(dv);dv.add(f'{L(col)}6:{L(col)}{5+rows}')
 for col,(low,high) in (nums or {}).items():
  for r in range(6,6+rows):ws.cell(r,col).number_format='0'
  dv=DataValidation(type='whole',operator='between',formula1=low,formula2=high,allow_blank=True);dv.showErrorMessage=True;dv.error=f'Use un número entero entre {low} y {high}.';ws.add_data_validation(dv);dv.add(f'{L(col)}6:{L(col)}{5+rows}')
 table=Table(displayName='Captura'+str(len(wb.worksheets)),ref=f'A5:{L(n)}{5+rows}');table.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True);ws.add_table(table)
 ws.freeze_panes='C6';ws.sheet_view.showGridLines=False;ws.sheet_properties.pageSetUpPr.fitToPage=True;ws.sheet_properties.tabColor=TEAL if len(wb.worksheets)<7 else '627B94';ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A3;ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0;ws.print_title_rows='1:5';ws.print_options.horizontalCentered=True;ws.oddFooter.center.text='Escuela de Salud · Página &P de &N';ws.print_area=f'A1:{L(n)}{5+rows}'
 return ws

sheet('Personas','1 · Revisar las personas','Una fila por persona. Buscar su cuenta antes de pedir un alta. Para alumnos: correo, móvil, matrícula y carrera son necesarios. No anote contraseñas.',
 ['Apellidos *','Nombre(s) *','Tipo de persona *','¿Ya tiene cuenta? *','Usuario actual o propuesto *','Correo','Móvil','Matrícula (alumnos)','Carrera / programa (alumnos)','Qué debe corregirse / observaciones'],60,lists={3:'Tipos',4:'Cuenta'},comments={'Móvil':'Diez dígitos para México o número internacional con + y código de país. Esta columna conserva el signo + y los ceros.','Usuario actual o propuesto *':'El usuario se usa para ingresar. El correo es un dato independiente. No duplicar una cuenta existente.'})
sheet('Servicios','2 · Confirmar los servicios','Revise las cinco filas. Sede, horario y contacto deben confirmarse con cada servicio. La Casita ya está vinculada a los dos servicios indicados.',
 ['Servicio *','Sede real *','Ubicación dentro de la sede','Días y horario de atención *','Correo de contacto','Teléfono de contacto *','¿Datos confirmados por Dirección? *','¿Habrá cobros en efectivo?','Horas para aceptar una propuesta','Instrucciones para la primera cita','Observaciones'],5,
 seed=[(s,'La Casita' if i>=3 else '') for i,s in enumerate(services)],lists={1:'Servicios',2:'Sedes',7:'SiNo',8:'SiNo'},nums={9:(1,168)},comments={'Horas para aceptar una propuesta':'La aplicación usa 24 horas por defecto; puede elegir de 1 a 168. El plazo nunca supera el inicio de la cita.','Días y horario de atención *':'Acuerdo de operación; no crea automáticamente horarios ni citas.'})
sheet('Responsables','3 · Elegir responsables por servicio','Una fila por función y persona. Todos los servicios necesitan Responsable de atención y agenda. Dirección debe confirmar y registrar el nombramiento.',
 ['Servicio *','Función *','Apellidos y nombres *','Usuario de la persona *','Cobertura *','Usuario del titular (si es suplente)','Desde *','Hasta *','Quién autoriza *','Motivo del nombramiento *'],25,lists={1:'Servicios',2:'Funciones',5:'Cobertura'},dates=(7,8),comments={'Cobertura *':'La suplencia debe indicar titular y fechas dentro de su vigencia. Una persona puede tener varias funciones, en filas distintas.','Quién autoriza *':'No se permite autorizar el propio nombramiento. La clasificación Colaborador no otorga estas funciones.'})
sheet('Recursos','4 · Identificar espacios y profesionales','Una fila por recurso y servicio. Si se comparte, repita el mismo nombre y sede; al capturar, vincule el recurso existente sin duplicarlo.',
 ['Servicio *','Sede *','Tipo de recurso *','Nombre del consultorio, sillón o profesional *','Usuario (si es profesional)','¿Disponible para utilizarse? *','Ubicación / referencia'],30,lists={1:'Servicios',2:'Sedes',3:'Recursos',6:'SiNo'})
sheet('Ciclos','5 · Registrar los ciclos','Complete esta hoja cuando vaya a incorporar prácticas de alumnos. Use el código, nombre y fechas aprobados por la escuela.',
 ['Código del ciclo *','Nombre del ciclo *','Inicio *','Fin *','Quién confirma los datos','Observaciones'],10,dates=(3,4))
sheet('Asignar alumnos','6 · Organizar las prácticas','Una fila por alumno y servicio. Use alumnos de Personas y ciclos de Ciclos. El supervisor debe tener función vigente y ser distinto del alumno.',
 ['Usuario del alumno *','Matrícula *','Código del ciclo *','Servicio *','Usuario del supervisor *','Grupo *','Inicio *','Fin *','Meta de minutos (si aplica)','Observaciones'],60,lists={4:'Servicios'},dates=(7,8),nums={9:(1,1000000)},comments={'Meta de minutos (si aplica)':'Complete sólo una meta acordada; indique minutos, no horas.','Inicio *':'Las fechas deben estar dentro del ciclo y de la vigencia del supervisor.'})
sheet('Evaluación','7 · Acordar qué se evaluará','Para una segunda etapa. Una fila por competencia; describa algo que el alumno pueda demostrar. Complete su escala en Niveles.',
 ['Código del ciclo *','Servicio *','Carrera / programa (si aplica)','Código de competencia *','Nombre de la competencia *','Qué debe demostrar el alumno *','Nivel mínimo para lograrlo *','¿Obligatoria? *','Motivo / fundamento *'],20,lists={2:'Servicios',8:'SiNo'},nums={7:(1,6)})
sheet('Niveles','7 · Describir los niveles de evaluación','Por cada competencia de Evaluación, escriba de 2 a 6 niveles en orden: del menor al mayor. El mínimo debe existir en esta lista.',
 ['Código del ciclo *','Servicio *','Carrera / programa (si aplica)','Código de competencia *','Número de nivel *','Nombre del nivel *','Qué demuestra en ese nivel *'],40,lists={2:'Servicios'},nums={5:(1,6)})
sheet('Caja','8 · Preparar turnos de caja, si aplica','Sólo para servicios que cobrarán en efectivo (pesos mexicanos). El fondo se contará y registrará en la aplicación al abrir el turno.',
 ['Servicio *','Nombre del turno *','Usuario del responsable *','Fecha de inicio *','Hora de inicio *','Fecha de fin *','Hora de fin *','Quién autoriza *','Conceptos e importes autorizados (acuerdo)','Observaciones'],20,lists={1:'Servicios'},dates=(4,6),comments={'Conceptos e importes autorizados (acuerdo)':'Información preparatoria para Dirección; no es un catálogo de tarifas ni registra cobros automáticamente.','Hora de inicio *':'Formato de 24 horas, HH:MM. Use la hora local de la sede; Chetumal tiene zona horaria distinta.'})
for col in [5,7]:
 ws=wb['Caja'];dv=DataValidation(type='time',operator='between',formula1=0,formula2=0.99999,allow_blank=True);dv.showErrorMessage=True;dv.error='Use HH:MM, por ejemplo 08:30.';ws.add_data_validation(dv);dv.add(f'{L(col)}6:{L(col)}25')
 for r in range(6,26):ws.cell(r,col).number_format='hh:mm'
sheet('Seguimiento','9 · Acordar pendientes y dar seguimiento','Dirección puede comenzar con un solo servicio. Esta hoja organiza acuerdos para capturarlos después en las pantallas disponibles; no registra actividades automáticamente.',
 ['Servicio (si aplica)','Actividad / pendiente *','Prioridad *','Persona responsable *','Inicio previsto','Fecha compromiso','Horas previstas (si se conocen)','Quién revisará','Estado *','Acuerdo / referencia de evidencia'],25,lists={1:'Servicios',3:'Prioridad',9:'Estado'},dates=(5,6),nums={7:(1,10000)},seed=[('',x,'Primero') for x in ['Revisar las personas y sus cuentas','Confirmar servicio, sede y contacto','Nombrar responsable de atención y agenda','Registrar espacios y profesionales']])

start.sheet_view.showGridLines=False;start.sheet_properties.tabColor=NAVY
for c,width in {'A':5,'B':29,'C':34,'D':34,'E':28}.items():start.column_dimensions[c].width=width

def line(row,text,bg=None,size=12,bold=False,height=36):
 start.merge_cells(start_row=row,start_column=2,end_row=row,end_column=5);c=start.cell(row,2,text);c.font=Font(name='Calibri',size=size,bold=bold,color=WHITE if bg==NAVY else NAVY);c.alignment=Alignment(wrap_text=True,vertical='center');c.fill=PatternFill('solid',fgColor=bg or WHITE);start.row_dimensions[row].height=height
line(2,'UNIVERSIDAD MODELO · ESCUELA DE SALUD',NAVY,20,True,44)
line(3,'Información para comenzar',None,18,True)
line(4,'Complete por etapas. No es necesario llenar todo el mismo día.',PALE,13,True)
line(6,'PRIMERO · Personas → Servicios → Responsables → Recursos',PALE,13,True)
line(7,'Con esas cuatro hojas podemos preparar cuentas y agenda de un servicio. Dirección confirma los datos y una persona autorizada los captura en la aplicación.',height=43)
line(9,'DESPUÉS · Ciclos → Asignar alumnos → Evaluación y Niveles',BLUE,13,True)
line(10,'Complete esta parte cuando empiecen las prácticas. Caja sólo aplica si habrá cobros. Seguimiento ayuda a distribuir el trabajo.',height=40)
line(12,'Cómo llenar el archivo',PALE,13,True)
for r,t in enumerate(['1. Escriba en las filas vacías y use las listas desplegables. * indica información necesaria en las filas que utilice.','2. Escriba primero apellidos y después nombres. Para cuentas existentes, conserve el usuario; no solicite otra cuenta.','3. Si un dato no está confirmado, déjelo en blanco y anote qué falta. No invente personas, horarios ni nombramientos.','4. No incluya contraseñas, pacientes, diagnósticos ni información clínica. Comparta este archivo sólo con quienes harán la captura.','5. Este archivo reúne información; no la carga automáticamente ni concede permisos. Revisar antes de capturar en la aplicación.'],13):line(r,t,height=39)
line(19,'Ir a una hoja (haga clic)',PALE,13,True)
for r,name in enumerate([s.title for s in wb if s.title not in ['Inicio','Listas']],20):
 start.cell(r,2,name).hyperlink=f"#'{name}'!A1";start.cell(r,2).font=Font(color=TEAL,bold=True,underline='single',size=12);start.row_dimensions[r].height=23
line(32,'Persona que reúne la información: __________________________________________',height=30)
line(33,'Fecha de entrega: __________________  Revisó Dirección: _____________________',height=30)
line(35,'Disponible: cuentas, agenda, prácticas, evaluación, caja en efectivo y seguimiento. El expediente clínico completo y los avisos automáticos por correo o WhatsApp siguen pendientes.',BLUE,height=44)
line(37,'Plantilla: 27/10/2026 · Aplicación publicada: 0.42.1 · Sedes reales incluidas. No contiene cuentas ni registros de prueba.',height=30)
line(38,'Acceso: https://plansaludmodelo.online/personal',height=28)
start['B38'].hyperlink='https://plansaludmodelo.online/personal'
start.freeze_panes='B6';start.sheet_properties.pageSetUpPr.fitToPage=True;start.page_setup.orientation='portrait';start.page_setup.paperSize=start.PAPERSIZE_A4;start.page_setup.fitToWidth=1;start.page_setup.fitToHeight=1;start.print_area='B2:E38'
wb._sheets.remove(cat);wb._sheets.append(cat)
wb.active=0;wb.properties.title='Captura para el arranque · Escuela de Salud';wb.properties.subject='Información real para cuentas, agenda y operación académica';wb.properties.creator='Universidad Modelo'
wb.save(OUT)
check=load_workbook(OUT)
assert len(check.worksheets)==12
assert check['Listas'].sheet_state=='hidden'
assert check['Servicios']['A6'].value==services[0]
assert check['Personas']['G6'].number_format=='@'
assert len(check['Servicios'].data_validations.dataValidation)==5
assert all(s.freeze_panes for s in check if s.title!='Listas')
print(OUT.resolve());print('Validado: 11 hojas visibles, listas, tablas, fechas y campos de texto; sin personas inventadas.')
