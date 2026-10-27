from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.table import Table,TableStyleInfo
ROOT=Path(__file__).parent
src=ROOT/'Captura_Arranque_Escuela_de_Salud_Prellenado.xlsx'
out=ROOT/'Captura_Arranque_Escuela_de_Salud_Guiado.xlsx'
w=load_workbook(src);cat=w['Listas']
people=[]
for r in range(6,66):
 u=w['Personas'].cell(r,5).value
 if u:people.append((' '.join(str(w['Personas'].cell(r,c).value or '').strip() for c in [1,2]).strip()+' | '+u,u))
for r,(name,user) in enumerate(people,1):cat.cell(r,12,name);cat.cell(r,13,user)
for name,ref in {'PersonasRegistradas':f"'Listas'!$L$1:$L${len(people)}",'UsuariosRegistrados':f"'Listas'!$M$1:$M${len(people)}",'CiclosCapturados':"'Ciclos'!$A$6:$A$15",'CompetenciasCapturadas':"'Evaluación'!$D$6:$D$25",'NumeroNivel':"'Listas'!$N$1:$N$6"}.items():w.defined_names.append(DefinedName(name,attr_text=ref))
for n in range(1,7):cat.cell(n,14,n)

def choose(sheet,col,key,prompt,free=False):
 s=w[sheet];end=s.max_row
 # Replace numeric validation if turning the same column into a list.
 for d in list(s.data_validations.dataValidation):
  if str(d.sqref)==f'{L(col)}6:{L(col)}{end}':s.data_validations.dataValidation.remove(d)
 d=DataValidation(type='list',formula1='='+key,allow_blank=True);d.showDropDown=False;d.showInputMessage=True;d.promptTitle='Seleccione una opción';d.prompt=prompt[:255];d.showErrorMessage=True;d.errorTitle='Revise la selección';d.error='Seleccione de la lista.' if not free else 'Si es una cuenta nueva, complete primero Personas y confirme el usuario antes de continuar.';d.errorStyle='warning' if free else 'stop';s.add_data_validation(d);d.add(f'{L(col)}6:{L(col)}{end}')

choose('Responsables',3,'PersonasRegistradas','Busque apellidos y nombre; el usuario aparece después de |. Elegir aquí no autoriza el nombramiento.')
choose('Responsables',6,'UsuariosRegistrados','Sólo suplentes: usuario del titular al que cubrirá. Consulte los nombres en Personas.',True)
choose('Recursos',5,'UsuariosRegistrados','Sólo si el recurso es Profesional. Para consultorio o sillón deje vacío.',True)
choose('Ciclos',5,'PersonasRegistradas','Persona que confirmará los datos del ciclo; requiere autorización de la escuela.')
for sh,col in [('Asignar alumnos',1),('Asignar alumnos',5),('Caja',3)]:choose(sh,col,'UsuariosRegistrados','Usuarios registrados. Consulte nombre y clasificación en Personas. Verifique que pueda realizar esta función.',True)
for sh,col in [('Seguimiento',4),('Seguimiento',8)]:choose(sh,col,'PersonasRegistradas','Personas registradas en Salud; confirme que la persona aceptó la tarea.')
for sh,col in [('Asignar alumnos',3),('Evaluación',1),('Niveles',1)]:choose(sh,col,'CiclosCapturados','Primero complete el código del ciclo en la hoja Ciclos. Después selecciónelo aquí.')
choose('Niveles',4,'CompetenciasCapturadas','Primero registre el código en Evaluación. Confirme también ciclo, servicio y carrera.')
choose('Niveles',5,'NumeroNivel','Use de 2 a 6 niveles por competencia, numerados desde 1, del menor al mayor.')
choose('Evaluación',7,'NumeroNivel','Seleccione el nivel mínimo que definió en Niveles para esta competencia.')
# Derived account avoids typing and conflicting name/user selections.
s=w['Responsables']
for r in range(6,s.max_row+1):
 s.cell(r,4,f'=IF(C{r}="","",IFERROR(VLOOKUP(C{r},Listas!$L$1:$M${len(people)},2,FALSE),""))').number_format='General'
 s.cell(r,4).fill=PatternFill('solid',fgColor='EDF0F3')
