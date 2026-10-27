from pathlib import Path
import sys,re
sys.path.append('/tmp/salud-presentaciones-libs')
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
ROOT=Path(__file__).resolve().parents[2]
for key,short,school in [('salud','Salud','Escuela de Salud'),('odontologia','Odontologia','Escuela de Odontología')]:
 folder=ROOT/'entregables'/key;r=Presentation(folder/f'Primeros_Pasos_{short}_Con_Portada.pptx');added=[];summary=[]
 def box(s,x,y,w,h,c):
  sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(c);sh.line.fill.background()
 def text(s,x,y,w,h,t,size=22,color='0B2942',bold=False):
  sh=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
  p=tf.paragraphs[0];p.text=t;p.font.name='Arial';p.font.size=Pt(size);p.font.color.rgb=RGBColor.from_string(color);p.font.bold=bold
 def slide(title,label,color,cards,closing):
  s=r.slides.add_slide(r.slide_layouts[6]);added.append(r.slides._sldIdLst[-1]);s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string('FAF7F0')
  s.shapes.add_picture(str(ROOT/'frontend/public/images/Modelo.jpg'),Inches(.5),Inches(.3),height=Inches(.6))
  text(s,1.3,.36,10,.3,'UNIVERSIDAD MODELO · '+school,14,bold=True)
  box(s,.65,1.05,5.2,.4,color);text(s,.8,1.11,4.9,.28,label,13,'FFFFFF',True)
  text(s,.65,1.65,12,.6,title,31,bold=True)
  h=1.24 if len(cards)==6 else 1.55;gap=.12 if len(cards)==6 else .25
  for i,(a,b) in enumerate(cards):
   x=.65+(i%2)*6.15;y=(2.4 if len(cards)==6 else 2.65)+(i//2)*(h+gap)
   box(s,x,y,5.85,h,'FFFFFF');text(s,x+.22,y+.12,5.4,.38,a,22,color,True);text(s,x+.22,y+.53,5.4,h-.56,b,18)
  box(s,.65,6.59,12,.51,color);text(s,.87,6.69,11.55,.34,closing,18,'FFFFFF',True)
  s.notes_slide.notes_text_frame.text='Estado documentado al 27/10/2026, versión publicada 0.42.0. Fuentes: docs/DECISIONES.md, docs/BACKLOG.md, docs/CUENTAS_ESCOLARES_0_42_0.md, docs/ATENCION_AGENDA_0_41_0.md, docs/ENTREGA_0_34.md y docs/CAJA_0_39.md. Disponible no significa que todos los servicios estén configurados. No se han comprobado nuevas capturas en producción para esta presentación. Las mejoras pendientes no tienen fecha comprometida. También quedan pendientes la verificación del correo y recuperación de contraseña de usuarios de servicios, las constancias oficiales y la integración con el sistema escolar.'
  summary.extend(['## '+title,'**'+label+'**',*[f'- **{a}:** {b}' for a,b in cards],closing,''])
 slide('Lo que YA incluye la aplicación','YA DISPONIBLE','087F82',[
  ('Cuentas y contacto','Alumnos, colaboradores o ambos; correo, móvil y cambio de contraseña.'),
  ('Servicios y responsables','Servicios de cada escuela y funciones con fechas de inicio y fin.'),
  ('Solicitudes y citas','Propuestas, aceptación en cuenta o por teléfono, cambios y asistencia.'),
  ('Seguimiento de alumnos','Ciclos, prácticas, supervisión, evaluación e informes de cierre.'),
  ('Caja en efectivo','Turnos, cobros, devoluciones y revisión del dinero recibido.'),
  ('Organización del trabajo','Tareas, consultas internas, decisiones e informes semanales.')],
  'Estas funciones ya existen. Para usarlas hay que completar los datos de la escuela.')
 resources='Consultorios y profesionales de cada servicio.' if key=='salud' else 'Consultorios, sillones y profesionales de Clínica Dental.'
 slide('Lo que falta CAPTURAR para empezar','LO COMPLETA LA ESCUELA','A36A26',[
  ('Personas','Revisar cuentas, indicar alumno o colaborador y completar contacto, matrícula y carrera.'),
  ('Servicios y espacios','Confirmar lugar, horarios y contacto. '+resources),
  ('Responsables','Elegir quién atenderá la agenda y quién supervisará a los alumnos; indicar sus fechas.'),
  ('Organización académica y caja','Registrar ciclos, grupos y criterios de evaluación. Si habrá cobros, asignar sus turnos.')],
  'No requiere desarrollar otra función: se completa dentro de la aplicación actual.')
 if key=='salud':
  pending=[('Expedientes por servicio','Historia, valoraciones, evolución e indicaciones propias de cada área de Salud.'),('Documentos de atención','Consentimientos, estudios y documentos vinculados a cada atención.'),('Conexión con el trabajo académico','Relacionar completamente la atención clínica con las prácticas y evaluaciones.'),('Más opciones de comunicación y cobro','Avisos de citas por correo, SMS o WhatsApp; otros pagos y facturación.')]
 else:
  pending=[('Expediente odontológico completo','Historia, registro por diente, tratamientos, evolución, imágenes y consentimientos.'),('Materiales y laboratorio','Control de materiales, esterilización y seguimiento de trabajos de laboratorio dental.'),('Tratamiento, alumnos y presupuesto','Vincular atención, prácticas, presupuesto y saldos del tratamiento.'),('Más opciones de comunicación y cobro','Avisos de citas por correo, SMS o WhatsApp; otros pagos y facturación.')]
 slide('Lo que todavía falta DESARROLLAR','NO ESTÁ INCLUIDO TODAVÍA','B35F48',pending,
  'Podemos comenzar con cuentas, agenda y prácticas mientras se acuerdan las siguientes etapas.')
 # Keep front cover, insert the three status pages, preserve the original seven content slides.
 ids=r.slides._sldIdLst
 for el in added:ids.remove(el)
 for index,el in enumerate(added,1):ids.insert(index,el)
 for i,s in enumerate(r.slides):
  if i==0:continue
  for sh in s.shapes:
   if sh.has_text_frame and sh.top>=Inches(7.0) and re.fullmatch(r'\d+',sh.text.strip()):
    sh.text_frame.paragraphs[0].runs[0].text=f'{i+1:02}'
  if i<=3:text(s,11.95,7.16,.7,.25,f'{i+1:02}',10,'526A75')
 out=folder/f'Primeros_Pasos_{short}_Estado_Actual.pptx';r.save(out)
 check=Presentation(out);assert len(check.slides)==11
 for i,term in [(1,'YA incluye'),(2,'CAPTURAR'),(3,'DESARROLLAR')]:
  assert term in ' '.join(sh.text for sh in check.slides[i].shapes if sh.has_text_frame)
 for s in check.slides:
  for sh in s.shapes:assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=r.slide_width+100 and sh.top+sh.height<=r.slide_height+100
 (folder/f'Estado_Actual_{short}_Presentacion.md').write_text('# '+school+' — Estado de la aplicación\n\nCorte: 27 de octubre de 2026 · Versión publicada 0.42.0\n\n'+'\n\n'.join(summary)+'\n\nOtros pendientes: verificación del correo y recuperación de contraseña de usuarios de servicios; constancias oficiales e integración con el sistema escolar. La aceptación de cita no es consentimiento clínico; registrar asistencia no documenta un tratamiento. Los pendientes se priorizarán con Dirección, sin prometer fechas de entrega.\n')
 print(out)
