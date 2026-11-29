from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
doc=Document();sec=doc.sections[0]
sec.page_height=Inches(11.7);sec.page_width=Inches(8.3)
sec.top_margin=Inches(.75);sec.bottom_margin=Inches(.65);sec.left_margin=sec.right_margin=Inches(.75)
sec.header_distance=Inches(.28);sec.footer_distance=Inches(.3)
styles=doc.styles
for name in ['Normal','Body Text']:
 styles[name].font.name='Calibri';styles[name].font.size=Pt(11)
 styles[name].paragraph_format.space_after=Pt(7)
 styles[name].paragraph_format.line_spacing=1.06
for name,size,color in [('Title',26,'0A2945'),('Heading 1',17,'087F83'),('Heading 2',12,'0A2945')]:
 styles[name].font.name='Calibri';styles[name].font.size=Pt(size);styles[name].font.color.rgb=RGBColor.from_string(color)
 styles[name].paragraph_format.space_before=Pt(10);styles[name].paragraph_format.space_after=Pt(7)
header=sec.header.paragraphs[0];header.paragraph_format.space_after=Pt(2)
header.add_run().add_picture(str(ROOT/'frontend/public/images/Modelo.jpg'),width=Inches(.35))
r=header.add_run('   UNIVERSIDAD MODELO  |  ESCUELA DE SALUD');r.font.size=Pt(9);r.bold=True;r.font.color.rgb=RGBColor.from_string('0A2945')
footer=sec.footer.paragraphs[0];footer.add_run('Plan piloto de Fisioterapia · 20 de noviembre de 2026');footer.runs[0].font.size=Pt(8)
footer.add_run(' '*8+'Página ')
f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),'PAGE');footer._p.append(f)
for r in footer.runs:r.font.size=Pt(8);r.font.color.rgb=RGBColor.from_string('58717D')
def p(text='',bold=False):
 x=doc.add_paragraph();x.add_run(text).bold=bold;return x
def h(text):doc.add_heading(text,1)
def sub(text):doc.add_heading(text,2)
def bullet(text):
 x=doc.add_paragraph(text,style='List Bullet');x.paragraph_format.space_after=Pt(5)
def table(headers,rows,widths):
 t=doc.add_table(rows=1, cols=len(headers));t.autofit=False
 for i,(name,w) in enumerate(zip(headers,widths)):
  t.columns[i].width=Inches(w);c=t.rows[0].cells[i];c.width=Inches(w);c.text=name
  shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'0A2945');c._tc.get_or_add_tcPr().append(shade)
  for r in c.paragraphs[0].runs:r.bold=True;r.font.color.rgb=RGBColor(255,255,255)
 rep=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(rep)
 for n,row in enumerate(rows):
  cells=t.add_row().cells
  for i,text in enumerate(row):
   cells[i].text=text;cells[i].width=Inches(widths[i])
   shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EEF5F5' if n%2==0 else 'FFFFFF');cells[i]._tc.get_or_add_tcPr().append(shade)
 for row in t.rows:
  row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  for cell in row.cells:
   for para in cell.paragraphs:
    para.paragraph_format.space_after=Pt(5);para.paragraph_format.space_before=Pt(5)
    for run in para.runs:run.font.size=Pt(10)
 return t