s['D5']='Usuario de la persona (automático)'
for t in s.tables.values():t.tableColumns[3].name=s['D5'].value

help_by_sheet={
'Personas':[
'Apellidos tal como aparecen en el registro; no intercambie apellidos con nombres.',
'Nombre o nombres completos. Corrija sólo con información confirmada.',
'Elija Alumno, Colaborador o ambos. Por clasificar significa que falta confirmarlo; no otorga funciones.',
'Las cuentas prellenadas ya existen. Elija No únicamente para una persona nueva.',
'Conserve el usuario actual. Para nuevas cuentas proponga uno; será revisado al capturar. No anote contraseñas.',
'Correo real de la persona; para alumnos es obligatorio. No es necesariamente su usuario.',
'Diez dígitos de México o + y código internacional. No use el teléfono del servicio como móvil personal.',
'Obligatoria para alumnos. Copie la matrícula oficial, incluidos los ceros iniciales.',
'Nombre oficial de la carrera o programa. Obligatorio para alumnos; no se ofrece lista porque aún no está confirmada.',
'Indique qué falta o qué debe corregirse. No incluya datos de pacientes.'],
'Servicios':[
'Seleccione uno de los cinco servicios existentes; no cree otro nombre para el mismo servicio.',
'Elija la sede real donde opera. Si aún no se confirma, deje vacío y explique en Observaciones.',
'Edificio, piso, consultorio o referencia para localizar el lugar.',
'Especifique días y horas reales de apertura y cierre. Si varían por día, escriba una línea por día. Es un acuerdo operativo, no una agenda automática.',
'Correo donde el servicio recibe consultas, si cuenta con uno.',
'Teléfono completo de contacto del servicio, con extensión si aplica.',
'Sí sólo después de que Dirección haya revisado sede, horario y contacto.',
'Sí si se utilizará caja; en esta etapa sólo se reciben pesos mexicanos en efectivo.',
'De 1 a 168 horas. Si no se cambia, la aplicación usa 24. Nunca puede superar el inicio propuesto de la cita.',
'Qué debe saber el usuario antes de llegar: lugar de recepción y preparación general. No solicite historia clínica aquí.',
'Anote datos sin confirmar o ajustes que deberá hacer la administración.'],
'Responsables':[
'Servicio en el que tendrá la función.',
'Agenda: revisa solicitudes y organiza citas. Responsable de servicio: coordina el servicio. Supervisor clínico: supervisa prácticas según autorización.',
'Seleccione a la persona por apellidos y nombre. El usuario se completa automáticamente en la siguiente columna.',
'Se completa al elegir la persona; no necesita escribirlo.',
'Titular: cobertura principal. Suplente: cubre al titular durante las fechas indicadas.',
'Obligatorio sólo si es suplente. Seleccione el usuario del titular correspondiente al mismo servicio y función.',
'Primer día de vigencia del nombramiento.',
'Último día de vigencia. La suplencia debe quedar dentro de las fechas del titular.',
'Nombre de la autoridad que aprueba. Debe tener autorización vigente y ser distinta de la persona nombrada. Se deja libre para no suponer quién puede autorizar.',
'Explique por qué se asigna la función o se necesita suplencia.'],
'Recursos':[
'Servicio que utilizará el recurso. Si varios lo usan, repita el nombre y sede en otra fila, sin crear otro recurso al capturar.',
'Sede donde está el espacio o donde trabaja el profesional.',
'Consultorio: espacio físico. Sillón: unidad de atención. Profesional: persona que participará.',
'Nombre real y reconocible; para profesional indique sus apellidos y nombres.',
'Elija la cuenta sólo si seleccionó Profesional. El listado no acredita permisos ni disponibilidad.',
'Sí si realmente estará habilitado para agenda. No si no debe utilizarse todavía.',
'Ubicación exacta o referencia para identificarlo y evitar duplicados.'],
'Ciclos':[
'Código oficial y único del periodo, definido por la escuela.',
'Nombre completo del periodo escolar.',
'Fecha oficial de inicio: día/mes/año.',
'Fecha oficial de término; no puede ser anterior al inicio.',
'Persona que confirma las fechas y denominación.',
'Dudas o datos que requieren revisión.'],
'Asignar alumnos':[
'Elija un alumno ya registrado. Si es nuevo, complete Personas primero. Que aparezca en la lista no significa que ya tenga registro académico.',
'Matrícula del alumno seleccionado; debe coincidir con Personas.',
'Elija un ciclo después de completar la hoja Ciclos.',
'Servicio donde realizará las prácticas.',
'Cuenta de un supervisor autorizado. Debe ser distinto del alumno y su nombramiento cubrir las fechas.',
'Grupo oficial de la rotación o práctica.',
'Fecha de inicio dentro del ciclo y de la vigencia del supervisor.',
'Fecha de fin dentro del ciclo y de la vigencia del supervisor.',
'Sólo si hay meta acordada. Indique minutos; no horas. No es un registro de trabajo ya realizado.',
'Aclaraciones para quien hará la captura.'],
'Evaluación':[
'Elija el código escrito en Ciclos.',
'Servicio donde se evaluará la competencia.',
'Carrera a la que aplica, si se limita a una. Use el mismo nombre que en Personas.',
'Código de la competencia, definido por la escuela. Repítalo en Niveles para describir su escala.',
'Nombre breve de la capacidad que se evaluará.',
'Describa una conducta observable y qué evidencia la demuestra; evite criterios vagos.',
'Número del nivel mínimo aceptable; debe existir en Niveles.',
'Sí si se exige para el cierre. Esto no determina acreditación automática.',
'Razón académica o acuerdo que respalda el criterio.'],
'Niveles':[
'Mismo ciclo de la competencia registrada en Evaluación.',
'Mismo servicio de esa competencia.',
'Misma carrera indicada en Evaluación, si corresponde.',
'Elija el código registrado en Evaluación; confirme ciclo y servicio si se repite el código.',
'Una fila por nivel. Use 1, 2 y hasta 6 como máximo, sin saltos, del menor al mayor.',
'Nombre breve y distinto para cada nivel.',
'Describa qué hace el alumno para alcanzar este nivel; permita distinguirlo de los otros.'],
'Caja':[
'Servicio que recibirá el efectivo.',
'Nombre para reconocer el turno de caja.',
'Cuenta de quien manejará la caja. La lista no sustituye la asignación autorizada.',
'Día de inicio del turno.',
'Hora de inicio en formato 24 horas, HH:MM. Use la hora local de la sede.',
'Día de fin del turno.',
'Hora de fin; debe ser posterior al inicio. Chetumal tiene zona horaria diferente de Mérida.',
'Autoridad que aprobará el turno. Se confirma al capturar, sin inferir permisos de la lista de personal.',
'Acuerdo de conceptos y precios en pesos mexicanos. No registra cobros ni crea automáticamente un catálogo de tarifas.',
'Aclaraciones del turno. El fondo real se contará al abrir caja en la aplicación.'],
'Seguimiento':[
'Servicio al que corresponde; deje vacío si es una actividad general de la escuela.',
'Describa una tarea concreta con un resultado verificable.',
'Primero: indispensable para arrancar. Después: siguiente etapa. Si aplica: sólo cuando sea necesario.',
'Persona que se hará cargo; confirme el acuerdo con ella.',
'Cuándo se prevé comenzar.',
'Cuándo debe quedar terminada.',
'Estimación entera de horas de trabajo, sólo si se conoce.',
'Persona que comprobará el resultado; selección sujeta a autorización cuando se capture.',
'Seleccione el avance real. Capturado en la aplicación sólo cuando esté registrado y comprobado.',
'Acuerdo o referencia que permita verificar el resultado; no incluya información clínica.']}
helpws=w.create_sheet('Ayuda de campos',1);helpws.append(['Hoja','Campo','Qué información se necesita'])
for name,descriptions in help_by_sheet.items():
 s=w[name];assert len(descriptions)==s.max_column
 s.merge_cells(start_row=4,start_column=3,end_row=4,end_column=s.max_column)
 s.cell(4,3,'AZUL CLARO: elija de la lista · BLANCO: escriba · GRIS: automático · Consulte Ayuda de campos').font=Font(size=10,color='007F83')
 s.cell(4,3).alignment=Alignment(wrap_text=True);s.row_dimensions[4].height=29
 for c,desc in enumerate(descriptions,1):
  s.cell(5,c).comment=Comment(desc,'Ayuda de captura')
  helpws.append([name,s.cell(5,c).value,desc])
  existing=[d for d in s.data_validations.dataValidation if f'{L(c)}6' in d]
  if not existing and not (name=='Responsables' and c==4):
   d=DataValidation(type='custom',formula1='TRUE',allow_blank=True);s.add_data_validation(d);d.add(f'{L(c)}6:{L(c)}{s.max_row}');existing=[d]
  for d in existing:
   d.showInputMessage=True;d.promptTitle='Cómo completar este campo';d.prompt=desc[:255]
   if d.type=='list':
    for r in range(6,s.max_row+1):s.cell(r,c).fill=PatternFill('solid',fgColor='E7F2FC')
