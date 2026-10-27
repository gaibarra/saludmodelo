"""Editable slides; generated artwork embedded unchanged. Pillow previews approximate layouts."""
from pathlib import Path
import sys
sys.path.append('/tmp/salud-presentaciones-libs')
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[2];ASSETS=Path(__file__).parent/'imagenes'
NAVY='0B2942';TEAL='087F82';CREAM='FAF7F0';MINT='DDEEE8';CORAL='D77E62';GRAY='526A75';WHITE='FFFFFF';S=90
F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def build(key,school):
 r=Presentation();r.slide_width=Inches(13.333);r.slide_height=Inches(7.5);slides=[];s=None;im=None;draw=None
 def shape(x,y,w,h,color,kind=MSO_SHAPE.RECTANGLE):
  sh=s.shapes.add_shape(kind,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(color);sh.line.fill.background()
  box=(round(x*S),round(y*S),round((x+w)*S),round((y+h)*S))
  if kind==MSO_SHAPE.OVAL:draw.ellipse(box,fill='#'+color)
  elif kind==MSO_SHAPE.ROUNDED_RECTANGLE:draw.rounded_rectangle(box,radius=14,fill='#'+color)
  else:draw.rectangle(box,fill='#'+color)
  return sh
 def text(x,y,w,h,t,size=24,color=NAVY,bold=False):
  sh=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
  ft=ImageFont.truetype(FB if bold else F,round(size*S/72));cy=y*S
  for idx,line in enumerate(t.split('\n')):
   p=tf.paragraphs[0] if idx==0 else tf.add_paragraph();p.text=line;p.font.name='Arial';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color);p.space_after=Pt(7)
   current='';lines=[]
   for word in line.split():
    trial=(current+' '+word).strip()
    if draw.textlength(trial,font=ft)>w*S and current:lines.append(current);current=word
    else:current=trial
   lines.append(current)
   for l in lines:draw.text((x*S,cy),l,font=ft,fill='#'+color);cy+=size*S/72*1.2
   cy+=7*S/72
  assert cy <= (y+h)*S+15,(t,cy,(y+h)*S)
  return sh
 def picture(name,x,y,w,h):
  path=ROOT/'frontend/public/images/Modelo.jpg' if name=='logo' else ASSETS/(name+'.png')
  source=Image.open(path);iw,ih=source.size;scale=max(w/iw,h/ih);pw,ph=iw*scale,ih*scale
  pic=s.shapes.add_picture(str(path),Inches(x),Inches(y),width=Inches(w),height=Inches(h))
  if pw>w:pic.crop_left=pic.crop_right=(pw-w)/(2*pw)
  if ph>h:pic.crop_top=pic.crop_bottom=(ph-h)/(2*ph)
  preview=ImageOps.fit(source.convert('RGB'),(round(w*S),round(h*S)));im.paste(preview,(round(x*S),round(y*S)))
 def base(dark=False,label=''):
  nonlocal s,im,draw
  s=r.slides.add_slide(r.slide_layouts[6]);bg=NAVY if dark else CREAM;s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string(bg);im=Image.new('RGB',(1200,675),'#'+bg);draw=ImageDraw.Draw(im);slides.append(im)
  picture('logo',.48,.3,.56,.56);text(1.19,.32,10,.3,'UNIVERSIDAD MODELO',13,WHITE if dark else NAVY,True);text(1.19,.66,10,.3,school,12,'B5CFCF' if dark else GRAY)
  text(.55,7.12,10,.25,label or 'Primeros pasos · Podemos avanzar por etapas',10,'B5CFCF' if dark else GRAY);text(12.12,7.08,.6,.3,f'{len(slides):02}',12,WHITE if dark else TEAL,True)
  s.notes_slide.notes_text_frame.text='Basado en Primeros Pasos de esta escuela. Ilustraciones conceptuales generadas con IA, no fotografías de personas o instalaciones reales. La recepción de solicitudes depende de configurar el servicio, responsable y recursos. La agenda no sustituye al expediente clínico.'
 def tag(x,y,t,w=2.1):
  shape(x,y,w,.43,TEAL,MSO_SHAPE.ROUNDED_RECTANGLE);text(x+.13,y+.07,w-.2,.29,t,12,WHITE,True)
 def step(n,title):
  shape(.55,1.36,.7,.7,CORAL,MSO_SHAPE.OVAL);text(.76,1.47,.45,.45,str(n),24,WHITE,True);text(1.48,1.40,10.9,.8,title,32,NAVY,True)
 def pill(x,y,w,t,c=MINT):
  shape(x,y,w,.7,c,MSO_SHAPE.ROUNDED_RECTANGLE);text(x+.17,y+.17,w-.3,.45,t,19,TEAL,True)
 # Institutional cover and purpose
 base(True,'27 de octubre de 2026')
 picture(key,6.45,1.25,6.88,4.59);shape(6.28,1.25,.17,4.59,TEAL)
 text(.65,1.65,5.55,2.0,'Escuela de\n'+('Salud' if key=='salud' else 'Odontología'),38,WHITE,True)
 shape(.65,3.78,1.15,.06,CORAL)
 text(.65,4.10,5.45,.8,'Primeros pasos',33,WHITE,True)
 text(.65,5.07,5.3,1.0,'Lo que ya tenemos\ny cómo empezar a usarlo.',23,'DDEEE8')
 text(6.75,6.06,6.0,.35,'DIRECCIÓN DE LA ESCUELA',13,'8BC9C3',True)
 director='Psic. LEÓN PINTO CARLA AMIRA' if key=='salud' else 'SOSA CORREA MARIO'
 text(6.75,6.51,6.0,.5,director,18,WHITE,True)
 # Available functions, then transition directly into capture
 base(label='YA DISPONIBLE · Funciones publicadas')
 text(.65,1.35,12,.8,'¿Qué incluye ya la aplicación?',33,NAVY,True)
 picture('equipo',.65,2.5,4.65,3.1)
 text(.75,5.85,4.5,.95,'Ahora completamos\nlos datos de la escuela.',21,TEAL,True)
 available=[('Cuentas','Alumnos, colaboradores y contacto.'),('Servicios','Funciones y responsables.'),('Agenda','Solicitudes, citas y asistencia.'),('Alumnos','Prácticas, evaluación e informes.'),('Caja','Cobros y devoluciones en efectivo.'),('Seguimiento','Tareas, decisiones e informes.')]
 for i,(title,body) in enumerate(available):
  x=5.65+(i%2)*3.55;y=2.5+(i//2)*1.38
  shape(x,y,3.35,1.23,WHITE,MSO_SHAPE.ROUNDED_RECTANGLE)
  text(x+.17,y+.12,3.0,.4,title,22,TEAL,True)
  text(x+.17,y+.65,3.0,.6,body,16,GRAY)
 s.notes_slide.notes_text_frame.text+=' Las funciones están publicadas, pero las solicitudes de cada servicio sólo se habilitan cuando se confirma el servicio y cuenta con responsable y recursos vigentes. Crear una cuenta no confirma una cita.'
 # people
 base(label='PARA EMPEZAR · Información que completa la escuela');step(1,'Primero, revisar las personas')
 picture('equipo',7.32,2.65,5.35,3.57)
 text(.75,2.65,6.15,1.1,'Empezamos con las cuentas\nque ya existen.',25,NAVY,True)
 pill(.75,3.85,1.8,'Alumno');pill(2.75,3.85,2.65,'Colaborador');pill(5.6,3.85,1.45,'Ambos')
 text(.75,4.94,6.1,1.2,'Completar nombre y contacto.\nAlumnos: correo, móvil, matrícula y carrera.',21,GRAY)
 text(.75,6.49,11.6,.45,'En «Escuelas»: revisar primero; crear sólo las cuentas que falten.',21,TEAL,True)
 # services
 base(label='PARA EMPEZAR · Información que completa la escuela');step(2,'Después, preparar los servicios')
 picture(key,.65,2.6,6.1,4.07)
 if key=='salud':
  text(7.15,2.65,5.4,1.7,'Fisioterapia · Nutrición\nReadaptación Deportiva\nPsicología · Atención Comunitaria',21,NAVY,True)
  text(7.15,4.65,5.35,2.0,'Confirmar lugar, horarios y contacto.\nRegistrar consultorios y profesionales disponibles.',22,GRAY)
 else:
  text(7.15,2.75,5.3,.75,'Clínica Dental',33,TEAL,True)
  text(7.15,3.85,5.3,1.0,'Confirmar lugar, horarios\ny contacto.',24,GRAY)
  pill(7.15,5.2,2.5,'Consultorios');pill(9.85,5.2,2.25,'Sillones');pill(7.15,6.03,4.95,'Profesionales disponibles')
 # appointments
 base(label='PARA EMPEZAR · Información que completa la escuela');step(3,'Elegir quién atenderá las solicitudes')
 text(.75,2.58,6.1,1.0,'Responsable de atención\ny agenda',29,TEAL,True)
 text(.75,3.8,5.95,1.2,'Nombrar a una persona por servicio\ne indicar las fechas de su función.',22,GRAY)
 picture('equipo',7.35,2.55,5.3,3.53)
 for x,num,verb in [(.75,'1','Revisa'),(2.75,'2','Propone'),(4.75,'3','Da seguimiento')]:
  shape(x,5.25,1.85,.85,MINT,MSO_SHAPE.ROUNDED_RECTANGLE);text(x+.12,5.34,.3,.4,num,17,TEAL,True);text(x+.49,5.35,1.24,.65,verb,14,NAVY,True)
 shape(.75,6.4,11.9,.5,TEAL,MSO_SHAPE.ROUNDED_RECTANGLE);text(.95,6.48,11.4,.35,'El usuario acepta la cita desde su cuenta o por teléfono.',19,WHITE,True)
 # academics
 base(label='PARA EMPEZAR · Información que completa la escuela');step(4,'Organizar las prácticas de los alumnos')
 picture(key,8.1,2.6,4.58,3.5)
 text(.75,2.62,6.9,.85,'En «Prácticas académicas»',27,TEAL,True)
 for x,y,n,t in [(.75,3.75,'1','Ciclo y fechas'),(4.25,3.75,'2','Servicio y grupo'),(.75,5.05,'3','Supervisor'),(4.25,5.05,'4','Actividades')]:
  shape(x,y,3.18,1.0,WHITE,MSO_SHAPE.ROUNDED_RECTANGLE);text(x+.2,y+.16,.45,.5,n,25,CORAL,True);text(x+.8,y+.24,2.25,.6,t,20,NAVY,True)
 text(.75,6.47,11.8,.55,'La escuela define qué evaluar; el supervisor revisa las prácticas.',21,TEAL,True)
 # Future development is deliberately after the complete capture sequence.
 base(label='DESARROLLO PENDIENTE · Se acordará por etapas')
 tag(.65,1.28,'NO ESTÁ INCLUIDO TODAVÍA',3.6)
 text(.65,2.00,12,.7,'¿Qué se desarrollará después?',32,NAVY,True)
 if key=='salud':
  pending=[('Expedientes por servicio','Historia, valoración, evolución e indicaciones para cada área de Salud.'),('Documentos de atención','Consentimientos, estudios y documentos ligados a cada atención.'),('Atención y aprendizaje','Unir la atención clínica con las prácticas y evaluaciones del alumno.'),('Avisos y otras formas de pago','Avisos automáticos por correo, SMS o WhatsApp; otros pagos y facturación.')]
 else:
  pending=[('Expediente dental completo','Historia, registro por diente, tratamientos, imágenes y consentimientos.'),('Materiales y laboratorio','Materiales, esterilización y seguimiento de trabajos de laboratorio dental.'),('Tratamientos y alumnos','Unir tratamientos, prácticas, presupuestos y saldos.'),('Avisos y otras formas de pago','Avisos automáticos por correo, SMS o WhatsApp; otros pagos y facturación.')]
 for i,(title,body) in enumerate(pending):
  x=.65+(i%2)*6.15;y=3.00+(i//2)*1.48
  shape(x,y,5.85,1.3,WHITE,MSO_SHAPE.ROUNDED_RECTANGLE)
  text(x+.2,y+.12,5.4,.43,title,22,CORAL,True)
  text(x+.2,y+.64,5.4,.64,body,18,GRAY)
 shape(.65,6.3,12,.55,MINT,MSO_SHAPE.ROUNDED_RECTANGLE)
 text(.85,6.42,11.5,.4,'Esto no impide comenzar hoy con cuentas, agenda y prácticas.',21,TEAL,True)
 s.notes_slide.notes_text_frame.text+=' Los avisos pendientes son automáticos por correo, SMS o WhatsApp; las llamadas manuales ya pueden registrarse. También quedan pendientes la verificación del correo y recuperación de contraseña de usuarios de servicios, constancias oficiales e integración con el sistema escolar. No se comprometen fechas. La aceptación de cita no es consentimiento clínico.'
 # closing
 base(True);picture('equipo',7.05,1.52,6.28,4.19)
 tag(.65,1.58,'EL ACUERDO PARA COMENZAR',3.48)
 text(.65,2.48,6.0,1.8,'Comencemos\ncon un paso.',40,WHITE,True)
 msg='Elegir un servicio y una persona\nque apoye con la captura.' if key=='salud' else 'Elegir una persona que apoye\ncon la captura de Clínica Dental.'
 text(.68,4.7,5.95,1.2,msg,22,'DDEEE8')
 text(7.25,6.0,5.45,.9,'Cuentas y agenda primero.\nPrácticas y caja, cuando corresponda.',19,WHITE)
 text(.68,6.20,6.1,.4,'No hace falta llenar todo el mismo día.',18,'DDEEE8')
 text(.68,6.65,6.1,.35,'plansaludmodelo.online/personal',16,'8BC9C3',True)
 s.notes_slide.notes_text_frame.text+=' Más adelante se completan los criterios de evaluación. Cada escuela conserva su información. El expediente clínico completo se desarrolla por separado.'
 path=ROOT/'entregables'/key/f'Primeros_Pasos_{"Salud" if key=="salud" else "Odontologia"}_Reestructurada.pptx';r.save(path)
 check=Presentation(path);assert len(check.slides)==8
 titles=[]
 for i,sl in enumerate(check.slides):
  for sh in sl.shapes:
   assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=r.slide_width+100 and sh.top+sh.height<=r.slide_height+100
  titles.append(' | '.join(sh.text for sh in sl.shapes if sh.has_text_frame))
 assert '¿Qué incluye ya' in titles[1]
 for i,term in [(2,'personas'),(3,'servicios'),(4,'solicitudes'),(5,'alumnos'),(6,'después'),(7,'Comencemos')]:assert term in titles[i]
 overview=Image.new('RGB',(1200,1400),'#CBD6D7')
 for i,frame in enumerate(slides):frame.thumbnail((590,332));overview.paste(frame,((i%2)*600,(i//2)*350))
 overview.save(Path(__file__).parent/f'Vista_reestructurada_{key}.png');print(path)
build('salud','Escuela de Salud');build('odontologia','Escuela de Odontología')
