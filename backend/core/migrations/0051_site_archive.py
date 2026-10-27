from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('core', '0050_school_account_profile')]
    operations = [migrations.AddField(model_name='site', name='archived_at', field=models.DateTimeField(blank=True, null=True))]