def page():doc.add_page_break()
p('PROPUESTA PARA LA DIRECCIÓN',True)
doc.add_heading('Plan de trabajo\nPiloto de Fisioterapia',0)
p('Unidad de atención en Fisioterapia y Rehabilitación',True)
p('Dirigido a: Psic. Carla Amira León Pinto\nDirectora de la Escuela de Salud\nFecha: 20 de noviembre de 2026')
p('Punto de partida: reunión convocada para hoy, a las 11:00 h, en la clínica de Fisioterapia, con la participación de Gladys Guadalupe Marrufo Algarra y Luis Rey Tun Martínez.')
h('Propósito')
p('Poner en marcha un modelo sencillo y completo de trabajo que una la atención al público, el seguimiento de cada servicio y el acompañamiento de los docentes a los alumnos durante sus prácticas. Fisioterapia será el piloto para aprender, ajustar la aplicación y después valorar su extensión a otros servicios de la Escuela.')
h('Dos líneas de trabajo, un mismo proyecto')
table(['Atención al público','Formación y prácticas'],[('Recibir solicitudes, organizar citas, atender llamadas y visitas, registrar cambios y asistencia, y completar el seguimiento clínico que la Escuela acuerde.','Asignar alumnos y asesores, registrar actividades, dar retroalimentación, evaluar competencias y conservar el avance, tanto en la Escuela como en instituciones externas.')],[3.4,3.4])
h('Lo que ya podemos utilizar')
bullet('Cuentas, funciones y permisos; solicitudes; calendario por día, semana, mes y lista; citas individuales o varias sesiones; aceptación, cambios, cancelaciones y asistencia.')
bullet('Atención telefónica y presencial para personas sin cuenta digital, sin exigirles correo o móvil.')
bullet('Registro de alumnos, ciclos, asignaciones, prácticas, revisión del asesor, evaluación e informes de cierre, sujetos a la captura y asignación de cada caso.')
p('La agenda de Fisioterapia ya tiene los horarios publicados: lunes a viernes, de 08:00 a 13:00 y de 16:00 a 20:00, hora de Mérida. El recurso registrado debe validarse con el equipo. El expediente clínico completo no se considera concluido.',True)
page()
h('1. Participantes y acuerdos de arranque')
p('El desarrollo será participativo: quienes operan el servicio y acompañan a los alumnos propondrán mejoras a partir del trabajo real, en coordinación con la Dirección de Tecnología de la Información, a cargo del Ing. Eduardo Antonio Iza López.')
table(['Participante','Responsabilidad en el piloto'],[
('Psic. Carla Amira León Pinto\nDirección de Salud','Aprobar alcance y prioridades; confirmar responsables académicos, alumnos y sedes; resolver acuerdos institucionales y validar el resultado final.'),
('Gladys Guadalupe Marrufo Algarra','Gestionar las funciones de Fisioterapia dentro de su autorización vigente. Se propone que coordine la revisión del proceso, valide recursos y reúna las necesidades del equipo y de los asesores.'),
('Luis Rey Tun Martínez','Recibir solicitudes y gestionar citas. Se propone que conduzca la puesta en uso de la agenda, compruebe la atención por teléfono y en recepción, y registre dificultades y mejoras.'),
('Dirección de Tecnología de la Información','Acordar con la Escuela los ajustes, estimar el trabajo pendiente, acompañar las pruebas, resolver incidencias y preparar las mejoras autorizadas.'),
('Asesores y alumnos que designe la Escuela','Utilizar el seguimiento académico con actividades reales, revisar su utilidad y aportar observaciones.')],[2.15,4.65])
sub('Acuerdos que se propone cerrar en la reunión de hoy')
for x in ['Confirmar a Gladys y Luis como enlaces del piloto y acordar una revisión semanal de 20 minutos.', 'Validar el espacio, equipos o profesionales que se reservarán, la duración de cada tipo de cita y los cierres o ausencias previstos.', 'Elegir el primer grupo de alumnos y nombrar Coordinador y Asesor, con periodo de participación y sede.', 'Reunir los formatos que hoy utiliza Fisioterapia: recepción, valoración, atención, seguimiento, cierre y evaluación de prácticas.', 'Acordar una sola lista de pendientes, con responsable, fecha y evidencia de solución.']:bullet(x)
sub('Funciones que deben permanecer claras')
p('Gladys tiene autorización para gestionar funciones y Luis para atención y agenda hasta el 31 de diciembre de 2026. Esto no los convierte automáticamente en Coordinador o Asesor académico. Dirección deberá confirmar las designaciones académicas y renovar las autorizaciones si el piloto continúa en 2027.')
page()
h('2. Ruta de trabajo propuesta')
p('Primer periodo: del 23 de noviembre al 18 de diciembre de 2026. Fechas propuestas, sujetas al calendario escolar y a la disponibilidad del equipo. No es necesario esperar nuevos desarrollos para comenzar a utilizar lo que ya está disponible.')
table(['Periodo','Acciones y responsables','Resultado a revisar'],[
('Semana 1\n23–27 noviembre','Gladys y Luis revisan el recorrido actual y validan recursos, horarios y tipos de cita. Dirección confirma grupo, ciclo y funciones académicas. TI acompaña una sesión de uso y reúne formatos faltantes.','Configuración revisada, responsables definidos y lista acordada de necesidades clínicas y académicas.'),
('Semana 2\n30 noviembre–4 diciembre','Luis opera solicitudes y citas reales por cuenta digital, teléfono y recepción. Gladys revisa dificultades. Coordinador asigna alumnos y Asesor; alumnos registran sus primeras actividades.','Primeros recorridos reales completos de agenda y primera práctica revisada con retroalimentación.'),
('Semana 3\n7–11 diciembre','El equipo usa cambios, cancelaciones y asistencia cuando se presenten. Asesores revisan y evalúan actividades. TI corrige dificultades prioritarias. Se revisa una sede externa si existe autorización.','Seguimiento continuo y mejoras comprobadas. Sin acceso externo ni prácticas inventadas.'),
('Semana 4\n14–18 diciembre','Gladys y Luis presentan resultados; Asesores aportan avance académico. Dirección y TI revisan pendientes y deciden continuar, ajustar o ampliar.','Informe breve del piloto y acuerdo para completar las funciones clínicas pendientes.')],[1.05,3.8,1.95])
sub('Recorrido de atención al público')
p('Solicitud o contacto → búsqueda o registro de la persona → propuesta de horario → aceptación expresa → cita confirmada → asistencia → seguimiento correspondiente. Por teléfono o presencialmente se registra quién solicitó o aceptó la gestión, cuándo y por qué canal.')
p('Una propuesta todavía no es una cita confirmada. Al cambiarla, la cita original se conserva hasta aceptar la alternativa. Las personas mayores podrán seguir gestionando sus citas por llamada o en recepción; el uso del móvil no será una condición para recibir atención.')
sub('Segunda etapa: completar el módulo de Fisioterapia')
p('Con los formatos revisados en la primera semana, Escuela y TI acordarán los campos y funciones que falten para valoración, plan de atención, seguimiento por sesión, documentos y cierre. TI presentará el calendario de cada entrega después de estimar ese alcance. Cada mejora deberá probarse y ser aceptada por la Escuela antes de usarse. Si esta etapa continúa en enero de 2027, se actualizarán primero las vigencias y el calendario del piloto.')
page()
h('3. Acompañamiento de las prácticas')
p('El alumno debe saber qué actividad realizará, quién lo acompaña, qué evidencia entregará y qué necesita mejorar. La aplicación apoyará el seguimiento docente antes, durante y después de cada práctica.')
for title,txt in [
('Antes de la práctica','Dirección confirma ciclo, alumno y etapa —Pasante o Practicante—. El Coordinador organiza la asignación por sede, periodo y Asesor. Se acuerdan objetivos y criterios de evaluación. El alumno ingresa con su matrícula.'),
('Durante la práctica','Pasante o Practicante registra sus actividades y las evidencias autorizadas. El Asesor revisa únicamente a sus alumnos asignados, da retroalimentación y solicita correcciones cuando proceda. Se conservan los avances.'),
('Al terminar el periodo','El Asesor evalúa las competencias con las evidencias disponibles; el Coordinador identifica pendientes dentro de su ámbito. Dirección revisa resultados y realiza el cierre del ciclo que corresponda. El fin del piloto no obliga a cerrar un ciclo académico aún vigente.')]:
 sub(title);p(txt)
