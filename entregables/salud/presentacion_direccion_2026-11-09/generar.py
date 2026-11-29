"""Editable PowerPoint and visual PDF from one layout; conceptual existing illustrations."""
from pathlib import Path
import sys, textwrap
sys.path.insert(0,'/home/gaibarra/plandetrabajo/.tools/presentation-libs')
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
ASSETS=ROOT/'entregables/presentaciones_primeros_pasos/imagenes'
NAVY='0B2942';TEAL='087F82';CREAM='FAF7F0';MINT='DDEEE8';CORAL='D77E62';GRAY='526A75';WHITE='FFFFFF';S=120
F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
r=Presentation();r.slide_width=Inches(13.333);r.slide_height=Inches(7.5)
frames=[];notes=[];sl=None;im=None;draw=None

def box(x,y,w,h,c,rounded=False):
 sh=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(c);sh.line.fill.background()
 rect=(round(x*S),round(y*S),round((x+w)*S),round((y+h)*S))
 if rounded:draw.rounded_rectangle(rect,radius=15,fill='#'+c)
 else:draw.rectangle(rect,fill='#'+c)
 return sh

def text(x,y,w,h,t,size=24,c=NAVY,b=False):
 sh=sl.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
 font=ImageFont.truetype(FB if b else F,round(size*S/72));lines=[]
 for para in t.split('\n'):
  current=''
  for word in para.split():
   trial=(current+' '+word).strip()
   if draw.textlength(trial,font=font)>w*S and current:lines.append(current);current=word
   else:current=trial
  lines.append(current)
 # Deliberate fixed line breaks match visual PDF and editable slides.
 for i,line in enumerate(lines):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='DejaVu Sans';p.font.size=Pt(size);p.font.bold=b;p.font.color.rgb=RGBColor.from_string(c);p.space_after=Pt(3);p.line_spacing=1.12
  draw.text((x*S,(y+i*(size*1.12+3)/72)*S),line,font=font,fill='#'+c)
 assert len(lines)*(size*1.12+3)/72 <= h+.08,(len(frames),t,h,len(lines))
 return sh

def picture(name,x,y,w,h):
 p=ROOT/'frontend/public/images/Modelo.jpg' if name=='logo' else ASSETS/(name+'.png')
 source=Image.open(p);iw,ih=source.size;scale=max(w/iw,h/ih);pw,ph=iw*scale,ih*scale
 pic=sl.shapes.add_picture(str(p),Inches(x),Inches(y),width=Inches(w),height=Inches(h))
 if pw>w:pic.crop_left=pic.crop_right=(pw-w)/(2*pw)
 if ph>h:pic.crop_top=pic.crop_bottom=(ph-h)/(2*ph)
 im.paste(ImageOps.fit(source.convert('RGB'),(round(w*S),round(h*S))),(round(x*S),round(y*S)))

def base(title='',eyebrow='01 · ACOMPAÑAMIENTO ACADÉMICO',dark=False,note=''):
 global sl,im,draw
 sl=r.slides.add_slide(r.slide_layouts[6]);bg=NAVY if dark else CREAM;sl.background.fill.solid();sl.background.fill.fore_color.rgb=RGBColor.from_string(bg)
 im=Image.new('RGB',(1600,900),'#'+bg);draw=ImageDraw.Draw(im);frames.append(im)
 picture('logo',.48,.3,.54,.54);text(1.17,.3,10,.28,'UNIVERSIDAD MODELO · ESCUELA DE SALUD',12,WHITE if dark else NAVY,True)
 text(1.17,.63,10,.25,eyebrow,10,'A9D6D1' if dark else TEAL)
 if title:text(.65,1.2,12,1.18,title,31,WHITE if dark else NAVY,True)
 text(.65,7.08,11,.25,'Dirección de la Escuela de Salud · Noviembre de 2026',10,'A9D6D1' if dark else GRAY)
 text(12.1,7.06,.7,.3,f'{len(frames):02}',12,WHITE if dark else TEAL,True)
 sl.notes_slide.notes_text_frame.text=note+'\nIlustraciones conceptuales; no representan instalaciones ni personas reales. Fuente: funciones documentadas hasta 0.46.0 y definiciones del usuario del 9 de noviembre de 2026. Los ajustes de roles y catálogo están publicados en 0.46.0; los nombramientos y la operación requieren configuración institucional. Los programas adicionales están pendientes de definición detallada.'
 notes.append((title or 'Portada',note))

