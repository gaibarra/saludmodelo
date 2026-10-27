from pathlib import Path
import sys
sys.path.append('/tmp/salud-presentaciones-libs')
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
for key,short,school,director in [
 ('salud','Salud','Escuela de Salud','Psic. LEÓN PINTO CARLA AMIRA'),
 ('odontologia','Odontologia','Escuela de Odontología','SOSA CORREA MARIO')]:
 folder=ROOT/'entregables'/key
 src=folder/f'Primeros_Pasos_{short}_Visual.pptx'
 r=Presentation(src);s=r.slides.add_slide(r.slide_layouts[6])
 s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string('FAF7F0')
 def box(x,y,w,h,c):
  sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(c);sh.line.fill.background()
 def txt(x,y,w,h,t,size=24,c='0B2942',bold=False):
  sh=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
  for i,line in enumerate(t.split('\n')):
   p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Arial';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(c);p.space_after=Pt(7)
 box(0,0,6.1,7.5,'0B2942')
 box(.55,.50,.92,.92,'FFFFFF')
 s.shapes.add_picture(str(ROOT/'frontend/public/images/Modelo.jpg'),Inches(.61),Inches(.56),width=Inches(.8),height=Inches(.8))
 txt(1.7,.63,3.85,.8,'UNIVERSIDAD\nMODELO',20,'FFFFFF',True)
 txt(.62,2.03,5.0,1.6,'Escuela de\n'+('Salud' if key=='salud' else 'Odontología'),38,'FFFFFF',True)
 box(.65,3.92,1.15,.065,'D77E62')
 txt(.65,4.24,5.0,.65,'Primeros pasos',30,'FFFFFF',True)
 txt(.65,4.97,5.0,.85,'para usar la aplicación',23,'DDEEE8')
 txt(.65,6.55,5.0,.4,'27 de octubre de 2026',17,'DDEEE8')
 image=ROOT/f'entregables/presentaciones_primeros_pasos/imagenes/{key}.png'
 pic=s.shapes.add_picture(str(image),Inches(6.1),Inches(.47),width=Inches(7.233),height=Inches(4.93))
 iw,ih=Image.open(image).size;w,h=7.233,4.93;scale=max(w/iw,h/ih);pw,ph=iw*scale,ih*scale
 if pw>w:pic.crop_left=pic.crop_right=(pw-w)/(2*pw)
 if ph>h:pic.crop_top=pic.crop_bottom=(ph-h)/(2*ph)
 txt(6.65,5.78,6.1,.4,'DIRECCIÓN DE LA ESCUELA',14,'087F82',True)
 txt(6.65,6.30,6.1,.65,director,19,'0B2942',True)
 s.notes_slide.notes_text_frame.text='Portada institucional. Ilustración conceptual, no fotografía de instalaciones reales. Presentación basada en los documentos Primeros Pasos de esta escuela.'
 ids=r.slides._sldIdLst;last=ids[-1];ids.remove(last);ids.insert(0,last)
 dest=folder/f'Primeros_Pasos_{short}_Con_Portada.pptx';r.save(dest)
 checked=Presentation(dest);assert len(checked.slides)==8
 content=' '.join(sh.text for sh in checked.slides[0].shapes if sh.has_text_frame)
 assert director in content and '27 de octubre de 2026' in content
 for sh in checked.slides[0].shapes:
  assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=r.slide_width+100 and sh.top+sh.height<=r.slide_height+100
 print(dest)