p('En instituciones externas se seguirá el mismo acompañamiento, identificando sede, enlace, Asesor, alumnos y periodo. Hospital Corea-México, HRAE u otros espacios sólo se incorporarán con acuerdos y responsables confirmados. No se presupone conexión con sus sistemas ni autorización para compartir información de pacientes.')
h('4. Cómo sabremos que el piloto funciona')
for x in ['Cada solicitud tiene seguimiento; las citas conservan aceptación, cambios y resultado de asistencia. No hay reservas simultáneas del mismo recurso.', 'Se puede atender por teléfono y presencialmente sin obligar a crear una cuenta digital. Las incidencias se registran y tienen un responsable de solución.', 'Cada alumno del grupo tiene sede, periodo y Asesor. Se demuestra al menos un recorrido de registro, revisión, retroalimentación y evaluación.', 'Gladys y Luis pueden operar sus funciones; Dirección puede revisar el avance. Los alumnos consultan su propia información y los Asesores la de sus asignados.', 'La Escuela valida los formatos y funciones clínicas acordadas, y sus pendientes quedan resueltos o expresamente reprogramados antes de declarar completo el módulo.']:bullet(x)
sub('Revisión y decisión de continuidad')
p('Se propone revisar al menos cinco recorridos de atención reales y el seguimiento de tres alumnos, si el volumen y las asignaciones lo permiten. Son metas de revisión, no resultados ya alcanzados. Si faltan casos reales, se amplía el periodo sin fabricar registros.')
p('En cada revisión semanal se anotará: solicitudes sin respuesta, citas y cambios, asistencia pendiente, prácticas por revisar y dificultades reportadas. Las metas de tiempo se acordarán después de observar la primera semana. Al cierre, Dirección decidirá qué está aceptado, qué debe ajustarse y cuándo ampliar el piloto.')
p('Base del plan: convocatoria de la reunión del 20/11/2026, funciones publicadas hasta la versión 0.47.0, designaciones vigentes y horarios oficiales de www.unimodelo.edu.mx/servicios. Esta propuesta no asigna nuevas funciones ni declara terminado el expediente clínico.',False).runs[0].font.size=Pt(9)
doc.core_properties.title='Plan de trabajo — Piloto de Fisioterapia'
doc.core_properties.subject='Atención al público y acompañamiento académico — Escuela de Salud'
doc.core_properties.author='Proyecto Salud Modelo'
doc.save(OUT/'Plan_de_Trabajo_Piloto_Fisioterapia_Direccion_Salud.docx')
print(OUT/'Plan_de_Trabajo_Piloto_Fisioterapia_Direccion_Salud.docx')
