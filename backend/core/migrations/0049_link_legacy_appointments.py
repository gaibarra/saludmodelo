from django.db import migrations

def link(apps,schema_editor):
    Request=apps.get_model('core','AppointmentRequest');Service=apps.get_model('core','Service')
    for row in Request.objects.filter(service__isnull=True).iterator():
        candidates=Service.objects.filter(public_slug=row.service_slug,school__isnull=False,archived_at__isnull=True)
        if candidates.count()!=1:continue
        service=candidates.get()
        # Multiple preexisting open requests require an explicit institutional review.
        if row.status in ['pending','information','proposed','confirmed'] and Request.objects.filter(patient_id=row.patient_id,service_slug=row.service_slug,status__in=['pending','information','proposed','confirmed']).exclude(pk=row.pk).exists():continue
        Request.objects.filter(pk=row.pk).update(service_id=service.pk)

class Migration(migrations.Migration):
    dependencies=[('core','0048_service_agenda')]
    operations=[migrations.RunPython(link,migrations.RunPython.noop)]