for c,width in [('A',23),('B',46),('C',100)]:helpws.column_dimensions[c].width=width
for row in helpws:
 for cell in row:cell.font=Font(name='Calibri',size=11,color='08264A');cell.alignment=Alignment(wrap_text=True,vertical='center')
 helpws.row_dimensions[row[0].row].height=46
for cell in helpws[1]:cell.fill=PatternFill('solid',fgColor='08264A');cell.font=Font(color='FFFFFF',bold=True)
helpws.freeze_panes='C2';helpws.sheet_view.showGridLines=False;helpws.sheet_properties.tabColor='007F83'
t=Table(displayName='AyudaCampos',ref=f'A1:C{helpws.max_row}');t.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True);helpws.add_table(t)
w['Inicio']['B13']='1. Las celdas azul claro tienen lista desplegable. Las blancas se escriben; las grises se completan automáticamente.'
w['Inicio']['B14']='2. Seleccione una celda para ver su ayuda. La hoja Ayuda de campos explica qué escribir en cada columna.'
w['Inicio']['B18']='Abrir Ayuda de campos →';w['Inicio']['B18'].hyperlink="#'Ayuda de campos'!A1";w['Inicio']['B18'].font=Font(color='007F83',bold=True,underline='single')
w['Inicio']['B10']='Para usar la lista de ciclos, llene primero Ciclos; para elegir competencias, complete Evaluación. Caja sólo aplica si habrá cobros.'
w['Inicio']['B37']='Versión guiada · 55 cuentas activas consultadas el 27/10/2026 · Elegir una persona no confirma su función ni sus permisos.'
# Regla expresa: las cuentas que incluyen alumno usan matrícula como usuario.
from openpyxl.formatting.rule import FormulaRule
w['Personas']['E5']='Usuario (matrícula si es alumno) *'
for table in w['Personas'].tables.values():table.tableColumns[4].name=w['Personas']['E5'].value
rule='Para Alumno o Alumno y colaborador, el usuario debe ser exactamente la matrícula, incluidos sus ceros iniciales. Para colaboradores, conserve su usuario. Si una cuenta existente difiere, señálelo para revisión; no cree otra cuenta.'
w['Personas']['E5'].comment=Comment(rule,'Regla de cuentas')
w['Personas']['H5'].comment=Comment('Matrícula oficial del alumno, conservando ceros iniciales. Es también su usuario para ingresar. Debe coincidir exactamente con la columna Usuario.','Regla de cuentas')
for d in w['Personas'].data_validations.dataValidation:
 if 'E6' in d:d.promptTitle='Alumno: usuario = matrícula';d.prompt=rule[:255]
 if 'H6' in d:d.promptTitle='Matrícula y usuario iguales';d.prompt='Escriba la matrícula oficial como texto, incluidos ceros iniciales. Para alumnos, copie exactamente el mismo valor en Usuario.'
