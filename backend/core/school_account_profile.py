"""School-scoped classification/contact; classification never grants access."""
import re
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from .models import AcademicStudent

KINDS=('unclassified','student','collaborator','both')
STUDENT_KINDS={'student','both'}

def mobile(value):
    value=re.sub(r'[\s-]', '', value.strip())
    if not value:return ''
    if re.fullmatch(r'[0-9]{10}',value):return '+52'+value
    if re.fullmatch(r'\+[1-9][0-9]{7,14}',value):return value
    raise ValidationError('Introduce diez dígitos mexicanos o un número internacional con + y entre 8 y 15 dígitos.')

class ProfileInput(serializers.Serializer):
    account_type=serializers.ChoiceField(choices=KINDS,required=False)
    mobile=serializers.CharField(max_length=40,allow_blank=True,required=False)
    email=serializers.EmailField(allow_blank=True,required=False)
    enrollment=serializers.CharField(max_length=60,required=False,allow_blank=True)
    program=serializers.CharField(max_length=160,required=False,allow_blank=True)
    def validate_mobile(self,value):return mobile(value)

def apply_profile(user,member,values,*,creating=False):
    """Caller holds user lock and transaction; return any newly created student."""
    old_type=member.account_type
    kind=values.get('account_type',old_type)
    student=AcademicStudent.objects.filter(user=user).first()
    local=student if student and student.school_id==member.school_id else None
    if local and kind not in STUDENT_KINDS:
        raise ValidationError({'account_type':'No se puede quitar la condición de alumno con registro académico.'})
    if kind in STUDENT_KINDS and student and not local:
        raise ValidationError('La cuenta ya tiene un registro académico en otro ámbito. Requiere revisión institucional.')
    new_student=kind in STUDENT_KINDS and not local
    email=values.get('email',user.email)
    phone=values.get('mobile',member.mobile)
    if kind in STUDENT_KINDS and (creating or old_type not in STUDENT_KINDS or new_student):
        errors={}
        if not email:errors['email']='El correo es obligatorio para alumnos.'
        if not phone:errors['mobile']='El móvil es obligatorio para alumnos.'
        if errors:raise ValidationError(errors)
    # Existing incomplete contacts are tolerated; populated student contacts cannot be erased.
    if kind in STUDENT_KINDS and not creating:
        if user.email and not email:raise ValidationError({'email':'No puedes vaciar el correo de un alumno.'})
        if member.mobile and not phone:raise ValidationError({'mobile':'No puedes vaciar el móvil de un alumno.'})
    result=None
    if new_student:
        enrollment=values.get('enrollment','').strip().upper();program=values.get('program','').strip()
        if not enrollment or not program:raise ValidationError('Matrícula y programa son obligatorios para registrar al alumno.')
        result=AcademicStudent.objects.create(user=user,school=member.school,institution_id=member.school.institution_id,enrollment=enrollment,program=program)
    elif values.get('enrollment') or values.get('program'):
        if not local or values.get('enrollment',local.enrollment).strip().upper()!=local.enrollment or values.get('program',local.program)!=local.program:
            raise ValidationError('Este formulario no modifica registros académicos existentes.')
    user.email=email;user.save(update_fields=['email'])
    member.account_type=kind;member.mobile=phone;member.save(update_fields=['account_type','mobile'])
    return result