def card(x,y,w,h,title,body,num=None):
 box(x,y,w,h,WHITE,True)
 if num:text(x+.2,y+.2,.8,.5,num,24,CORAL,True)
 tx=x+.2+(0.7 if num else 0);tw=w-.4-(.7 if num else 0)
 text(tx,y+.2,tw,.8,title,22,TEAL,True)
 text(x+.2,y+1.13,w-.4,h-1.23,body,18,GRAY)

def banner(t,y=6.25):
 box(.65,y,12,.55,TEAL,True);text(.85,y+.12,11.6,.38,t,18,WHITE,True)

base(eyebrow='PRESENTACIÓN DE DIRECCIÓN A SUS COLABORADORES',dark=True,note='Hoy quiero invitarles a participar en un proyecto compartido: acompañar mejor a nuestros alumnos y organizar la atención al público. Lo construiremos con la experiencia de todos, en coordinación con la Dirección de Tecnología de la Información, a cargo del Ing. Eduardo Antonio Iza López.')
picture('salud',6.9,1.3,6.43,4.6)
text(.65,1.5,6,2.3,'Formar, atender\ny construir\njuntos.',37,WHITE,True)
box(.65,4.03,1.1,.07,CORAL)
text(.65,4.35,5.9,1.55,'Acompañamiento académico y atención al público: un proyecto que construimos entre todos.',23,MINT)
text(.65,6.25,11.8,.35,'Psic. LEÓN PINTO CARLA AMIRA · Directora de la Escuela de Salud',17,WHITE,True)

base('Dos ámbitos de trabajo. Un proyecto compartido.',eyebrow='EL PROPÓSITO DE NUESTRA ESCUELA',note='Presentaremos dos ámbitos distintos. El primero es el acompañamiento académico de Pasantes y Practicantes. El segundo es la atención al público en general: cuentas, solicitudes, citas y seguimiento. Ambos requieren que quienes realizan el trabajo participen en el desarrollo, junto con Dirección de Salud y la Dirección de Tecnología de la Información.')
card(.65,2.6,5.85,3.05,'01 · Acompañamiento académico','Docentes y alumnos: prácticas, orientación, evaluación y avance.')
card(6.8,2.6,5.85,3.05,'02 · Atención al público','Personas usuarias y servicios: solicitudes, citas y seguimiento.')
banner('03 · Desarrollo participativo, en coordinación con Tecnología de la Información.')

base('Nuestra meta: que cada alumno se sienta acompañado',note='Como Dirección, queremos saber dónde está cada alumno, quién lo acompaña y cuál es su siguiente paso. Para el docente, queremos un lugar sencillo para orientar y dar seguimiento. Para el alumno, claridad sobre lo que debe hacer y cómo puede mejorar.')
picture('equipo',.65,2.6,5.25,3.5)
for y,title,body in [(2.6,'Cercanía','Un Asesor identificado durante la práctica.'),(3.85,'Claridad','Actividades, criterios y observaciones a la vista.'),(5.1,'Continuidad','Seguimiento en la Escuela y en instituciones externas.')]:
 text(6.4,y,6.1,.45,title,24,TEAL,True);text(6.4,y+.5,6.0,.75,body,19,GRAY)

