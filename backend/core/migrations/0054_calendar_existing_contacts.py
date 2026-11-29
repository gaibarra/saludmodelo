from django.db import migrations

def forward(apps,schema):
    Request=apps.get_model('core','AppointmentRequest');Person=apps.get_model('core','CalendarPerson')
    Role=apps.get_model('core','RoleAssignment');Mandate=apps.get_model('core','SchoolMandate')
    for row in Request.objects.filter(service__school__isnull=False).select_related('service','patient__user').iterator():
        # Existing real account only; no fabricated identity or appointment acceptance.
        Person.objects.get_or_create(school_id=row.service.school_id,profile_id=row.patient_id,defaults={
            'first_name':row.patient.user.first_name,'last_name':row.patient.user.last_name,
            'phone':row.patient.phone,'email':row.patient.email_normalized,'created_by_id':row.patient.user_id})

class Migration(migrations.Migration):
    dependencies=[('core','0053_assisted_calendar')]
    operations=[migrations.RunPython(forward,migrations.RunPython.noop)]