w['Personas'].conditional_formatting.add('E6:E65',FormulaRule(formula=['AND(OR($C6="Alumno",$C6="Alumno y colaborador"),OR($E6="",$H6="",NOT(EXACT($E6,$H6))))'],fill=PatternFill('solid',fgColor='FFE5D9')))
w['Personas'].conditional_formatting.add('H6:H65',FormulaRule(formula=['AND(OR($C6="Alumno",$C6="Alumno y colaborador"),OR($E6="",$H6="",NOT(EXACT($E6,$H6))))'],fill=PatternFill('solid',fgColor='FFE5D9')))
w['Personas']['A2']='55 cuentas existentes conservadas. Para Alumno o Alumno y colaborador: USUARIO = MATRÍCULA. Naranja indica dato faltante o diferencia. Revise cuentas existentes antes de solicitar cambios.'
w['Asignar alumnos']['A5']='Usuario del alumno (matrícula) *'
for table in w['Asignar alumnos'].tables.values():table.tableColumns[0].name=w['Asignar alumnos']['A5'].value
w['Asignar alumnos']['A5'].comment=Comment('Use la matrícula como usuario. Para un alumno nuevo, complete primero Personas. Si la cuenta existente tiene otro usuario, solicite regularización antes de asignar; no duplique la cuenta.','Regla de cuentas')
for d in w['Asignar alumnos'].data_validations.dataValidation:
 if 'A6' in d:d.prompt='Usuario del alumno = matrícula. La lista muestra usuarios existentes; si no coincide, solicite revisión. Para nuevos alumnos, complete primero Personas.'
