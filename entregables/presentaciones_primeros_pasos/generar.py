from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image, ImageDraw, ImageFont
import textwrap
ROOT=Path(__file__).resolve().parents[2]
LOGO=ROOT/'frontend/public/images/Modelo.jpg'
NAVY='09264A';TEAL='087F82';MUTED='536776';BG='F3F7F8';WHITE='FFFFFF';PALE='E4F2F0'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SCALE=90

def make(key,school):
 r=Presentation();r.slide_width=Inches(13.333);r.slide_height=Inches(7.5)
 previews=[];s=None;canvas=None;draw=None
 def rect(x,y,w,h,c):
  shape=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));shape.fill.solid();shape.fill.fore_color.rgb=RGBColor.from_string(c);shape.line.fill.background()
  draw.rectangle((x*SCALE,y*SCALE,(x+w)*SCALE,(y+h)*SCALE),fill='#'+c)
 def txt(x,y,w,h,t,size=24,c=NAVY,bold=False):
  shape=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=shape.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
  font=ImageFont.truetype(BOLD if bold else FONT,round(size*SCALE/72));cy=y*SCALE
  for i,line in enumerate(t.split('\n')):
   p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Arial';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(c);p.space_after=Pt(9)
   words=line.split();lines=[];current=''
   for word in words:
    trial=(current+' '+word).strip()
    if draw.textlength(trial,font=font)>w*SCALE and current:lines.append(current);current=word
    else:current=trial
   lines.append(current)
   for item in lines:draw.text((x*SCALE,cy),item,font=font,fill='#'+c);cy+=size*SCALE/72*1.22
   cy+=9*SCALE/72
  assert cy<= (y+h)*SCALE+14, (t,cy,(y+h)*SCALE)
 def new(title,eyebrow,note=''):
  nonlocal s,canvas,draw
  s=r.slides.add_slide(r.slide_layouts[6]);canvas=Image.new('RGB',(1200,675),'#'+BG);draw=ImageDraw.Draw(canvas);previews.append(canvas)
  s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string(BG)
  rect(0,0,13.333,1.05,WHITE);s.shapes.add_picture(str(LOGO),Inches(.55),Inches(.16),height=Inches(.72))
  im=Image.open(LOGO).convert('RGB');im.thumbnail((65,65));canvas.paste(im,(50,14))
  txt(1.45,.21,10,.45,'UNIVERSIDAD MODELO',18,bold=True);txt(1.45,.60,10,.35,school,14,c=MUTED)
  txt(.65,1.35,12,.4,eyebrow.upper(),16,c=TEAL,bold=True);txt(.65,1.97,12,1.05,title,34,bold=True)
  txt(.65,7.03,11,.3,'Primeros pasos · '+school,11,c=MUTED);txt(12.05,7.03,.6,.3,str(len(r.slides)),11,c=MUTED)
  s.notes_slide.notes_text_frame.text=note or 'Guía breve basada en Primeros Pasos. Utilizar información real de la escuela; no asigna responsables automáticamente.'
 def band(text):
  rect(.65,5.97,12,.72,PALE);txt(.90,6.12,11.5,.45,text,20,c=TEAL,bold=True)
 def card(x,y,w,title,body):
  rect(x,y,w,1.28,WHITE);rect(x,y,.055,1.28,TEAL);txt(x+.22,y+.15,w-.44,.45,title,23,bold=True);txt(x+.22,y+.70,w-.44,.5,body,19,c=MUTED)
 new('Primeros pasos para usar la aplicación','Podemos avanzar por etapas','Presentación de acompañamiento. La aplicación ya ofrece las funciones descritas; cada escuela debe completar sus datos y responsables. No es necesario capturar todo el mismo día.')
 txt(.68,4.00,11.8,1.15,'Ya podemos organizar cuentas, citas\ny prácticas de alumnos.',28)
 band('Ahora vamos a completar la información de nuestra escuela.')
 new('¿Qué podemos hacer ya?','La aplicación está disponible','Para recibir solicitudes se requiere confirmar el servicio, nombrar al responsable de agenda y registrar los recursos disponibles. El expediente clínico completo no forma parte de esta guía.')
 card(.65,3.15,5.85,'Personas','Alumnos, colaboradores y contacto.')
 card(6.8,3.15,5.85,'Citas','Solicitudes, horarios y asistencia.')
 card(.65,4.65,5.85,'Prácticas','Actividades, revisión e informes.')
 card(6.8,4.65,5.85,'Caja','Cobros en efectivo, si corresponde.')
 new('Revisar las personas','Paso 1 · En «Escuelas»')
 txt(.85,3.15,11.5,2.5,'• Revisar las cuentas que ya existen.\n• Indicar: alumno, colaborador o ambos.\n• Completar nombres y datos de contacto.\n• Para alumnos: correo, móvil, matrícula y carrera.',24)
 band('Si la persona ya tiene cuenta, usamos esa misma.')
 new('Revisar los servicios','Paso 2 · Confirmar lo que tenemos')
 if key=='salud':
  txt(.85,3.08,11.5,1.15,'Fisioterapia · Nutrición · Readaptación Deportiva\nPsicología · Atención Comunitaria',23,bold=True)
  txt(.85,4.48,11.5,1.3,'Confirmar lugar, horarios y contacto.\nRegistrar consultorios y profesionales disponibles.',24)
 else:
  txt(.85,3.15,11.5,.7,'Clínica Dental',30,c=TEAL,bold=True)
  txt(.85,4.2,11.5,1.4,'Confirmar lugar, horarios y contacto.\nRegistrar consultorios, sillones y profesionales disponibles.',24)
 band('Capturamos lo que realmente está disponible.')
 new('Elegir quién atenderá las solicitudes','Paso 3 · Una persona responsable por servicio','Registrar la función Responsable de atención y agenda e indicar desde cuándo y hasta cuándo. Una llamada sin respuesta no confirma la cita. El rol de agenda no otorga acceso al expediente clínico.')
 txt(.85,3.05,11.5,1.05,'Nombrar al «Responsable de atención y agenda»\ne indicar desde cuándo y hasta cuándo tendrá esa función.',23)
 for x,num,title in [( .85,'1','Revisa la solicitud'),(4.95,'2','Propone un horario'),(9.05,'3','Registra asistencia')]:
  rect(x,4.45,3.4,1.13,WHITE);txt(x+.18,4.60,.5,.6,num,28,c=TEAL,bold=True);txt(x+.75,4.62,2.5,.8,title,21)
 band('El usuario acepta la cita desde su cuenta o por teléfono.')
 new('Organizar a los alumnos','Paso 4 · En «Prácticas académicas»','Registrar el ciclo con sus fechas. Cada alumno requiere servicio, grupo y supervisor autorizado. La revisión de prácticas no constituye acreditación escolar automática.')
 txt(.85,3.12,11.5,1.5,'Registrar el ciclo y sus fechas.\nAsignar a cada alumno su servicio, grupo y supervisor.',26)
 rect(.85,4.85,5.5,.85,WHITE);txt(1.05,5.06,5.1,.5,'El alumno registra sus actividades.',21)
 rect(6.65,4.85,5.8,.85,WHITE);txt(6.85,5.06,5.4,.5,'El supervisor las revisa.',21)
 band('Así podremos conocer el avance de cada alumno.')
 new('Empecemos con lo esencial','Nuestro primer acuerdo','Cada escuela conserva su propia información. Esta etapa organiza el trabajo y la atención; el expediente clínico completo se desarrollará por separado. Los criterios de evaluación y la asignación de caja pueden completarse después.')
 first='Elegir un servicio y una persona\nque apoye con la captura.' if key=='salud' else 'Elegir una persona que apoye\ncon la captura de Clínica Dental.'
 txt(.85,3.07,11.5,1.10,first,28,bold=True)
 txt(.85,4.45,11.5,1.1,'Primero: cuentas y agenda.\nDespués: prácticas, evaluación y caja, si corresponde.',23)
 band('No es necesario llenar todo el mismo día.')
 txt(.85,6.73,11.5,.3,'Ingreso: plansaludmodelo.online/personal',13,c=TEAL)
 path=ROOT/'entregables'/key/f'Primeros_Pasos_{"Salud" if key=="salud" else "Odontologia"}.pptx';r.save(path)
 check=Presentation(path);assert len(check.slides)==7
 for slide in check.slides:
  for sh in slide.shapes:
   assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=r.slide_width+100 and sh.top+sh.height<=r.slide_height+100
 sheet=Image.new('RGB',(1200,4*350),'#DDE5E8')
 for i,im in enumerate(previews):im.thumbnail((590,332));sheet.paste(im,((i%2)*600,(i//2)*350))
 sheet.save(ROOT/'entregables/presentaciones_primeros_pasos'/f'Vista_{key}.png')
 print(path)
make('salud','Escuela de Salud')
make('odontologia','Escuela de Odontología')