base('Una misma ruta, de principio a fin',note='El acompañamiento no termina al asignar una sede. Proponemos una ruta completa: organizar, realizar y registrar, revisar, orientar, corregir y evaluar. Al cierre conservamos el avance y las observaciones. El registro de horas por sí mismo no acredita el desempeño.')
steps=[('Organizar','Unidad, periodo y Asesor.'),('Registrar','Actividad realizada y evidencia.'),('Acompañar','Revisión y orientación del Asesor.'),('Mejorar','Observaciones y correcciones.'),('Evaluar','Criterios claros y evidencia revisada.'),('Cerrar','Avance e informe del periodo.')]
for i,(t,b) in enumerate(steps):
 x=.65+(i%3)*4.08;y=2.5+(i//3)*1.75
 box(x,y,3.83,1.5,WHITE,True);text(x+.18,y+.18,.45,.4,str(i+1),24,CORAL,True);text(x+.75,y+.2,2.9,.4,t,23,TEAL,True);text(x+.18,y+.78,3.45,.6,b,17,GRAY)
banner('Cada revisión ayuda al alumno a dar su siguiente paso.',6.23)

base('Cuatro roles para trabajar en equipo',eyebrow='ORGANIZACIÓN ACADÉMICA DE SALUD',note='Estos son los cuatro roles académicos acordados. El Coordinador organiza y consulta sólo su ámbito. El Asesor acompaña y evalúa únicamente a sus alumnos asignados. Pasante y Practicante registran y consultan su propio trabajo; se distinguen por la etapa formativa. Dirección conserva la administración. Los nombramientos los define la Escuela: ninguna cuenta recibe un rol automáticamente. Las tareas operativas, como atender solicitudes, se autorizan por separado.')
for i,(t,b) in enumerate([('Coordinador','Organiza las prácticas y consulta el avance de su ámbito.'),('Asesor','Orienta, revisa y evalúa a sus alumnos asignados.'),('Pasante','Registra su trabajo, recibe orientación y sigue su avance.'),('Practicante','Registra sus actividades, atiende observaciones y mejora.')]):
 card(.65+i*3.05,2.6,2.87,3.52,t,b)
text(.85,6.38,11.8,.48,'Dirección conserva la administración y define los nombramientos.',20,TEAL,True)

base('La Escuela también es un espacio de práctica',eyebrow='NUESTRAS UNIDADES',note='Usaremos las denominaciones oficiales. La Unidad de atención en Fisioterapia y Rehabilitación es nuestro ámbito de Fisioterapia. La Unidad de Servicios Comunitarios comprende Psicología y también Nutrición. Conservamos el Consultorio de Nutrición y Readaptación Deportiva como servicios ya registrados; Nutrición es un servicio con dos sedes: la Universidad, en el Consultorio de Nutrición, y la Unidad de Servicios Comunitarios, conforme a la aclaración de la Directora. Cada unidad necesita responsables y asignaciones reales.')
practice_services=[
 ('Unidad de atención en Fisioterapia y Rehabilitación','Práctica y acompañamiento.'),
 ('Nutrición','Universidad · Consultorio de Nutrición'),
 ('Readaptación Deportiva','Práctica con orientación docente.'),
 ('Psicología','Unidad de Servicios Comunitarios'),
 ('Nutrición','Unidad de Servicios Comunitarios'),
 ('Atención Comunitaria','Unidad de Servicios Comunitarios'),
]
for i,(title,body) in enumerate(practice_services):
 x=.65+(i%3)*4.08;y=2.45+(i//3)*1.92
 box(x,y,3.83,1.75,WHITE,True)
 box(x+.2,y+.16,.52,.045,TEAL if i<3 else CORAL)
 text(x+.2,y+.31,3.43,1.03,title,18,TEAL,True)
 text(x+.2,y+1.24,3.43,.47,body,14,GRAY)
text(.8,6.43,11.8,.45,'En cada servicio: actividades, un Asesor y seguimiento del aprendizaje.',19,TEAL,True)

base('Los programas también forman parte del proyecto',eyebrow='01 · COORDINACIÓN ACADÉMICA Y CIENCIAS DEL DEPORTE',note='La Directora solicita incorporar los programas de Coordinación Académica de la Escuela de Salud y los del Laboratorio de Ciencias del Deporte. Los incluimos expresamente en el alcance del proyecto. Cada equipo aportará los nombres de sus programas, actividades, participantes, responsables y necesidades para integrarlos con Dirección de Salud y Tecnología de la Información. No se inventa el listado de programas, ni se supone que todos sean servicios abiertos al público o que ya tengan módulos específicos publicados.')
for x,title,body in [(.65,'Programas de Coordinación Académica','Escuela de Salud'),(6.8,'Programas del Laboratorio de Ciencias del Deporte','Actividades y seguimiento propios de cada programa')]:
 box(x,2.55,5.85,3.15,WHITE,True)
 text(x+.25,2.85,5.35,1.45,title,25,TEAL,True)
 text(x+.25,4.6,5.35,.9,body,21,GRAY)
banner('Cada equipo aporta sus programas y necesidades para incorporarlos.')

base('Fuera de la Escuela, seguimos acompañando',eyebrow='PRÁCTICAS EN INSTITUCIONES EXTERNAS',note='La visión es que el alumno mantenga el vínculo con la Escuela durante sus prácticas externas. Incluimos Hospital Corea-México y HRAE, además de la posibilidad de incorporar otros espacios externos que defina la Escuela. El catálogo no queda limitado a estos dos hospitales. Antes de iniciar cada periodo se deben confirmar el enlace de la institución, los acuerdos, el Asesor, las actividades y los criterios. No se afirma que existan convenios activos, sistemas hospitalarios conectados o acceso ya concedido al personal externo.')
external_spaces=[('COREA–MÉXICO','Unidad de atención, enseñanza e investigación Hospital Corea-México'),('HRAE','Unidad de Atención, enseñanza e investigación HRAE\nHospital Regional de Alta Especialidad'),('OTROS ESPACIOS','Otras instituciones y espacios externos que la Escuela incorpore.')]
for i,(short,name) in enumerate(external_spaces):
 x=.65+i*4.08
 box(x,2.55,3.83,3.5,WHITE,True)
 text(x+.23,2.87,3.37,.5,short,22,TEAL,True)
 text(x+.23,3.65,3.37,2.13,name,19,NAVY,True)
banner('Una ruta abierta a nuevos espacios, con acompañamiento y acuerdos claros.')

base('El Asesor orienta; el alumno mejora',note='Una observación útil debe ayudar al alumno a mejorar. El Asesor revisa lo registrado, señala qué necesita precisión y recibe la corrección. Cuando la evidencia es suficiente, valida y evalúa. La aplicación conserva ese recorrido para dar continuidad al acompañamiento, incluso cuando necesitamos revisar lo ocurrido semanas atrás.')
picture('equipo',8.3,2.65,4.35,2.9)
for i,(t,b) in enumerate([('Revisar','Consultar la actividad y su evidencia.'),('Orientar','Dar una observación concreta.'),('Dar seguimiento','Recibir la corrección y valorar el avance.')]):
 y=2.55+i*1.18;text(.75,y,.5,.5,str(i+1),28,CORAL,True);text(1.45,y,6.4,.45,t,23,TEAL,True);text(1.45,y+.5,6.4,.6,b,18,GRAY)
text(8.45,5.85,4.1,.9,'La retroalimentación también forma.',22,TEAL,True)

base('Pasantes y Practicantes: claridad para avanzar',note='Queremos que nuestros alumnos entren y encuentren lo que les corresponde: dónde están asignados, a quién acudir, qué deben registrar y qué observaciones necesitan atender. Su usuario es la matrícula. El espacio personal ya permite consultar prácticas, evaluaciones y avance; el rol formal se registrará según la etapa que confirme la Escuela.')
for i,(t,b) in enumerate([('Sé qué me corresponde','Unidad, periodo, actividades y Asesor.'),('Puedo mostrar mi trabajo','Registro de actividades y evidencia.'),('Sé cómo mejorar','Observaciones, correcciones y evaluación.')]):
 card(.65+i*4.08,2.6,3.83,3.45,t,b)
banner('Un espacio propio para aprender con responsabilidad.')

base('Coordinación con una visión clara',note='El Coordinador necesita ver lo que corresponde a sus unidades: alumnos asignados, prácticas por revisar y avance. Su mirada permite detectar dónde hace falta acompañamiento y organizar la siguiente acción. Sólo las participaciones validadas cuentan como horas validadas; no confundimos registro, revisión y evaluación. El cierre formal del ciclo se conserva en Dirección.')
card(.65,2.55,3.83,3.5,'Organizar','Asignar unidad, periodo, grupo y Asesor dentro de su ámbito.')
card(4.73,2.55,3.83,3.5,'Dar seguimiento','Consultar prácticas, observaciones y resultados autorizados.')
card(8.81,2.55,3.83,3.5,'Actuar a tiempo','Identificar pendientes y acordar el siguiente paso con el equipo.')
banner('Más claridad para acompañar y tomar decisiones.')

base('Atención al público en general',eyebrow='02 · ORGANIZACIÓN DE LOS SERVICIOS',note='Este apartado corresponde a las personas que solicitan nuestros servicios, independientemente de las prácticas académicas. La aplicación les permite crear su cuenta, elegir uno o varios servicios disponibles y consultar sus solicitudes y citas. La misma cuenta sirve para Salud y Odontología, pero cada escuela conserva su atención y permisos separados. Crear la cuenta o enviar una solicitud todavía no confirma una cita.')
picture('salud',.65,2.6,5.2,3.47)
text(6.3,2.6,6.2,.9,'Más facilidad para solicitar atención',24,TEAL,True)
text(6.3,3.5,6.0,2.1,'Crear una cuenta.\nElegir los servicios disponibles.\nEnviar una solicitud por servicio.\nConsultar respuestas y citas.',22,GRAY)
text(6.3,5.95,6.0,.8,'La persona conoce el estado de su solicitud.',22,TEAL,True)

base('Servicios de Salud para nuestra comunidad',eyebrow='02 · CATÁLOGO DE ATENCIÓN AL PÚBLICO',note='Presentamos el catálogo de Salud con las denominaciones indicadas por Dirección. La Unidad de Servicios Comunitarios incluye Psicología y Nutrición; Se presenta Nutrición como un servicio con dos sedes: Universidad (Consultorio de Nutrición) y Unidad de Servicios Comunitarios. Atención Comunitaria y Readaptación Deportiva también forman parte del catálogo. Esta lámina presenta los servicios, no afirma que todos reciban solicitudes en la aplicación. Al 9 de noviembre, únicamente Fisioterapia tiene recepción activa. Los demás requieren completar responsables y recursos; Nutrición en la sede comunitaria y los nombres oficiales ya están incorporados en el catálogo publicado. El usuario pidió limitar este cambio a mencionarlos en la presentación, sin activar servicios.')
health_services=[('Unidad de atención en Fisioterapia y Rehabilitación','Movimiento y rehabilitación.'),('Nutrición','Universidad · Consultorio de Nutrición'),('Readaptación Deportiva','Seguimiento de la actividad física.'),('Psicología','Unidad de Servicios Comunitarios.'),('Nutrición','Unidad de Servicios Comunitarios.'),('Atención Comunitaria','Unidad de Servicios Comunitarios.')]
for i,(t,b) in enumerate(health_services):
 x=.65+(i%3)*4.08;y=2.4+(i//3)*1.95
 box(x,y,3.83,1.8,WHITE,True)
 text(x+.18,y+.16,3.47,1.03,t,18,TEAL,True)
 text(x+.18,y+1.2,3.47,.6,b,15,GRAY)
text(.85,6.39,11.6,.6,'Recepción de solicitudes por etapas, con responsables y recursos reales.',18,TEAL,True)

base('De la solicitud a la cita, con seguimiento',eyebrow='02 · RECORRIDO DE LA PERSONA USUARIA',note='El recorrido inicia con una solicitud concreta. El equipo revisa la información y puede pedir una aclaración. Después propone fecha, hora y sede. La persona acepta desde su cuenta o el responsable registra la aceptación expresa obtenida por teléfono. La cita queda confirmada y posteriormente se registra asistencia. Las cancelaciones, cambios y propuestas vencidas mantienen historial. La asistencia no equivale a atención clínica realizada.')
public_steps=[('Solicitar','Elegir servicio y disponibilidad.'),('Revisar','Atender la solicitud y aclarar dudas.'),('Proponer','Definir fecha, hora y sede.'),('Aceptar','Desde la cuenta o por teléfono.'),('Confirmar','Conservar la cita y su aceptación.'),('Dar seguimiento','Asistencia, cambios e historial.')]
for i,(t,b) in enumerate(public_steps):
 x=.65+(i%3)*4.08;y=2.5+(i//3)*1.75
 box(x,y,3.83,1.5,WHITE,True);text(x+.18,y+.18,.45,.4,str(i+1),24,CORAL,True);text(x+.75,y+.2,2.9,.4,t,22,TEAL,True);text(x+.18,y+.78,3.45,.6,b,17,GRAY)
banner('Cada servicio revisa y atiende sus propias solicitudes.',6.23)

base('¿Qué procesos nos ayuda a automatizar?',eyebrow='02 · MENOS SEGUIMIENTO DISPERSO, MÁS CLARIDAD',note='Ya hay automatización útil: las solicitudes se organizan por estado y los pendientes se muestran al personal autorizado. Las propuestas reservan temporalmente los recursos, se impiden solapamientos y al vencer se libera el horario para una nueva revisión. Se conserva quién realizó cada acción y cuándo. La aplicación no elige ni confirma una cita por su cuenta: la propuesta requiere intervención del responsable y aceptación del usuario. Los avisos están dentro de la cuenta; correo, SMS y WhatsApp automáticos no están incluidos.')
card(.65,2.55,3.83,3.55,'Ordena pendientes','Solicitudes por revisar, respuestas y citas, según la función de cada persona.')
card(4.73,2.55,3.83,3.55,'Cuida los horarios','Reserva temporal, control de coincidencias y liberación al vencer.')
card(8.81,2.55,3.83,3.55,'Conserva el seguimiento','Estados, aceptación, cambios y registro de quién intervino y cuándo.')
banner('El equipo decide y acompaña; la aplicación organiza y da continuidad.')

base('Un servicio listo para recibir y responder',eyebrow='02 · EQUIPO Y CONDICIONES DE OPERACIÓN',note='Para recibir solicitudes reales, cada servicio debe estar confirmado, tener responsable de atención y agenda vigente y recursos configurados. Esa es una función operativa, distinta de los cuatro roles académicos. La persona responsable revisa, propone y registra el seguimiento; la persona usuaria acepta o pide otra opción. La Escuela define recursos y responsables reales. Las llamadas se registran manualmente; no se hacen ni se graban automáticamente.')
card(.65,2.55,3.83,3.45,'La Escuela prepara','Servicio, sede, recursos y responsable de atención y agenda.')
card(4.73,2.55,3.83,3.45,'El equipo responde','Revisa, aclara, propone un horario y registra el seguimiento.')
card(8.81,2.55,3.83,3.45,'La persona participa','Acepta la propuesta, pide otra opción o comunica un cambio.')
text(.85,6.25,11.6,.75,'Atención al público y prácticas académicas: dos procesos con seguimiento propio.',18,TEAL,True)

base('La aplicación se construye con todos',eyebrow='03 · DESARROLLO PARTICIPATIVO',note='Esta es la idea central de la invitación: necesitamos que todos participen en el desarrollo. Cada área aporta su experiencia, explica sus procesos reales, prueba y señala qué debe mejorar. Dirección de Salud articula las necesidades y prioridades de la Escuela. Trabajaremos en coordinación con la Dirección de Tecnología de la Información, a cargo del Ing. Eduardo Antonio Iza López, para convertir las necesidades en mejoras, probarlas y validar su funcionamiento con quienes las usarán. No se asignan aquí plazos ni se atribuyen aprobaciones técnicas no recibidas.')
text(.75,2.5,11.9,.8,'En coordinación con la Dirección de Tecnología de la Información',24,TEAL,True)
text(.75,3.25,11.8,.5,'A cargo del Ing. Eduardo Antonio Iza López',23,NAVY,True)
for i,(t,b) in enumerate([('Aportar','Explicar necesidades y procesos reales.'),('Probar','Usar los avances y compartir observaciones.'),('Mejorar','Priorizar y validar los cambios juntos.')]):
 x=.65+i*4.08;box(x,4.15,3.83,1.65,WHITE,True);text(x+.2,4.35,3.43,.45,t,23,TEAL,True);text(x+.2,4.95,3.43,.7,b,18,GRAY)
banner('La experiencia de cada colaborador es parte del desarrollo.')

base('Tenemos una base para comenzar',eyebrow='03 · AVANCE Y SIGUIENTES PASOS',note='Distingamos disponibilidad de puesta en marcha. Ya existen cuentas, espacio del alumno, prácticas, revisión, evaluación e informes, además de agenda y pendientes del personal. Ya se publicaron los cuatro roles académicos y los nombres oficiales de unidades, con los ámbitos externos. Falta que la Escuela capture nombramientos y asignaciones reales. La relación con instituciones externas requiere acuerdos; no incluye interconexión hospitalaria ni expediente clínico completo.')
card(.65,2.55,3.83,3.9,'Ya disponible','Cuentas y espacio del alumno.\nPrácticas y observaciones.\nEvaluaciones e informes.\nAgenda y pendientes.')
card(4.73,2.55,3.83,3.9,'Ya incorporado','Cuatro roles de Salud.\nNombres oficiales.\nNutrición comunitaria.\nÁmbitos externos.')
card(8.81,2.55,3.83,3.9,'Por poner en marcha','Confirmar unidades.\nNombrar al equipo.\nAsignar alumnos.\nAcordar criterios y enlaces externos.')

base('Comencemos participando, en ambos ámbitos',eyebrow='03 · ACUERDOS PARA AVANZAR JUNTOS',note='Propongo comenzar con un grupo académico acompañado y un servicio preparado para atender al público. Cada equipo compartirá qué funcionó y qué necesita mejorar. Dirección de Salud reunirá las prioridades y las revisaremos en coordinación con la Dirección de Tecnología de la Información, a cargo del Ing. Eduardo Antonio Iza López. Ampliaremos por etapas con la experiencia de quienes usan la aplicación.')
for i,(t,b) in enumerate([('Acompañar','Un grupo de alumnos, su unidad y su Asesor.'),('Atender','Un servicio con responsable y recursos reales.'),('Construir','Probar, aportar y revisar mejoras con Tecnología de la Información.')]):
 card(.65+i*4.08,2.6,3.83,3.45,t,b,str(i+1))
banner('No hace falta llenar todo el mismo día.')

base(eyebrow='INVITACIÓN DE DIRECCIÓN',dark=True,note='Les invito a hacer nuestro este proyecto y a participar activamente en su desarrollo. Queremos acompañar mejor a los alumnos y organizar mejor la atención al público. La experiencia de cada colaborador es indispensable. Dirección de Salud y la Dirección de Tecnología de la Información, a cargo del Ing. Eduardo Antonio Iza López, son la coordinación para avanzar juntos por etapas.')
picture('equipo',7.5,1.5,5.83,3.88)
text(.65,1.65,6.7,2.3,'Esta aplicación\nla construimos\nentre todos.',39,WHITE,True)
text(.68,4.6,6.2,1.2,'Para acompañar mejor a nuestros alumnos y atender mejor a nuestra comunidad.',24,MINT)
text(7.75,5.72,4.95,1.2,'Escuela de Salud\ny Tecnología de la Información',23,WHITE,True)
text(.68,6.28,6.3,.4,'Un equipo. Una ruta compartida.',22,'A9D6D1',True)

pptx=OUT/'Direccion_Salud_Formacion_Atencion_Desarrollo.pptx';r.save(pptx)
for i,frame in enumerate(frames):frame.save(OUT/f'diapositiva_{i+1:02}.png')
frames[0].save(OUT/'Direccion_Salud_Formacion_Atencion_Desarrollo.pdf',save_all=True,append_images=frames[1:],resolution=120)
thumb=Image.new('RGB',(1200,((len(frames)+2)//3)*240),'#CBD6D7')
for i,frame in enumerate(frames):
 t=frame.copy();t.thumbnail((390,220));thumb.paste(t,((i%3)*400,(i//3)*240))
thumb.save(OUT/'Vista_general.png')
(OUT/'Guion_Directora.md').write_text('# Guion para la Directora de la Escuela de Salud\n\n'+ '\n\n'.join(f'## {i+1}. {title}\n\n{note}' for i,(title,note) in enumerate(notes))+'\n')
check=Presentation(pptx);assert len(check.slides)==20
for s in check.slides:
 for sh in s.shapes:assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=r.slide_width+200 and sh.top+sh.height<=r.slide_height+200
print(pptx)