w['Asignar alumnos'].conditional_formatting.add('A6:B65',FormulaRule(formula=['AND(OR($A6<>"",$B6<>""),OR($A6="",$B6="",NOT(EXACT($A6,$B6))))'],fill=PatternFill('solid',fgColor='FFE5D9')))
w['Inicio']['B14']='2. IMPORTANTE: para Alumno o Alumno y colaborador, USUARIO = MATRÍCULA, incluidos los ceros iniciales. Las diferencias se señalan en naranja.'
w['Inicio']['B15']='3. Si un usuario existente no coincide con la matrícula, solicite revisión sin crear otra cuenta. Si falta un dato, déjelo en blanco; no lo invente.'
for r in range(2,helpws.max_row+1):
 sh=helpws.cell(r,1).value;field=helpws.cell(r,2).value or ''
 if sh=='Personas' and field.startswith('Usuario actual'):
  helpws.cell(r,2,w['Personas']['E5'].value);helpws.cell(r,3,rule)
 if sh=='Personas' and field.startswith('Matrícula'):
  helpws.cell(r,3,'Matrícula oficial, incluidos ceros iniciales. Para alumnos es también el usuario; ambas columnas deben ser idénticas. Si la cuenta actual difiere, solicite revisión sin duplicarla.')
 if sh=='Asignar alumnos' and field.startswith('Usuario del alumno'):
  helpws.cell(r,2,w['Asignar alumnos']['A5'].value);helpws.cell(r,3,'El usuario debe ser la matrícula. Complete primero Personas. Para cuentas existentes con otro usuario, solicite revisión antes de asignar; no cree duplicados.')

w.save(out)
check=load_workbook(out);original=load_workbook(src)
assert list(check['Personas'].values)[5:]==list(original['Personas'].values)[5:]
assert check['Responsables']['D6'].data_type=='f'
assert len(check['Ayuda de campos']['A'])>70
assert check['Listas'].sheet_state=='hidden'
print(out.resolve());print('Prellenado de Personas conservado; ayudas y listas verificadas.')
